# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: regeneracion detalles; participa en el mismo diario de regeneración atómica.
from __future__ import annotations
from .geom.soldadura import TOLERANCIA
from .architectural import marco_guardado, restaurar_marco
from .incidencias_ejecucion import ERRORES_ORDEN, primero


class RegeneracionDetalles:
    """Métodos especializados; el comando dueño inicializa y revierte su diario."""

    def _plan_columns(self, document, columns):
        """Guarda ambos estados para que el recálculo forme parte del mismo Deshacer."""
        import copy
        from .architectural import metadata
        from .frame import FRAME_APPID

        calculados = dict(columns)
        for entidad in self._current(document.doc.modelspace(), 'column'):
            anterior = metadata(entidad)
            nuevo = calculados.get(anterior['id'])
            if nuevo is None:
                continue
            nuevo = copy.deepcopy(nuevo)
            puntos_nuevos = nuevo.pop('polygon')
            puntos_anteriores = [tuple(punto[:2]) for punto in entidad.get_points('xy')]
            invisible = entidad.dxf.get('invisible') if entidad.dxf.hasattr('invisible') else None
            ocultar_portador = float(nuevo.get('cover') or 0) > 0
            if nuevo == anterior and puntos_anteriores == puntos_nuevos and bool(invisible) == ocultar_portador:
                continue
            marco = list(entidad.get_xdata(FRAME_APPID)) if entidad.has_xdata(FRAME_APPID) else None
            self.column_edits.append((entidad, copy.deepcopy(anterior), nuevo,
                                      puntos_anteriores, puntos_nuevos, marco, invisible))

    def _apply_columns(self, document, which):
        from .architectural import _xdata
        from .frame import FRAME_APPID

        for entidad, anterior, nuevo, puntos_anteriores, puntos_nuevos, marco, invisible in self.column_edits:
            entidad.set_points(puntos_nuevos if which == 'new' else puntos_anteriores, format='xy')
            _xdata(document.doc.modelspace(), entidad, nuevo if which == 'new' else anterior)
            if which == 'new':
                # El portador completo no debe dibujar anillos dentro del muro.
                # La sección y las capas libres se ven en sus detalles agrupados.
                entidad.dxf.invisible = int(float(nuevo.get('cover') or 0) > 0)
            elif invisible is None:
                entidad.dxf.discard('invisible')
            else:
                entidad.dxf.invisible = invisible
            if which == 'old':
                if marco is None:
                    entidad.discard_xdata(FRAME_APPID)
                else:
                    entidad.set_xdata(FRAME_APPID, marco)

    def _new_elevators(self, document):
        """Símbolo de cada ascensor en las paradas por encima de la de su INSERT."""
        from . import ascensores as AS
        from .architectural import _xdata
        from .levels import load

        msp = document.doc.modelspace()
        catalogo = load(document.doc)
        # Antes de repartir capas por planta todas se dibujan juntas: basta el símbolo del INSERT.
        if not catalogo.get('layer_managed'):
            return []
        niveles, hechos = catalogo['levels'], []
        for entidad in self._current(msp, AS.KIND):
            try:
                datos = AS.leer(entidad)
            except ValueError as exc:
                self.issues.append(str(exc))
                continue
            for cota in AS.paradas(datos, [float(n['elevation']) for n in niveles])[1:]:
                nivel = next((n for n in niveles if abs(float(n['elevation']) - cota) <= AS.TOL_PARADA), None)
                if nivel is None:
                    continue        # sin planta en esa cota no hay plano en el que dibujarlo
                for trazo in AS.simbolo(datos):
                    dibujo = msp.add_lwpolyline([AS.a_planta(datos, p) for p in trazo['points']], close=trazo['closed'],
                                                dxfattribs={'layer': entidad.dxf.layer.partition('@')[0]})
                    _xdata(msp, dibujo, {'kind': 'elevator_symbol', 'schema': 1, 'elevator_id': datos['id'],
                                         'display_level_id': nivel['id']})
                    hechos.append(dibujo)
        return hechos

    def _new_drains(self, document):
        """Rótulo de cada bajante en todas sus plantas, y su símbolo por encima de la de su INSERT."""
        from . import bajantes as BA
        from .architectural import _xdata
        from .levels import load

        if not self.bajantes:
            return []
        msp = document.doc.modelspace()
        catalogo = load(document.doc)
        hechos = []
        for entidad in self.bajantes:
            try:
                datos = BA.leer(entidad)
            except ValueError as exc:
                self.issues.append(str(exc))
                continue
            capa = entidad.dxf.layer.partition('@')[0]
            texto, punto = BA.rotulo(datos)
            # Antes de repartir capas por planta todas se dibujan juntas: basta un rótulo.
            cotas = BA.plantas(datos, [float(n['elevation']) for n in catalogo['levels']]) \
                if catalogo.get('layer_managed') else []
            niveles = [primero((n for n in catalogo['levels'] if float(n['elevation']) == c), "el nivel no figura en el catálogo de niveles") for c in cotas] or [None]
            for orden, nivel in enumerate(niveles):
                comun = {'schema': 1, 'drain_id': datos['id'], **({'display_level_id': nivel['id']} if nivel else {})}
                rotulo = msp.add_text(texto, height=BA.ROTULO, dxfattribs={'layer': capa, 'insert': punto})
                _xdata(msp, rotulo, {'kind': 'drain_label', **comun})
                hechos.append(rotulo)
                if orden == 0:
                    continue
                for trazo in BA.simbolo(datos):
                    dibujo = msp.add_lwpolyline([BA.a_planta(datos, p) for p in trazo['points']], close=trazo['closed'],
                                                dxfattribs={'layer': capa})
                    _xdata(msp, dibujo, {'kind': 'drain_symbol', **comun})
                    hechos.append(dibujo)
        return hechos

    def _new_details(self,document):
        """Plan drawing of what is inside a column's outline: the steel
        profile(s), or the concrete section inside its covering."""
        from .architectural import metadata,_xdata
        from .sections import column_geometry
        msp=document.doc.modelspace()
        made=[]
        for e in self._current(msp,'column'):
            m=metadata(e)
            if m.get('shape')!='steel' and not float(m.get('cover') or 0):
                continue
            try:
                secs=column_geometry(m['center'],m)['sections']
            except (ValueError, KeyError, TypeError) as exc:
                self.issues.append(f"Pilar {m.get('name') or m['id'][:8]}: sin detalle en planta ({exc})")
                continue
            for sec in secs:
                d=msp.add_lwpolyline(sec,close=True,dxfattribs={'layer':e.dxf.layer})
                _xdata(msp,d,{'kind':'column_detail','schema':1,'column_id':m['id']})
                made.append(d)
            from .recubrimientos_pilar import capas_geometricas
            from .geom import polygon as poligonos
            cota = float(m.get('base', 0)) + 1e-7
            for papel, franjas in capas_geometricas(m, self.result).items():
                for franja in franjas:
                    if not franja['base'] <= cota < franja['base'] + franja['height']:
                        continue
                    capa = 'ARQ-AISLAMIENTOS' if papel == 'INSULATION' else 'ARQ-PARTICIONES'
                    for exterior, huecos in poligonos.merge(franja['pieces']):
                        for contorno in [exterior, *huecos]:
                            # El DXF puede traer solo los portadores. Cada capa nace
                            # al dibujarla y comparte el diario reversible de contornos.
                            color = 3 if papel == 'INSULATION' else 8
                            self._asegurar_capa_contorno(document, capa, color=color)
                            detalle = msp.add_lwpolyline(contorno, close=True, dxfattribs={'layer': capa})
                            _xdata(msp, detalle, {'kind': 'column_detail', 'schema': 1,
                                                'column_id': m['id'], 'cover_role': papel,
                                                'material': franja['material']})
                            made.append(detalle)
        return made
