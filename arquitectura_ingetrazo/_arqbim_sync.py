# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reimportación de un .arqbim en IngeTrazo por identificador BIM: actualiza el modelo
#   sin duplicarlo, en un solo Deshacer.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Auxiliary proposal: source-owned groups, one native undo command.

Loaded next to arquitectura_bim.py; never modifies the host. Legacy imports
without an ownership marker require an explicit migration, not guessing by name.
"""
from __future__ import annotations
import copy
import hashlib
import json
from core.history import Command

KEY = 'arquitectura_import'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False,
                                     separators=(',', ':')).encode()).hexdigest()


def marker(group):
    return (getattr(group, 'ext', None) or {}).get(KEY, {})


def huella(group):
    """Resumen de la geometría de un elemento donde está: cambia si se mueve o se edita.

    El aspecto (material, color) no cuenta. Se comparan valores exactos: los que
    guarda IngeTrazo son los mismos al volver a abrir el IGZ."""
    xform = None if group.xform is None or group.xform.isIdentity() else group.xform
    def posicion(punto):
        return tuple(float(c) for c in (punto if xform is None else xform.map(punto)).toTuple())

    def anillo(vertices):
        puntos = tuple(posicion(p) for p in vertices)
        # El vértice inicial puede cambiar al guardar. El sentido sí importa:
        # invertir una cara altera su normal y el sólido, no solo su aspecto.
        if not puntos:
            return ()
        menor = min(puntos)
        return min(puntos[i:] + puntos[:i] for i, punto in enumerate(puntos) if punto == menor)

    puntos = sorted(posicion(v.position) for v in group.mesh.vertices)
    caras = sorted((anillo(cara.vertices), tuple(sorted(anillo(h) for h in cara.holes)),
                    bool(cara.interior)) for cara in group.mesh.faces)
    aristas = sorted(tuple(sorted((posicion(arista.a), posicion(arista.b))))
                     for arista in group.mesh.edges)
    return hashlib.sha256(repr((puntos, caras, aristas)).encode('utf-8')).hexdigest()


def movidos(root):
    """Elementos de origen cuya geometría ya no es la que se importó.

    Los modelos importados antes de la 1.49.26 no guardan la huella: no se juzgan.
    Mover el modelo entero no cuenta, y los límites virtuales tienen su propia regla."""
    salida = []
    def recorrer(padre, libre):
        for g in padre.children or []:
            info = (g.ext or {}).get('arquitectura_ingecad') or {}
            guardada = marker(g).get('geometry')
            if info.get('source_id') and info.get('kind') != 'virtual_partition' and guardada and (
                    not libre or huella(g) != guardada):
                salida.append(g)
            recorrer(g, libre and (g.xform is None or g.xform.isIdentity()))
    recorrer(root, True)
    return salida


def prepare(scene, incoming, data, model_key, definition):
    """Build the complete change before History.execute; None is a true no-op.

    model_key is explicit, never an absolute workstation path. Cross-source
    identity collisions and old unowned imports are rejected conservatively.
    """
    if not isinstance(model_key, str) or not model_key.strip():
        raise ValueError('Clave de modelo vacía')
    if getattr(scene, 'edit_group', None):
        raise ValueError('Cierre el grupo en edición antes de reimportar')
    fuentes = [*data['elements'], *data.get('virtual_partitions', []), *data.get('plan_references', [])]
    ids = [e['id'] for e in fuentes]
    guids = [e['guid'] for e in fuentes]
    if len(set(ids)) != len(ids) or len(set(guids)) != len(guids):
        raise ValueError('Identidades repetidas en el modelo')
    owners = [g for g in scene.groups if marker(g).get('model_key') == model_key]
    if len(owners) > 1:
        raise ValueError('Varios contenedores con la misma clave')
    root = owners[0] if owners else None
    previo = ((scene.plugin_data.get('arquitectura_ingecad') or {}).get('models') or {}).get(model_key) or {}
    edicion = previo.get('editing') or {}
    antes = (edicion.get('origin') or {}).get('source_id')
    ahora = (data.get('roundtrip') or {}).get('source_id')
    if root is not None and antes and ahora and antes != ahora:
        raise ValueError('Ya hay otro proyecto importado como ' + model_key +
                         '; renombre el .arqbim para importarlo como modelo distinto')
    def walk(groups):
        for g in groups:
            yield g
            yield from walk(getattr(g, 'children', ()) or ())
    own = set(walk([root])) if root else set()
    for g in walk(scene.groups):
        if g in own:
            continue
        rec = (getattr(g, 'ext', None) or {}).get('arquitectura_ingecad') or {}
        if rec.get('source_id') in ids or (getattr(g, 'ifc', None) or {}).get('guid') in guids:
            raise ValueError('Identidad ya presente fuera del modelo; migración explícita necesaria')
    signature = digest(data)
    desplazados = movidos(root) if root else []
    if root and marker(root).get('signature') == signature and not desplazados:
        return None
    # También los elementos que el usuario haya agrupado dentro del contenedor.
    old, anidados, retirados = {}, set(), []
    vigentes = {e['id'] for e in fuentes}
    def censo(padre, libre):
        for g in (padre.children or []):
            ident = ((g.ext or {}).get('arquitectura_ingecad') or {}).get('source_id')
            if ident:
                if ident in old:
                    raise ValueError('«' + str(g.name) + '» está repetido dentro del modelo: es una copia con '
                                     'la misma identidad. Bórrela o sáquela del modelo antes de reimportar')
                old[ident] = g
                if padre is not root:
                    if not libre:
                        raise ValueError('«' + str(g.name) + '» está dentro de un grupo que se ha movido; '
                                         'devuélvalo a su sitio o desagrúpelo antes de reimportar')
                    anidados.add(ident)
                    if ident not in vigentes:
                        retirados.append((padre, g))     # eliminado en IngeCAD
            censo(g, libre and (g.xform is None or g.xform.isIdentity()))
    if root:
        censo(root, True)
    items = {e['id']: e for e in fuentes}
    children = []
    updates = []
    for g in incoming.groups:
        rec = g.ext['arquitectura_ingecad']; ident = rec['source_id']; sig = digest(items[ident])
        previous = old.get(ident)
        firma = huella(g)
        if previous and marker(previous).get('signature') == sig and huella(previous) == firma:
            if ident not in anidados:
                children.append(previous)
        else:
            # Preserve foreign namespaces, but the source owns architecture/IFC.
            if previous:
                g.ext = {k: v for k, v in {**copy.deepcopy(previous.ext or {}), **g.ext}.items()
                         if k not in ('arquitectura_pending', 'arquitectura_virtual_pending')}
            g.ext[KEY] = {'signature': sig, 'geometry': firma}
            if previous:
                updates.append((previous,g))
                if ident not in anidados:
                    children.append(previous)
            else:
                children.append(g)
    # Non-source children remain user-owned.
    children += [g for g in (root.children or []) if not (g.ext or {}).get('arquitectura_ingecad')] if root else []
    # El aspecto lo decide el documento: un material retocado no bloquea la reimportación.
    for g in incoming.groups:
        for cara in g.mesh.faces:
            propio = scene.materials.get(cara.attrs.get('mat'))
            if propio is not None and propio != incoming.materials.get(propio.name):
                detras = cara.attrs.get('back')
                cara.attrs = {**propio.face_attrs(), **({'back': True} if detras or propio.opacity is not None else {})}
    value = copy.deepcopy(scene.plugin_data.get('arquitectura_ingecad') or {})
    models = dict(value.get('models') or {})
    models[model_key] = definition
    value['models'] = models
    offset = ((incoming.plugin_data or {}).get('arquitectura_ingecad') or {}).get('survey_offset')
    if offset:
        value['survey_offset'] = offset
    orden = SyncCommand(root, children, incoming, model_key, signature, value, updates, retirados)
    orden.restaurados = [str(g.name) for g in desplazados
                         if ((g.ext or {}).get('arquitectura_ingecad') or {}).get('source_id') in vigentes]
    return orden


class SyncCommand(Command):
    def __init__(self, root, children, incoming, key, signature, value, updates, retirados=()):
        from core.group import Group
        self.root = root or Group(name=key)
        self.children = children
        self.incoming = incoming
        self.ext = {**copy.deepcopy(self.root.ext or {}), KEY: {'model_key': key, 'signature': signature}}
        self.value = value
        self.updates = updates
        self.retirados = list(retirados)
        self.restaurados = []
        self.before = None

    def do(self, scene):
        self.before = (list(scene.groups), list(self.root.children or []),
                       self.root.ext, self.root.xform, copy.deepcopy(scene.plugin_data),
                       list(scene.layers), dict(scene.materials), set(scene.selection),
                       [(g,g.mesh,g.ext,g.ifc,g.layer,g.name,g.xform) for g,_new in self.updates],
                       [(padre, list(padre.children)) for padre, _g in self.retirados])
        completado = False
        try:
            for group,new in self.updates:
                group.mesh,group.ext,group.ifc,group.layer,group.name = new.mesh,new.ext,new.ifc,new.layer,new.name
                group.xform = new.xform          # movido en IngeTrazo: vuelve a su origen
            for padre, retirado in self.retirados:
                padre.children = [g for g in padre.children if g is not retirado]
            self.root.adopt(self.children)
            self.root.ext = self.ext
            if self.root not in scene.groups:
                scene.groups.append(self.root)
            names = {x.name for x in scene.layers}
            scene.layers.extend(x for x in self.incoming.layers if x.name not in names)
            for name, mat in self.incoming.materials.items():
                scene.materials.setdefault(name, mat)
            scene.plugin_data['arquitectura_ingecad'] = copy.deepcopy(self.value)
            scene.selection.clear()
            scene.version += 1
            completado = True
        finally:
            if not completado:
                self.undo(scene)

    def undo(self, scene):
        groups, kids, ext, pose, pdata, layers, mats, selection, states, padres = self.before
        for g,mesh,gext,ifc,layer,name,xform in states:
            g.mesh,g.ext,g.ifc,g.layer,g.name,g.xform=mesh,gext,ifc,layer,name,xform
        for padre, hijos in padres:
            padre.children = hijos
        scene.groups[:] = groups
        self.root.children = kids
        self.root.ext, self.root.xform = ext, pose
        scene.plugin_data = copy.deepcopy(pdata)
        scene.layers[:] = layers
        scene.materials = dict(mats)
        scene.selection = set(selection)
        scene.version += 1
