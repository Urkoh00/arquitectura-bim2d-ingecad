# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: FORJADO, HUECOFORJADO y BORDEFORJADO: dibujo de forjados, sus huecos y el borde de cada lado.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Slab drafting through native point input, picking and history."""
from tools.base import Tool
from . import slabs as S
from .architectural import metadata
from .incidencias_ejecucion import primero


def nivel_de_elemento(data,rec):
    """Nivel de un forjado; si el suyo no existe (pegado de otro dibujo) o
    no lo tiene, el activo, en vez de StopIteration (revisión del 24-11)."""
    ident=rec.get('level_id') or data['active']
    return next((v for v in data['levels']if v['id']==ident),
                primero((v for v in data['levels']if v['id']==data['active']), "el nivel no figura en el catálogo de niveles"))

# Alias interno conservado para los módulos que aún usan este nombre.
_nivel = nivel_de_elemento


def form(ctx,record=None,inicial=None):
    from PySide6.QtWidgets import QFormLayout,QLineEdit,QDoubleSpinBox,QCheckBox,QLabel
    from .bim_dialogs import crear_dialogo as _dialog
    from .compat import require_document
    from .levels import load
    data=load(require_document(ctx));rec=record or inicial or{}
    lv=_nivel(data,rec)
    dlg,layout,buttons=_dialog(ctx,'ARQBIM-CTEX — Forjado horizontal',
        'El contorno y los huecos se dibujan en planta. La cara superior se mide respecto del nivel; el espesor crece hacia abajo.')
    fields=QFormLayout();name=QLineEdit(rec.get('name','Forjado'));material=QLineEdit(rec.get('material','Sin definir'));fields.addRow('Nombre',name);fields.addRow('Material',material)
    # clase: forjado, solera o cubierta (tipo IFC y contacto con exterior o terreno)
    from PySide6.QtWidgets import QComboBox
    kind=QComboBox()
    for key,(label,*_rest) in S.KINDS.items():kind.addItem(label,key)
    kind.setCurrentIndex(max(0,kind.findData(rec.get('slab_kind',S.DEFAULT_KIND))));fields.addRow('Clase',kind)
    thick=QDoubleSpinBox();thick.setDecimals(4);thick.setRange(.001,100);thick.setValue(rec.get('thickness',.2));fields.addRow('Espesor (m)',thick)
    top=QDoubleSpinBox();top.setDecimals(4);top.setRange(-1e6,1e6);top.setValue(rec['top_offset']if'top_offset'in rec else rec.get('base',lv['elevation']-.2)+rec.get('thickness',.2)-lv['elevation']);fields.addRow('Cara superior / nivel (m)',top)
    fields.addRow('Nivel',QLabel(lv['name']));layout.insertLayout(1,fields)
    clear=QCheckBox('Quitar todos los huecos (se puede deshacer)');clear.setVisible(bool(record));layout.addWidget(clear);layout.addWidget(buttons)
    def read():
        from .linea_fichas import normalizar_forjado
        return normalizar_forjado({'name':name.text(),'material':material.text(),'slab_kind':kind.currentData(),'thickness':thick.value(),'top_offset':top.value(),'clear_holes':clear.isChecked()})
    dlg._arq={'name':name,'material':material,'slab_kind':kind,'thickness':thick,'top':top,'clear_holes':clear}
    return dlg,read


def edit_change(ctx,entity,values):
    from .levels import load
    from .compat import require_document
    m=S.read(entity);data=load(require_document(ctx));lv=_nivel(data,m)
    out={**m,'name':values['name'],'material':values['material'],'thickness':values['thickness'],
         'slab_kind':values.get('slab_kind',m.get('slab_kind',S.DEFAULT_KIND)),
         'base':lv['elevation']+values['top_offset']-values['thickness']}
    if values.get('clear_holes'):out['holes']=[]
    return S.EditSlab(entity,out)


class SlabTool(Tool):
    name='FORJADO'
    def start(self):
        self.name=type(self).name;self.outer=None;self.holes=[];self.points=[];self.phase='outer';self.finished=False
        # Valores iniciales de PARAMETROSARQ (pestaña Forjados), en metros.
        from .compat import require_document
        from .parameters_arq import load_defaults,parametros_forjado
        documento=require_document(self.ctx)
        self.values=parametros_forjado(load_defaults(documento))
        # El espesor genérico de la planta activa (NIVELES) manda sobre el general.
        from .levels import load
        catalogo=load(documento)
        activo=primero((v for v in catalogo['levels'] if v['id']==catalogo['active']), "el nivel no figura en el catálogo de niveles")
        if 'slab_thickness' in activo:self.values['thickness']=activo['slab_thickness']
        from .bim_dialogs import available
        if available(self.ctx):
            dlg,read=form(self.ctx,inicial=self.values)
            if dlg.exec()!=1:self.on_cancel();return
            self.values=read();self.values.pop('clear_holes',None)
        self._prompt()
    def _prompt(self):
        if self.phase == 'outer':
            aviso = 'puntos del contorno; Intro para cerrar'
            # La clase solo se elige antes de dibujar; no se ofrecen acciones rechazadas.
            if not self.points:
                aviso += ' [Forjado/Solera/Cubierta]'
        elif self.phase == 'hole':
            aviso = 'puntos del hueco; Intro para cerrar'
        else:
            aviso = 'Intro para confirmar, Hueco para otro contorno o Esc para cancelar'
        self.prompt('FORJADO: ' + aviso)
    def on_point(self,p):
        if self.finished:return
        if self.phase=='confirm':self.ctx.echo('Use Hueco para añadir un hueco o Intro para confirmar');return
        self.points.append(tuple(map(float,p[:2])));self.last_point=self.points[-1];self._prompt()
    def on_option(self,text):
        if str(text).lower()in('u','retroceder')and self.points:
            self.points.pop();self.last_point=self.points[-1]if self.points else None;self._prompt();return True
        # clase por teclado, antes del primer punto: Forjado, Solera o Cubierta
        if self.phase=='outer'and not self.points and str(text).lower()in('f','forjado','s','solera','c','cubierta'):
            key={'f':'forjado','s':'solera','c':'cubierta'}.get(str(text).lower()[0])
            self.values['slab_kind']=key;self.ctx.echo('FORJADO: clase '+S.KINDS[key][0]);return True
        if self.phase=='confirm'and str(text).lower()in('h','hueco'):
            self.phase='hole';self.points=[];self.last_point=None;self._prompt();return True
        return False
    def on_enter(self):
        if self.finished:return
        try:
            if self.phase=='outer':self.outer=S.ring(self.points);self.points=[];self.phase='confirm'
            elif self.phase=='hole':
                h=S.ring(self.points);S.region(self.outer,self.holes+[h]);self.holes.append(h);self.points=[];self.phase='confirm'
            else:S.apply_new(self.ctx,self.outer,self.holes,**self.values);self.finished=True;self.ctx.finish();return
        except ValueError as exc:self.ctx.echo('FORJADO: '+str(exc))
        self._prompt()
    def preview_segments(self,cursor):
        if self.finished:return []
        loops=([self.outer]if self.outer else[])+self.holes
        lines=[(a,b)for loop in loops for a,b in zip(loop,loop[1:]+loop[:1])]
        pts=self.points+([tuple(cursor[:2])]if self.points and cursor is not None else[])
        if pts:lines.extend(zip(pts,pts[1:]+pts[:1]))
        return lines
    def on_cancel(self):self.finished=True;self.points=[];self.ctx.finish()


class SlabHoleTool(Tool):
    name='HUECOFORJADO';entity_picker=True
    def start(self):self.name=type(self).name;self.entity=None;self.points=[];self.finished=False;self.entity_picker=True;self.prompt('HUECOFORJADO: seleccione el forjado:')
    def on_point(self,p):
        if self.finished:return
        if self.entity is None:
            e=self.ctx.services.pick_entity(p)
            if e is not None and(metadata(e)or{}).get('kind')=='slab':self.entity=e;self.entity_picker=False;self.last_point=None;self.prompt('Hueco: puntos del perímetro; Intro para confirmar')
            else:self.ctx.echo('Seleccione el HATCH fuente del forjado')
        else:self.points.append(tuple(map(float,p[:2])));self.last_point=self.points[-1]
    def on_enter(self):
        if self.entity is None or self.finished:return
        from .transactions import apply_architectural_change
        try:
            m=S.read(self.entity);m['holes'].append(S.ring(self.points));cmd=S.EditSlab(self.entity,m)
            apply_architectural_change(self.ctx,cmd);self.finished=True;self.ctx.finish()
        except ValueError as exc:self.ctx.echo('HUECOFORJADO: '+str(exc))
    def preview_segments(self,cursor):
        if self.finished or not self.points:return []
        pts=self.points+([tuple(cursor[:2])]if cursor is not None else[]);return list(zip(pts,pts[1:]+pts[:1]))
    def on_cancel(self):self.finished=True;self.points=[];self.ctx.finish()


def lado_mas_cercano(outer, p):
    """(índice, distancia) del lado del contorno exterior más próximo a ``p``."""
    import math
    mejor = None
    for i, a in enumerate(outer):
        b = outer[(i + 1) % len(outer)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        d = math.dist(p, (a[0] + t * dx, a[1] + t * dy))
        if mejor is None or d < mejor[1]:
            mejor = (i, d)
    return mejor


class BordeForjadoTool(Tool):
    """BORDEFORJADO: el borde de cada lado del forjado: recto, escalonado o con descuelgue.

    Designe el forjado cerca del lado que cambia; cada lado es un Deshacer. Los valores
    elegidos se recuerdan mientras el dibujo esté abierto."""
    name = 'BORDEFORJADO'
    entity_picker = True
    _valores = {'tipo': 'escalonado', 'escalones': 2, 'retranqueo': 0.05, 'descuelgue': 0.30}
    PREGUNTAS = {'escalones': 'número de escalones (1 a 10)', 'retranqueo': 'retranqueo por escalón o ancho del descuelgue (m)',
                 'descuelgue': 'altura del descuelgue bajo la cara inferior (m)'}

    def start(self):
        self.name = type(self).name
        self.esperando = None
        self._pedir()

    def _resumen(self):
        v = type(self)._valores
        if v['tipo'] == 'recto':
            return 'canto recto'
        if v['tipo'] == 'escalonado':
            return f"{v['escalones']} escalones de {v['retranqueo']:g} m".replace('.', ',')
        return f"descuelgue de {v['descuelgue']:g} × {v['retranqueo']:g} m".replace('.', ',')

    def _pedir(self):
        self.entity_picker = self.esperando is None
        if self.esperando == 'tipo':
            self.prompt('BORDEFORJADO: tipo [Recto/Escalonado/Descolgado]:')
        elif self.esperando:
            self.prompt(f'BORDEFORJADO: {self.PREGUNTAS[self.esperando]}:')
        else:
            self.prompt(f'BORDEFORJADO ({self._resumen()}): designe un lado del forjado o '
                        '[Tipo/eScalones/Retranqueo/Descuelgue]:')

    def wants_raw_text(self):
        return self.esperando in self.PREGUNTAS

    def on_option(self, texto):
        clave = str(texto).strip().lower()
        valores = type(self)._valores
        if self.esperando == 'tipo':
            tipo = {'r': 'recto', 'recto': 'recto', 'e': 'escalonado', 'escalonado': 'escalonado',
                    'd': 'descolgado', 'descolgado': 'descolgado'}.get(clave)
            if tipo is None:
                self.ctx.echo('BORDEFORJADO: escriba Recto, Escalonado o Descolgado.')
                return True
            valores['tipo'], self.esperando = tipo, None
        elif self.esperando:
            try:
                nuevo = {**valores, self.esperando: float(clave.replace(',', '.'))}
                if self.esperando == 'escalones':
                    nuevo['escalones'] = int(nuevo['escalones']) if nuevo['escalones'] == int(nuevo['escalones']) else 0
                S.borde({**nuevo, 'tipo': 'escalonado' if nuevo['tipo'] == 'recto' else nuevo['tipo']})
            except ValueError as error:
                self.ctx.echo(f'BORDEFORJADO: {error}.')
                return True
            valores.update(nuevo)
            self.esperando = None
        elif clave in ('t', 'tipo'):
            self.esperando = 'tipo'
        elif clave in ('s', 'escalones'):
            self.esperando = 'escalones'
        elif clave in ('r', 'retranqueo', 'ancho'):
            self.esperando = 'retranqueo'
        elif clave in ('d', 'descuelgue'):
            self.esperando = 'descuelgue'
        else:
            return False
        self._pedir()
        return True

    def on_point(self, p):
        if self.esperando:
            self.ctx.echo('BORDEFORJADO: responda antes a la pregunta.')
            return
        from .transactions import apply_architectural_change
        p = (float(p[0]), float(p[1]))
        entidad = self.ctx.services.pick_entity(p)
        if entidad is None or (metadata(entidad) or {}).get('kind') != 'slab':
            self.ctx.echo('BORDEFORJADO: designe el forjado cerca del lado que cambia.')
            return
        try:
            registro = S.read(entidad)
            i, _d = lado_mas_cercano(registro['outer'], p)
            bordes = dict(registro.get('edges', {}))
            valores = dict(type(self)._valores)
            if valores['tipo'] == 'recto':
                bordes.pop(str(i), None)
            else:
                if valores['tipo'] == 'escalonado':
                    valores['descuelgue'] = 0.0
                else:
                    valores['escalones'] = 1
                bordes[str(i)] = S.borde(valores)
            orden = S.EditSlab(entidad, {**registro, 'edges': bordes})
            if orden.after.get('edges'):
                from .geom.regiones import region
                S.solido_con_bordes(region(orden.after['outer'], orden.after['holes']), orden.after)
            apply_architectural_change(self.ctx, orden)
            self.ctx.echo(f"BORDEFORJADO: lado {i + 1} de {registro['name']}: {self._resumen()}.")
        except ValueError as error:
            self.ctx.echo(f'BORDEFORJADO: {error}')
        self._pedir()

    def on_enter(self):
        if self.esperando:
            self.esperando = None
            self._pedir()
            return
        self.ctx.finish()
