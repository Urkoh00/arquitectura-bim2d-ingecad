# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: propone muebles contenidos en un recinto y los inserta juntos sin ocupar puertas ni otras piezas.
import math
import unicodedata

from . import muebles, muebles_catalogo
from .architectural import ilegible, metadata, nombre_ilegible
from .geom import origen_local, polygon
from .geom.soldadura import TOLERANCIA
from .ventanas_recinto import franjas, tapa
from .incidencias_ejecucion import primero


def receta(uso):
    texto = "".join(
        c
        for c in unicodedata.normalize("NFD", str(uso).casefold())
        if unicodedata.category(c) != "Mn"
    )
    if "cocina" in texto:
        return ("modulo_bajo", "fregadero_doble", "placa_vitro", "frigorifico")
    if any(palabra in texto for palabra in ("bano", "aseo")):
        return ("inodoro", "mueble_lavabo", "ducha")
    if any(palabra in texto for palabra in ("lavander", "lavadero")):
        return ("lavadora", "termo")
    if "dormitorio" in texto:
        return ("cama_doble", "mesita", "armario_exento")
    if any(palabra in texto for palabra in ("salon", "comedor")):
        return ("sofa_2", "mesa_centro", "aparador")
    raise ValueError("El uso del recinto no tiene una propuesta de amueblado")


def caja(puntos, margen=0):
    x0 = min(p[0] for p in puntos) - margen
    y0 = min(p[1] for p in puntos) - margen
    x1 = max(p[0] for p in puntos) + margen
    y1 = max(p[1] for p in puntos) + margen
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def leer_entidades(dibujo):
    """[(entidad, datos)]. Un elemento con datos dañados puede ser un obstáculo: no se
    amuebla a ciegas y el mensaje dice cuál es."""
    entidades = []
    for entidad in dibujo.modelspace():
        datos = metadata(entidad)
        if datos is None and ilegible(entidad):
            raise ValueError(f"No se puede amueblar: datos dañados en el {nombre_ilegible(entidad)}. "
                             "Repárelo o bórrelo antes (ARQVALIDAR)")
        entidades.append((entidad, datos or {}))
    return entidades


def barridos(dibujo, base, planta=None, altura=0, *, registros=None):
    """Reserva conservadora: círculo completo de giro y piezas de la hoja."""
    from .amueblado_limites import cajas_puertas

    if registros is None:
        registros = [registro for registro in map(metadata, dibujo.modelspace()) if registro]
    return cajas_puertas(dibujo, registros, base, planta, altura, True, 0.04)


#: Separación de la pared: lo fijo va pegado; lo suelto deja sitio al rodapié.
PEGADOS = frozenset(("modulo_bajo", "fregadero_doble", "placa_vitro", "frigorifico", "inodoro",
                     "mueble_lavabo", "ducha", "lavadora", "termo"))
HOLGURA = 0.05
#: Espacio libre delante: primero el cómodo; si no lo hay, el mínimo.
FRENTES = (0.60, 0.40)
#: Paso con que se recorre cada pared.
PASO = 0.05


class _Busqueda:
    """Coloca muebles con la trasera en un lado del recinto, en los ejes de ese lado.

    Un mueble sin girar tiene la trasera hacia +Y (muebles_pared.colocar)."""

    def __init__(self, exterior, interior, ocupadas, ventanas=()):
        if polygon.area(exterior) < 0:
            exterior = exterior[::-1]
        self.interior = interior
        self.ventanas = list(ventanas)
        self.ocupadas = [(polygon.bbox(zona), zona) for zona in ocupadas]
        self.puestos = {}
        self.lados = []
        for a, b in zip(exterior, exterior[1:] + exterior[:1]):
            largo = math.dist(a, b)
            if largo > TOLERANCIA:
                u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
                self.lados.append((a, u, (-u[1], u[0]), largo))     # la normal entra en el recinto
        self.lados.sort(key=lambda lado: -lado[3])

    def _libre(self, piezas):
        caja_piezas = polygon.bbox(piezas)
        return not any(not polygon.boxes_apart(caja_piezas, caja_zona)
                       and polygon.overlap_area(piezas, zona) > TOLERANCIA
                       for caja_zona, zona in self.ocupadas)

    def _dentro(self, piezas):
        superficie = sum(abs(polygon.area(p)) for p in piezas)
        return abs(polygon.overlap_area(piezas, self.interior) - superficie) <= TOLERANCIA

    @staticmethod
    def _rectangulo(a, u, v, s0, s1, t0, t1):
        return [tuple(a[i] + u[i] * s + v[i] * t for i in (0, 1))
                for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]

    def _probar(self, datos, lado, estacion, separacion, frente, despejar=False):
        """Mueble con su esquina trasera en ``estacion`` del lado, o None.

        Nunca tapa una ventana; con ``despejar`` tampoco se pone debajo."""
        a, u, v, _largo = lado
        giro = math.degrees(math.atan2(u[1], u[0])) + 180.0
        local = {**datos, "position": (0.0, 0.0), "rotation": giro}
        huella = muebles.puntos_planta(local, muebles_catalogo.contorno(local))
        s = [p[0] * u[0] + p[1] * u[1] for p in huella]
        t = [p[0] * v[0] + p[1] * v[1] for p in huella]
        ds, dt = estacion - min(s), separacion - min(t)
        punto = tuple(a[i] + u[i] * ds + v[i] * dt for i in (0, 1))
        contorno = [(x + punto[0], y + punto[1]) for x, y in huella]
        piezas = polygon.convex_parts(contorno)
        fin = estacion + max(s) - min(s)
        fondo = separacion + max(t) - min(t)
        # Dos centímetros a los lados y delante, sin valor normativo; detrás está la pared.
        reserva = [self._rectangulo(a, u, v, estacion - 0.02, fin + 0.02, separacion, fondo + 0.02)]
        uso = [self._rectangulo(a, u, v, estacion, fin, fondo, fondo + frente)]
        if not (self._dentro(piezas) and self._dentro(uso) and self._libre(reserva) and self._libre(uso)):
            return None
        if tapa(piezas, float(datos["base"]), float(datos["base"]) + float(datos["height"]), self.ventanas, despejar):
            return None
        return punto, {**datos, "rotation": giro % 360.0}, reserva, (lado, estacion, fin, fondo)

    def _estaciones(self, tipo, lado, ancho):
        ultimo = lado[3] - ancho - 0.02
        if ultimo < 0.02:
            return []
        pasos = int((ultimo - 0.02) / PASO)
        estaciones = [0.02 + PASO * k for k in range(pasos + 1)] + [ultimo]
        if tipo in ("cama_doble", "sofa_2"):
            centro = (lado[3] - ancho) / 2          # centrados, si se puede
            estaciones.sort(key=lambda s: abs(s - centro))
        elif tipo == "mesita" and self.puestos.get("cama_doble", (None,))[0] is lado:
            _lado, inicio, fin, _fondo = self.puestos["cama_doble"]
            estaciones += [inicio - ancho - 0.02, fin + 0.02]
            estaciones.sort(key=lambda s: min(abs(s + ancho - inicio), abs(s - fin)))
        return estaciones

    def _orden_lados(self, tipo):
        if tipo == "mesita" and "cama_doble" in self.puestos:
            junto = self.puestos["cama_doble"][0]
            return [junto, *(lado for lado in self.lados if lado is not junto)]
        if tipo == "aparador" and "sofa_2" in self.puestos:
            n = self.puestos["sofa_2"][0][2]
            return sorted(self.lados, key=lambda lado: lado[2][0] * n[0] + lado[2][1] * n[1])
        return self.lados

    def colocar(self, tipo, datos):
        """(posición, datos) del mueble; la reserva queda anotada. None si no cabe."""
        candidato = None
        if tipo == "mesa_centro":
            candidato = self._ante_el_sofa(datos)
        else:
            separacion = 0.0 if tipo in PEGADOS else HOLGURA
            # Un mueble suelto y bajo solo se pone bajo la ventana si no cabe en otro sitio.
            despejes = (True, False) if self.ventanas and tipo not in PEGADOS else (False,)
            for frente, despejar in ((f, d) for f in FRENTES for d in despejes):
                for lado in self._orden_lados(tipo):
                    for estacion in self._estaciones(tipo, lado, float(datos["width"])):
                        candidato = self._probar(datos, lado, estacion, separacion, frente, despejar)
                        if candidato:
                            break
                    if candidato:
                        break
                if candidato:
                    break
        if candidato is None:
            return None
        punto, colocado, reserva, sitio = candidato
        self.ocupadas.append((polygon.bbox(reserva), reserva))
        self.puestos[tipo] = sitio
        return punto, colocado

    def _ante_el_sofa(self, datos):
        """La mesa de centro no va contra una pared: se centra delante del sofá."""
        if "sofa_2" not in self.puestos:
            return None
        lado, inicio, fin, fondo = self.puestos["sofa_2"]
        estacion = (inicio + fin - float(datos["width"])) / 2
        for distancia in (0.45, 0.40, 0.35):
            candidato = self._probar(datos, lado, estacion, fondo + distancia, 0.40)
            if candidato:
                return candidato
        return None


def proponer(dibujo, entidad):
    registro = metadata(entidad) or {}
    if registro.get("kind") != "space":
        raise ValueError("Seleccione un recinto del modelo")
    from . import bano_distribucion

    if bano_distribucion.es_accesible(registro.get("use", "")):
        return bano_distribucion.proponer(dibujo, entidad)
    exterior = [tuple(p) for p in entidad.get_points("xy")]
    interior = polygon.convex_parts(exterior)
    for isla in registro.get("islands", ()):
        interior = polygon.subtract(interior, isla)
    base = float(registro.get("base", 0))
    from .amueblado_limites import nivel_id, solapa_altura
    from .frame import reconcile
    from .levels import load
    from .wall_constraints import resolve

    catalogo = load(dibujo)
    planta = nivel_id(dibujo, registro, catalogo)
    if planta is None:
        raise ValueError("El recinto no tiene una planta identificable")
    nivel = primero((n for n in catalogo['levels'] if n['id'] == planta), "el nivel no figura en el catálogo de niveles")
    # La instantánea pertenece a esta propuesta; otra orden vuelve a leer el dibujo actual.
    entidades = leer_entidades(dibujo)
    registros = [datos for _otra, datos in entidades if datos]
    ocupadas = [polygon.convex_parts(zona) for zona in barridos(
        dibujo, base, planta, registro["height"], registros=registros)]
    existentes = set()
    for otra, datos in entidades:
        if datos.get('kind') == 'furniture':
            if nivel_id(dibujo, datos, catalogo) != planta:
                continue
            datos = reconcile(otra, datos)
        elif datos.get('kind') == 'column':
            datos = resolve(reconcile(otra, datos), catalogo, dibujo)
        cota = float(datos.get("base", 0))
        altura = float(datos.get("height", 0))
        if not solapa_altura(base, registro['height'], cota, altura):
            continue
        if datos.get("kind") == "furniture":
            contorno = muebles.puntos_planta(datos, muebles_catalogo.contorno(datos))
            ocupadas.append(polygon.convex_parts(contorno))
            if datos.get("space_id") == registro["id"]:
                existentes.add(datos["furniture_type"])
        elif datos.get("kind") == "column" and otra.dxftype() == "LWPOLYLINE":
            ocupadas.append(
                polygon.convex_parts([tuple(p) for p in otra.get_points("xy")])
            )
    origen = origen_local.elegir(exterior) or (0.0, 0.0)
    busqueda = _Busqueda([origen_local.a_local(p, origen) for p in exterior],
                         [origen_local.lazo_local(p, origen) for p in interior],
                         [[origen_local.lazo_local(p, origen) for p in zona] for zona in ocupadas],
                         franjas(dibujo, registro["id"], origen=origen))
    elegidas = []
    omitidas = []
    for tipo in receta(registro.get("use", "")):
        if tipo in existentes:
            omitidas.append((tipo, "Ya existe en el recinto"))
            continue
        elevacion = 0.9 if tipo == "placa_vitro" else 1.2 if tipo == "termo" else 0
        datos = {**muebles_catalogo.definicion(tipo), "base": base + elevacion,
                 "level_id": planta, "level": nivel['name']}
        if elevacion + datos["height"] > registro["height"] + TOLERANCIA:
            omitidas.append((tipo, "No cabe en la altura del recinto"))
            continue
        encontrada = busqueda.colocar(tipo, datos)
        if encontrada:
            punto, colocado = encontrada
            elegidas.append((origen_local.a_dibujo(punto, origen), colocado))
        else:
            omitidas.append(
                (tipo, "No cabe contra una pared con espacio delante, sin invadir puertas u otros muebles ni tapar ventanas")
            )
    return {"recinto_id": registro["id"], "colocadas": elegidas, "omitidas": omitidas}


def amueblar(ctx, punto):
    """Busca el recinto de la planta activa y aplica la propuesta en un solo Deshacer."""
    from core.layers import NewLayerCommand
    from .compat import require_document
    from .levels import load
    from .level_layers import RouteLevels
    from .transactions import SafeArchitecturalCommand

    documento = require_document(ctx)
    catalogo = load(documento)
    nivel = primero((n for n in catalogo["levels"] if n["id"] == catalogo["active"]), "el nivel no figura en el catálogo de niveles")
    candidatos = []
    for entidad in documento.doc.modelspace():
        datos = metadata(entidad) or {}
        if datos.get("kind") != "space" or entidad.dxftype() != "LWPOLYLINE":
            continue
        from .amueblado_limites import nivel_id
        if nivel_id(documento.doc, datos, catalogo) != nivel['id']:
            continue
        contorno = [tuple(p) for p in entidad.get_points("xy")]
        if polygon.point_in_polygon(punto, contorno) and not any(
            polygon.point_in_polygon(punto, isla) for isla in datos.get("islands", ())
        ):
            candidatos.append(entidad)
    if len(candidatos) != 1:
        raise ValueError(
            "El punto debe identificar un único recinto de la planta activa"
        )
    informe = proponer(documento.doc, candidatos[0])
    if not informe["colocadas"]:
        return informe
    ordenes = []
    if muebles.CAPA not in documento.doc.layers:
        ordenes.append(NewLayerCommand(muebles.CAPA, color=6))
    ordenes.extend(
        muebles.CrearMueble(posicion, datos) for posicion, datos in informe["colocadas"]
    )
    ordenes.append(RouteLevels())
    ctx.execute(SafeArchitecturalCommand("ARQ amueblar recinto", ordenes))
    return informe
