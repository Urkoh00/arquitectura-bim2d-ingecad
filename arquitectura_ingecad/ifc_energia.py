# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prepara el intercambio energético opcional desde las caras y magnitudes del dueño DB-HE.
import math
from collections import defaultdict, deque

from . import he_global_modelo
from .geom import polygon as P
from .geom.soldadura import es_estanco
from .geom.solids import resolver_uniones_en_t as _fix_tjunctions, face_volume, normal_newell
from .he_limites_espacio import AREA_MINIMA, DISTANCIA, PlanoCara, producto


def _area(cara):
    return normal_newell(cara['outer'])[1] - math.fsum(normal_newell(h)[1] for h in cara['holes'])


def _soporte_horizontal(limite, elementos):
    cara = limite['cara']
    plano = PlanoCara(cara)
    proyeccion = P.ccw([p[:2] for p in cara['outer']])
    area = P.area(proyeccion)
    candidatos = []
    for elemento in elementos:
        if elemento['ifc_class'] not in ('IfcSlab', 'IfcRoof', 'IfcCovering'):
            continue
        for superficie in elemento['faces']:
            normal, _area_cara = normal_newell(superficie['outer'])
            if abs(normal[2]) < 1 - DISTANCIA:
                continue
            distancia = abs(superficie['outer'][0][2] - plano.origen[2])
            if distancia > he_global_modelo.TOL_NIVEL + DISTANCIA:
                continue
            piezas = P.convex_parts(P.ccw([p[:2] for p in superficie['outer']]))
            for hueco in superficie['holes']:
                piezas = [trozo for pieza in piezas for trozo in P.convex_difference(
                    pieza, P.ccw([p[:2] for p in hueco]),
                )]
            comun = math.fsum(P.area(corte) for pieza in piezas
                             if (corte := P.convex_intersection(proyeccion, pieza)))
            if abs(comun - area) <= max(AREA_MINIMA, area * DISTANCIA):
                candidatos.append((distancia, elemento['id']))
    candidatos.sort()
    if not candidatos:
        return None
    equivalentes = {ident for distancia, ident in candidatos
                    if abs(distancia - candidatos[0][0]) <= DISTANCIA}
    return tuple(equivalentes)[0] if len(equivalentes) == 1 else None


def _emparejar(limites):
    """Cada área interior común se corta en ambos espacios, sin forzar parejas parciales."""
    pendientes = {}
    cola = deque()
    por_grupo = defaultdict(dict)
    siguiente = 0

    def clave(limite):
        return limite['recinto'], limite['adyacente'], limite['elemento']

    def agregar(limite):
        nonlocal siguiente
        ident = siguiente
        siguiente += 1
        pendientes[ident] = limite
        por_grupo[clave(limite)][ident] = None
        cola.append(ident)

    def retirar(ident):
        limite = pendientes.pop(ident)
        grupo = clave(limite)
        del por_grupo[grupo][ident]
        if not por_grupo[grupo]:
            del por_grupo[grupo]
        return limite

    for limite in limites:
        agregar(limite)
    salida = []
    numero = 0
    while cola:
        ident = cola.popleft()
        if ident not in pendientes:
            continue
        actual = retirar(ident)
        if not actual['adyacente']:
            salida.append(actual)
            continue
        plano = PlanoCara(actual['cara'])
        poligono = P.ccw([plano.proyectar(p) for p in actual['cara']['outer']])
        grupo_opuesto = (actual['adyacente'], actual['recinto'], actual['elemento'])
        # La cola y los grupos mantienen el orden histórico de elección. Solo
        # se evitan las comparaciones con recintos o elementos incompatibles.
        for otra_ident in por_grupo.get(grupo_opuesto, ()):
            otra = pendientes[otra_ident]
            opuesto = PlanoCara(otra['cara'])
            if producto(plano.normal, opuesto.normal) > -1 + DISTANCIA:
                continue
            recorte = P.ccw([plano.proyectar(p) for p in otra['cara']['outer']])
            comun = P.convex_intersection(poligono, recorte)
            if not comun or P.area(comun) <= AREA_MINIMA:
                continue
            retirar(otra_ident)
            numero += 1
            # La pareja vive en dos planos distintos, separados por el espesor del elemento.
            comun_otro = P.ccw([opuesto.proyectar(plano.punto(p)) for p in comun])
            segundo = P.ccw([opuesto.proyectar(p) for p in otra['cara']['outer']])
            salida.extend((
                {**actual, 'cara': plano.cara(comun), 'pareja': (numero, 0)},
                {**otra, 'cara': opuesto.cara(comun_otro), 'pareja': (numero, 1)},
            ))
            for pieza in P.convex_difference(poligono, comun):
                agregar({**actual, 'cara': plano.cara(pieza)})
            for pieza in P.convex_difference(segundo, comun_otro):
                agregar({**otra, 'cara': opuesto.cara(pieza)})
            break
        else:
            actual['motivo'] = '; '.join(filter(None, (actual['motivo'],
                'No hay cara correspondiente congruente en el modelo; límite 2b')))
            salida.append(actual)
    parejas = defaultdict(list)
    for indice, limite in enumerate(salida):
        limite['id'] = f"{limite['recinto']}|limite|{indice}"
        limite['correspondiente'] = None
        pareja = limite.pop('pareja', None)
        if pareja is not None:
            parejas[pareja[0]].append(limite)
    for primero, segundo in parejas.values():
        primero['correspondiente'] = segundo['id']
        segundo['correspondiente'] = primero['id']
    return salida


def _comprobar(limites, medicion, elementos):
    areas = defaultdict(float)
    caras = defaultdict(list)
    for limite in limites:
        caras[limite['recinto']].append(limite['cara'])
        if limite['envolvente']:
            areas[limite['tipo']] += _area(limite['cara'])
    esperadas = defaultdict(float)
    for partida in medicion['opacos']:
        esperadas[partida['tipo']] += partida['area']
    esperadas['hueco'] = math.fsum(partida['area'] for partida in medicion['huecos'])
    for tipo in areas.keys() | esperadas.keys():
        # Es una comprobación geométrica con tolerancia, nunca una corrección del dato.
        if not math.isclose(areas[tipo], esperadas[tipo], rel_tol=1e-8, abs_tol=1e-6):
            raise ValueError(f'IFC energético: área {tipo} de los límites ({areas[tipo]}) '
                             f'distinta del modelo HE ({esperadas[tipo]}). No se escribe el fichero')
    por_id = {elemento['id']: elemento for elemento in elementos}
    for ident, superficies in caras.items():
        if ident not in por_id:
            raise ValueError(f'IFC energético: el recinto {ident} no figura en el modelo exportable')
        cerrado, aristas = es_estanco(superficies)
        volumen = face_volume([(c['outer'], c['holes']) for c in superficies])
        if not cerrado or not math.isclose(volumen, por_id[ident]['volume'], rel_tol=1e-8, abs_tol=1e-6):
            raise ValueError(f'IFC energético: límites no cerrados del recinto {ident} '
                             f'({aristas} aristas). No se escribe el fichero')
    return dict(esperadas)


def preparar(dibujo, contrato):
    """Añade datos de intercambio a esta copia del contrato; nunca al dibujo."""
    if int(dibujo.header.get('$INSUNITS', 0)) != 6:
        raise ValueError('IFC energético: fije explícitamente las unidades en metros')
    medicion = he_global_modelo.medir(dibujo, trazabilidad=True, limites_espacio=True)
    if not medicion['limites_espacio']:
        raise ValueError('IFC energético: no hay recintos interiores cerrados')
    elementos = contrato['elements']
    por_id = {elemento['id']: elemento for elemento in elementos}
    valores = defaultdict(list)
    for campo in ('opacos', 'huecos'):
        for partida, referencia in zip(medicion[campo], medicion['exportacion'][campo], strict=True):
            tipo = partida.get('tipo') if campo == 'opacos' else 'hueco'
            valores[(referencia['id'], tipo)].append((
                partida.get('U'), referencia.get('origen_U'), partida.get('motivo'),
            ))
    for limite in medicion['limites_espacio']:
        horizontal = abs(PlanoCara(limite['cara']).normal[2]) > 1 - DISTANCIA
        if horizontal:
            limite['elemento'] = _soporte_horizontal(limite, elementos)
        clave = (limite['recinto'] if horizontal else limite['elemento'], limite['tipo'])
        opciones = valores.get(clave, [])
        conocidas = {valor for valor, _origen, _motivo in opciones}
        limite['U'] = tuple(conocidas)[0] if len(conocidas) == 1 else None
        limite['origen_U'] = '; '.join(sorted({origen for _valor, origen, _motivo in opciones if origen})) or None
        limite['motivo_U'] = '' if limite['U'] is not None else '; '.join(sorted({
            motivo for _valor, _origen, motivo in opciones if motivo
        })) or 'El modelo HE no proporciona una U única para esta cara'
        if limite['elemento'] not in por_id:
            limite['elemento'] = None
            limite['motivo'] = '; '.join(filter(None, (limite['motivo'],
                'No hay un elemento constructivo inequívoco para esta cara; límite virtual')))
    limites = _emparejar(medicion['limites_espacio'])
    por_recinto = defaultdict(list)
    for limite in limites:
        por_recinto[limite['recinto']].append(limite)
    for caras in por_recinto.values():
        # Dividir una cara crea vértices en T: se insertan en la arista vecina sin moverla.
        ajustadas = _fix_tjunctions([(cara['cara']['outer'], cara['cara']['holes']) for cara in caras])
        for cara, (exterior, huecos) in zip(caras, ajustadas, strict=True):
            cara['cara'] = {'outer': exterior, 'holes': huecos}
    areas = _comprobar(limites, medicion, elementos)
    por_elemento = defaultdict(list)
    for limite in limites:
        if limite['elemento']:
            por_elemento[limite['elemento']].append(limite)
    for ident, caras in por_elemento.items():
        elemento = por_id[ident]
        if elemento['ifc_class'] not in ('IfcWall', 'IfcSlab', 'IfcRoof', 'IfcWindow', 'IfcDoor'):
            continue
        comun = elemento['psets'].setdefault('Pset_' + elemento['ifc_class'][3:] + 'Common', {})
        comun['IsExternal'] = any(cara['envolvente'] for cara in caras)
        transmitancias = {cara['U'] for cara in caras if cara['envolvente']}
        if len(transmitancias) == 1 and None not in transmitancias:
            comun['ThermalTransmittance'] = tuple(transmitancias)[0]
        else:
            comun.pop('ThermalTransmittance', None)
        elemento['psets']['ARQ_Energia'] = {
            'Origen': '; '.join(sorted({cara['origen_U'] for cara in caras if cara['origen_U']}))
            or 'Modelo de envolvente HEGLOBAL',
            'MotivoU': '' if 'ThermalTransmittance' in comun else '; '.join(sorted({
                cara['motivo_U'] for cara in caras if cara['motivo_U']
            })) or 'El elemento tiene varias U en el modelo; no se promedian',
        }
    contrato['ifc_energia'] = {'esquema': 'arqbim-ctex.ifc-energia/1', 'limites': limites,
                              'areas_he_m2': areas, 'pendientes': medicion['pendientes']}
