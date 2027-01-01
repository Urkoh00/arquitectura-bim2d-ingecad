# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide en el modelo las partidas de K y qsol,jul (áreas interiores, encuentros y huecos), sin interfaz.
"""Medición de la envolvente térmica a partir de los recintos interiores.

Criterio (se escribe en el informe):

- La envolvente es el contorno de los recintos de clase «interior». Cada tramo
  de contorno se atraviesa hacia fuera: si al otro lado del muro hay otro
  recinto interior es una partición (no cuenta); si no, es envolvente.
- Áreas y longitudes por la cara interior (dimensiones interiores), coherentes
  con los Ψi del DA DB-HE/3 (5.1.2). Altura de cada tramo: la libre del recinto.
- Muro de categoría medianera: btr = 0 (fuera de K y de la compacidad). Sótano:
  contacto con el terreno.
- Suelo del nivel más bajo: contacto con el terreno. Suelo sin recinto debajo:
  contacto con el aire exterior. Techo sin recinto encima: cubierta.
- Encuentros medidos: jambas, dinteles (o capialzado con persiana) y alféizares
  de los huecos; pilares en fachada (no en esquina); esquinas; frentes de
  forjado; encuentro con cubierta; suelo con terreno o aire.
- No se miden: umbrales de puertas, encuentros de medianera, puntuales (χ).
"""

from .geom.tolerancias import (
    COINCIDENCIA_NIVEL_TERMICO,
)
from .indice_orden import entidades as entidades_de_orden
import math

from .geom import polygon as P
from .geom.soldadura import TOLERANCIA

PASO = 0.01
ALCANCE_MAXIMO = 3.0
MARGEN = 0.05
TOL_NIVEL = COINCIDENCIA_NIVEL_TERMICO
#: Un cambio de menos de un milímetro en lo que hay tras un lado no se separa.
TROZO_MINIMO = 1e-3
#: Distancia por fuera de un lado a la que un recinto o un muro puede cambiarlo.
ALCANCE_VECINOS = 1.0
SENO_ESQUINA = math.sin(math.radians(10))
#: Una esquina del atlas es la del edificio: los quiebros de menos de 10 cm
#: (un pilar que asoma unos milímetros) no cuentan.
TRAMO_MINIMO_ESQUINA = 0.10


def _caja(poligono):
    xs = [p[0] for p in poligono]
    ys = [p[1] for p in poligono]
    return min(xs), min(ys), max(xs), max(ys)


def _solidos(parte):
    piezas = [(("muro", wid), pc) for wid, geo in parte.walls.items() for pc in geo.get("pieces", ())]
    piezas += [(("pilar", cid), poligono) for cid, poligono in parte.columns.items()]
    return [(ref, pc, _caja(pc)) for ref, pc in piezas]


def _atravesar(punto, normal, solidos):
    """Sólidos atravesados desde ``punto`` hacia ``normal`` y distancia de salida (o None)."""
    fin = (punto[0] + normal[0] * ALCANCE_MAXIMO, punto[1] + normal[1] * ALCANCE_MAXIMO)
    caja = (min(punto[0], fin[0]), min(punto[1], fin[1]), max(punto[0], fin[0]), max(punto[1], fin[1]))
    cerca = [(ref, pc) for ref, pc, c in solidos
             if c[0] <= caja[2] and c[2] >= caja[0] and c[1] <= caja[3] and c[3] >= caja[1]]
    tocados = []
    t = 4 * TOLERANCIA
    while t <= ALCANCE_MAXIMO:
        q = (punto[0] + normal[0] * t, punto[1] + normal[1] * t)
        dentro = [ref for ref, pc in cerca if P.point_in_polygon(q, pc)]
        if not dentro:
            return tocados, t
        tocados.extend(ref for ref in dentro if ref not in tocados)
        t += PASO
    return tocados, None


def _dentro(punto, sala):
    room = sala["room"]
    return P.point_in_polygon(punto, room["outer"]) and not any(
        P.point_in_polygon(punto, h) for h in room.get("holes", ()))


def _solapan(a, b):
    return a["base"] < b["base"] + b["altura"] - TOL_NIVEL and b["base"] < a["base"] + a["altura"] - TOL_NIVEL


def _area_comun(piezas_a, piezas_b):
    """Área común de dos listas de piezas convexas."""
    total = 0.0
    for p in piezas_a:
        for q in piezas_b:
            corte = P.convex_intersection(p, q)
            if corte:
                total += abs(P.area(corte))
    return total


def _huella_solidos(result, cota):
    """Piezas convexas de muros y pilares a la cota ``cota``: apoyan o cubren un recinto."""
    from .geom.spaces import network_at

    parte = network_at(result, cota)
    piezas = []
    for _ref, pieza, _caja_pieza in _solidos(parte):
        piezas.extend(P.convex_parts(P.ccw(list(pieza))))
    return piezas


def transmitancia_capas(capas, elemento, zona, biblioteca):
    """(U, motivo) de una composición [(espesor, material)] con la biblioteca térmica."""
    from . import higrotermia

    if biblioteca is None:
        return None, "biblioteca térmica no instalada"
    if not capas:
        return None, "sin composición por capas"
    from .biblioteca_termica import resolver_capas

    capas, motivo = resolver_capas(biblioteca, capas)
    if motivo:
        return None, motivo
    calculo = higrotermia.comprobar(biblioteca, [(m, e) for e, m in capas], elemento=elemento,
                                    zona=zona if zona in higrotermia.ZONAS else "C")
    return calculo["U"], ""

# Alias interno conservado para los módulos que aún usan este nombre.
_u_capas = transmitancia_capas


#: en el lugar de la U: ahí la cubierta está abierta por una ventana de tejado o una buhardilla
HUECO = "hueco"


def _cubiertas(dibujo, zona, biblioteca):
    """[(piezas, U, motivo, nombre)] de las cubiertas BIM del dibujo, sin sus patios.

    Los huecos de sus ventanas y buhardillas van aparte, con ``HUECO`` y su parte de ``energia``."""
    from .cubiertas_huecos import energia
    from .architectural import metadata
    from .cubiertas_cad import leer

    salida = []
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != "roof":
            continue
        registro = leer(entidad)
        capas = [(c["thickness"], c["material"]) for c in registro.get("layers") or []]
        u, motivo = _u_capas(capas, "cubierta", zona, biblioteca)
        ox, oy = registro["origin_xy"]
        exterior, *patios = ([(p[0] + ox, p[1] + oy) for p in anillo] for anillo in
                             (registro["solution"]["outer"], *registro["solution"]["holes"]))
        piezas = P.convex_parts(exterior)
        for patio in patios:
            piezas = P.subtract(piezas, patio)
        for parte in energia(registro):
            piezas = [trozo for pieza in piezas for trozo in P.convex_difference(pieza, P.ccw(list(parte["anillo"])))]
            salida.append(([P.ccw(list(parte["anillo"]))], HUECO, "", parte))
        salida.append((piezas, u, motivo, registro.get("name") or "Cubierta"))
    return salida


def _salas(dibujo, result, avisos):
    from . import space_envelope as SE
    from .exchange import read_spaces

    limites = SE.boundaries(dibujo)
    espesores = {lim["id"]: float(lim["thickness"]) for lim in limites if lim.get("id")}
    salas = []
    for ident, m, entidad in read_spaces(dibujo):
        if (m.get("enclosure") or "interior") != "interior":
            continue
        nombre = m.get("name") or "Recinto"
        room, por_que = SE.outline(m, result, entidad)
        if room is None:
            avisos.append(f"Recinto {nombre}: {'dentro de un muro' if por_que == 'muro' else 'no cerrado'}; "
                          "no entra en la envolvente")
            continue
        envolvente = SE.resolve(m, room, limites)
        inferior = [espesores[i] for i in envolvente["lower_limit_ids"] if i in espesores]
        salas.append({"id": ident, "nombre": nombre, "room": room, "base": envolvente["base"],
                      "altura": envolvente["height"], "volumen": envolvente["volume"],
                      "planta": m.get("level"), "nivel_id": m.get("level_id"),
                      "envolvente": envolvente,
                      "area": room["area"], "espesor_forjado": max(inferior) if inferior else None})
    return salas


def _tramos(sala, salas, result, registros):
    """Tramos del contorno de ``sala`` que son envolvente: dicts con tipo, muro y medidas."""
    from .geom.spaces import network_at
    from .wall_categories import category

    parte = network_at(result, sala["base"] + 4 * TOLERANCIA)
    solidos = _solidos(parte)
    vecinas = [s for s in salas if s is not sala and _solapan(s, sala)]
    marcas = [p for otra in vecinas for p in otra["room"]["outer"]]
    marcas += [p for _ref, pieza, _c in solidos for p in pieza]
    borde = sala["room"]["outer"]
    tramos = []

    def clasificar(a, b, normal):
        """El trozo a–b: dict de envolvente, "interior" si da a otro recinto o
        "testa" si detrás hay un muro visto de punta."""
        medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        tocados, salida = _atravesar(medio, normal, solidos)
        if salida is None:
            return "testa"
        mas_alla = (medio[0] + normal[0] * (salida + MARGEN), medio[1] + normal[1] * (salida + MARGEN))
        if any(_dentro(mas_alla, otra) for otra in vecinas):
            return "interior"
        largo = math.dist(a, b)
        for clase, ident in tocados:
            if clase == "muro" and len(tocados) > 1 and largo <= 1.5 * float(registros[ident]["thickness"]):
                p, q = registros[ident]["a"], registros[ident]["b"]
                eje = math.dist(p, q) or 1.0
                if abs((q[0] - p[0]) * normal[0] + (q[1] - p[1]) * normal[1]) > 0.9 * eje:
                    return "testa"
        muro = next((ident for clase, ident in tocados if clase == "muro"), None)
        tipo = "fachada"
        if muro is not None:
            categoria = category(registros[muro])
            tipo = {"medianera": "medianera", "sotano": "terreno"}.get(categoria, "fachada")
        return {"a": a, "b": b, "largo": largo, "normal": normal, "muro": muro, "tipo": tipo,
                "espesor": salida, "pilar": any(c == "pilar" for c, _i in tocados)}

    for i, a in enumerate(borde):
        b = borde[(i + 1) % len(borde)]
        largo = math.dist(a, b)
        if largo <= 10 * TOLERANCIA:
            continue
        normal = ((b[1] - a[1]) / largo, -(b[0] - a[0]) / largo)  # ccw: fuera a la derecha
        # Un lado puede dar en parte a otro recinto y en parte al exterior: se corta
        # donde puede cambiar lo que hay detrás y después se unen los trozos iguales.
        trozos = []
        for p, q in _cortar(a, b, largo, normal, marcas):
            trozos.append(clasificar(p, q, normal))
            if isinstance(trozos[-1], str):
                trozos[-1] = {"a": p, "b": q, "clase": trozos[-1]}
        tramos.extend(_unir(trozos))
    # Un tramo que solo atraviesa un pilar toma el muro de sus vecinos.
    for i, tramo in enumerate(tramos):
        if tramo["muro"] is None:
            vecinos = [tramos[i - 1], tramos[(i + 1) % len(tramos)]]
            tramo["muro"] = next((v["muro"] for v in vecinos if v["muro"]), None)
    return tramos


def _cortar(a, b, largo, normal, marcas):
    """Trozos de a–b entre las proyecciones de las ``marcas`` que quedan cerca, por fuera."""
    u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
    estaciones = []
    for p in marcas:
        dx, dy = p[0] - a[0], p[1] - a[1]
        t = dx * u[0] + dy * u[1]
        if TROZO_MINIMO < t < largo - TROZO_MINIMO \
                and -TROZO_MINIMO <= dx * normal[0] + dy * normal[1] <= ALCANCE_VECINOS:
            estaciones.append(t)
    cortes = [0.0]
    for t in sorted(estaciones):
        if t - cortes[-1] > TROZO_MINIMO:
            cortes.append(t)
    cortes.append(largo)
    puntos = [a, *((a[0] + u[0] * t, a[1] + u[1] * t) for t in cortes[1:-1]), b]
    return list(zip(puntos, puntos[1:]))


def _unir(trozos):
    """Los tramos de envolvente de un lado, sin los cortes que no separan nada."""
    def envolvente(t):
        return t is not None and "clase" not in t

    # Un muro visto de punta (testa) o un pilar no cambian la fachada que los tiene a
    # los dos lados. Entre una fachada y otro recinto, la testa es la de su partición.
    for i, trozo in enumerate(trozos):
        previo = trozos[i - 1] if i else None
        siguiente = next((t for t in trozos[i + 1:] if t.get("clase") != "testa"), None)
        if trozo.get("clase") == "testa":
            junto = [t for t in (previo, siguiente) if t is not None]
            if junto and all(envolvente(t) for t in junto):
                trozos[i] = {**junto[0], "a": trozo["a"], "b": trozo["b"],
                             "largo": math.dist(trozo["a"], trozo["b"])}
        elif envolvente(trozo) and trozo["muro"] is None:
            vecino = next((t for t in (previo, siguiente) if envolvente(t) and t["muro"]), None)
            if vecino is not None:
                trozos[i] = {**trozo, "muro": vecino["muro"], "tipo": vecino["tipo"]}
    salida = []
    for trozo in trozos:
        if not envolvente(trozo):
            salida.append(None)
        elif salida and salida[-1] is not None and (salida[-1]["muro"], salida[-1]["tipo"]) == (
                trozo["muro"], trozo["tipo"]):
            unido = salida[-1]
            mayor = max((unido, trozo), key=lambda t: t["largo"])
            salida[-1] = {**unido, "b": trozo["b"], "largo": math.dist(unido["a"], trozo["b"]),
                          "espesor": mayor["espesor"], "pilar": unido["pilar"] or trozo["pilar"]}
        else:
            salida.append(dict(trozo))
    return [t for t in salida if t is not None]


def _pilares(sala, tramos, result):
    """Pilares integrados en un tramo de fachada de la sala (no en esquina): [(id, lado, tramo)]."""
    from .geom.spaces import network_at

    parte = network_at(result, sala["base"] + 4 * TOLERANCIA)
    salida = []
    for cid, poligono in parte.columns.items():
        centro = (sum(p[0] for p in poligono) / len(poligono), sum(p[1] for p in poligono) / len(poligono))
        junto = []
        for tramo in tramos:
            if tramo["tipo"] != "fachada":
                continue
            ax, ay = tramo["a"]
            dx, dy = tramo["b"][0] - ax, tramo["b"][1] - ay
            t = ((centro[0] - ax) * dx + (centro[1] - ay) * dy) / (tramo["largo"] ** 2)
            fondo = (centro[0] - ax) * tramo["normal"][0] + (centro[1] - ay) * tramo["normal"][1]
            if -TOLERANCIA <= t <= 1 + TOLERANCIA and -TOLERANCIA < fondo <= tramo["espesor"] + MARGEN:
                junto.append(tramo)
        # En esquina el pilar queda tras dos tramos no paralelos: el atlas no lo trata.
        if junto and all(abs(t["normal"][0] * junto[0]["normal"][1] - t["normal"][1] * junto[0]["normal"][0])
                         <= SENO_ESQUINA for t in junto):
            x0, y0, x1, y1 = _caja(poligono)
            salida.append((cid, max(x1 - x0, y1 - y0), junto[0]))
    return salida


def medir(dibujo, *, trazabilidad=False, limites_espacio=False):
    """Partidas de la envolvente para ``he_global.calcular``."""
    from . import he_envolvente as HE
    from . import he_huecos
    from . import particiones_virtuales as VP
    from . import puentes_termicos as T
    from .biblioteca_termica import cargar
    from .geom.bands import solve_records
    from .fijos import tiene as tiene_fijos
    from .protecciones import tiene_capialzado
    from .he_global import config
    from .parameters_arq import general_options
    from .unidades_exportacion import exigir_metros

    exigir_metros(dibujo, "HEGLOBAL")
    general = general_options(dibujo)
    datos = config(general)
    zona = general.get("zona_cte")
    biblioteca = cargar()
    modelo = HE.preparar(dibujo)
    registros = modelo["muros"]
    result = solve_records(list(registros.items()), modelo["pilares"], VP.read(dibujo))
    pendientes = []
    salas = _salas(dibujo, result, pendientes)
    cubiertas = _cubiertas(dibujo, zona, biblioteca)
    referencias = {"opacos": [], "huecos": [], "encuentros": []}
    referencias_muros = {}
    referencia_actual = {}

    def de_sala(sala):
        return {"id": sala["id"], "planta": sala["planta"], "nivel_id": sala["nivel_id"],
                "referencia": "recinto", "orientacion": None}

    u_muro = {}

    def u_de_muro(ident):
        if ident not in u_muro:
            registro = registros[ident]
            elemento = "terreno" if registro.get("wall_category") == "sotano" else "fachada"
            u_muro[ident] = _u_capas(registro.get("layers") or [], elemento, zona, biblioteca)
        return u_muro[ident]

    def nombre_muro(ident):
        registro = registros.get(ident) or {}
        # el nombre por defecto de un muro ya es «Muro»: no se repite
        nombre = registro.get('name') or 'Muro'
        return f"{nombre if nombre.casefold().startswith('muro') else 'Muro ' + nombre} ({str(ident)[:6]})"

    def grupo(familia):
        elegido = datos["psi"].get(familia)
        return (elegido, False) if elegido else (T.desfavorable(familia), True)

    encuentros = []

    def encuentro(familia, longitud, descripcion, u, columna=None, motivo_u=""):
        g, supuesto = grupo(familia) if familia in T.ELEGIBLES else (1, False)
        partida = {"familia": familia, "grupo": g, "supuesto": supuesto, "longitud": longitud,
                   "descripcion": f"{T.ATLAS[familia][0]} · {descripcion}", "psi": None,
                   "motivo": "", "fuera_de_tabla": False}
        if u is None:
            partida["motivo"] = motivo_u or "U del muro sin calcular"
        elif T.ATLAS[familia][1] and columna is None:
            partida["motivo"] = f"{T.NOMBRES[T.ATLAS[familia][1]]} sin valor"
        else:
            partida["psi"], partida["fuera_de_tabla"] = T.psi(familia, g, u, columna)
        encuentros.append(partida)
        if trazabilidad:
            referencias["encuentros"].append(dict(referencia_actual))

    area_muro = {}
    tipo_muro = {}
    suelos, techos = [], []
    en_cubierta = {}                                # ventanas de tejado y buhardillas sobre los recintos
    base_minima = min((s["base"] for s in salas), default=0.0)
    for sala in salas:
        referencia_actual = de_sala(sala)
        tramos = _tramos(sala, salas, result, registros)
        debajo = [s for s in salas if s is not sala and s["base"] < sala["base"] - TOL_NIVEL
                  and s["base"] + s["altura"] <= sala["base"] + 2 * TOL_NIVEL]
        encima = [s for s in salas if s is not sala and s["base"] >= sala["base"] + sala["altura"] - TOL_NIVEL
                  and s["base"] <= sala["base"] + sala["altura"] + 3 * TOL_NIVEL]
        en_terreno = sala["base"] <= base_minima + TOL_NIVEL
        piezas = sala["room"]["pieces"]
        bajo = 0.0 if en_terreno else min(sala["area"], sum(
            _area_comun(piezas, s["room"]["pieces"]) for s in debajo)
            + _area_comun(piezas, _huella_solidos(result, sala["base"] - MARGEN)))
        sobre = min(sala["area"], sum(_area_comun(piezas, s["room"]["pieces"]) for s in encima)
                    + _area_comun(piezas, _huella_solidos(result, sala["base"] + sala["altura"] + MARGEN)))
        if en_terreno:
            suelos.append((sala, "terreno", sala["area"]))
        elif sala["area"] - bajo > 1e-3:
            suelos.append((sala, "aire", sala["area"] - bajo))
        partes_techo = _techo(sala, encima, result, cubiertas, datos, sala["area"] - sobre, en_cubierta)
        if sala["area"] - sobre > 1e-3:
            techos.extend((sala, *parte) for parte in partes_techo)
        u_suelo = datos["u_suelo_terreno"] if en_terreno else datos["u_suelo_aire"]
        for tramo in tramos:
            ident = tramo["muro"]
            if ident is None:
                pendientes.append(f"Recinto {sala['nombre']}: tramo de envolvente sin muro reconocible")
                continue
            clave = (ident, tramo["tipo"])
            area_muro[clave] = area_muro.get(clave, 0.0) + tramo["largo"] * sala["altura"]
            tipo_muro[ident] = tramo["tipo"]
            if trazabilidad:
                referencias_muros.setdefault(clave, []).append({
                    **de_sala(sala), "id": ident, "referencia": "muro",
                    "orientacion": HE.orientacion_fachada(tramo["normal"], general.get("norte", 0)),
                })
            if tramo["tipo"] != "fachada":
                continue
            u, motivo = u_de_muro(ident)
            lugar = f"{sala['nombre']}, {nombre_muro(ident)}"
            if en_terreno:
                encuentro("solera", tramo["largo"], lugar, u, u_suelo,
                          motivo or ("" if u_suelo else "U del suelo en contacto con el terreno sin declarar"))
            elif bajo > 1e-3:
                encuentro("frente_forjado", tramo["largo"], lugar, u, sala["espesor_forjado"] or 0.25, motivo)
            else:
                encuentro("forjado_aire", tramo["largo"], lugar, u, u_suelo,
                          motivo or ("" if u_suelo else "U del suelo en contacto con el aire sin declarar"))
            if sala["area"] - sobre > 1e-3:
                u_techo, sin_techo = _u_techo_en(tramo, cubiertas, datos)
                encuentro("cubierta", tramo["largo"], lugar, u, u_techo, motivo or sin_techo)
        for i, tramo in enumerate(tramos):
            siguiente = tramos[(i + 1) % len(tramos)]
            if len(tramos) < 2 or tramo["tipo"] != "fachada" or siguiente["tipo"] != "fachada" \
                    or math.dist(tramo["b"], siguiente["a"]) > 10 * TOLERANCIA \
                    or min(tramo["largo"], siguiente["largo"]) < TRAMO_MINIMO_ESQUINA:
                continue
            d1 = (tramo["b"][0] - tramo["a"][0], tramo["b"][1] - tramo["a"][1])
            d2 = (siguiente["b"][0] - siguiente["a"][0], siguiente["b"][1] - siguiente["a"][1])
            seno = (d1[0] * d2[1] - d1[1] * d2[0]) / (tramo["largo"] * siguiente["largo"])
            if abs(seno) < SENO_ESQUINA:
                continue
            u, motivo = u_de_muro(tramo["muro"]) if tramo["muro"] else (None, "muro sin reconocer")
            familia = "esquina_saliente" if seno > 0 else "esquina_entrante"
            encuentro(familia, sala["altura"], sala["nombre"], u, None, motivo)
        for cid, lado, tramo in _pilares(sala, tramos, result):
            u, motivo = u_de_muro(tramo["muro"]) if tramo["muro"] else (None, "muro sin reconocer")
            encuentro("pilar", sala["altura"], f"{sala['nombre']}, pilar {cid}", u, lado, motivo)

    huecos = []
    restar = {}
    for registro in modelo["huecos"]:
        ident = registro.get("wall_id")
        if registro.get("type") not in ("door", "window") or tipo_muro.get(ident) not in ("fachada", "terreno"):
            continue
        datos_hueco = he_huecos.validar(registro)
        if datos_hueco["he_envolvente"] == "no":
            continue
        area = float(registro["width"]) * float(registro["height"])
        restar[ident] = restar.get(ident, 0.0) + area
        clase = "Puerta" if registro["type"] == "door" else "Ventana"
        nombre = f"{clase} {registro.get('mark') or str(registro['id'])[:6]}"
        geometria = HE.contexto(registro, modelo, general)
        solares = he_huecos.factores_solares(registro, geometria)
        uh, motivo_uh = he_huecos.uh_efectiva(registro, datos_hueco)
        huecos.append({
            "descripcion": nombre, "btr": 1, "area": area, "U": uh, "clase_aire": datos_hueco["he_clase_aire"],
            "motivo": "" if uh is not None else motivo_uh,
            "orientacion": geometria.get("orientacion"),
            "g": solares["g"], "Fsh": solares["Fsh"], "FF": solares["FF"], "FF_origen": solares["FF_origen"],
            "motivo_solar": solares["motivo"],
            "sin_vidrio": registro["type"] == "door" and datos_hueco["he_fraccion_vidrio"] == 0 and not tiene_fijos(registro),
        })
        if trazabilidad:
            sombra = geometria.get("sombra") or {}
            referencia_actual = {
                "id": registro["id"], "referencia": "hueco", "planta": registro.get("level"),
                "nivel_id": registro.get("level_id"), "orientacion": geometria.get("orientacion"),
                "perfil_sombras": sombra.get("perfil"),
                "motivo_sombras": geometria.get("motivo_clima") or geometria.get("motivo")
                or ("" if sombra.get("perfil") is not None else "El modelo no entrega un perfil de sombras"),
                "origen_U": "Datos térmicos del hueco y su composición declarada",
            }
            referencias["huecos"].append(dict(referencia_actual))
        u, motivo = u_de_muro(ident)
        ancho, alto = float(registro["width"]), float(registro["height"])
        lugar = f"{nombre}, {nombre_muro(ident)}"
        encuentro("jamba", 2 * alto, lugar, u, uh, motivo or ("" if uh else "Uh sin declarar"))
        superior = "capialzado" if tiene_capialzado(registro) else "dintel"
        encuentro(superior, ancho, lugar, u, uh, motivo or ("" if uh else "Uh sin declarar"))
        if registro["type"] == "window":
            encuentro("alfeizar", ancho, lugar, u, uh, motivo or ("" if uh else "Uh sin declarar"))

    opacos = []
    for (ident, tipo), bruta in area_muro.items():
        neta = bruta - restar.get(ident, 0.0) if tipo != "medianera" else bruta
        if neta < -1e-6:
            pendientes.append(f"{nombre_muro(ident)}: los huecos superan el área del muro")
            neta = 0.0
        u, motivo = u_de_muro(ident) if tipo != "medianera" else (None, "")
        opacos.append({"descripcion": nombre_muro(ident), "tipo": tipo, "btr": 0 if tipo == "medianera" else 1,
                       "area": neta, "U": u, "motivo": motivo})
        if trazabilidad:
            origenes = referencias_muros[(ident, tipo)]
            referencia = {"id": ident, "referencia": "muro",
                          "origen_U": "Composición del muro y biblioteca térmica del proyecto"}
            faltas = []
            for campo in ("planta", "nivel_id", "orientacion"):
                valores = {origen[campo] for origen in origenes}
                referencia[campo] = tuple(valores)[0] if len(valores) == 1 else None
                if campo != "nivel_id" and referencia[campo] is None:
                    faltas.append(campo + ": el total abarca varias referencias o no está resuelto")
            referencia["motivo_localizacion"] = "; ".join(faltas)
            referencias["opacos"].append(referencia)
    for sala, contacto, area in suelos:
        clave = "u_suelo_terreno" if contacto == "terreno" else "u_suelo_aire"
        u = datos[clave]
        opacos.append({"descripcion": f"Suelo de {sala['nombre']} ({contacto})", "tipo": f"suelo_{contacto}",
                       "btr": 1, "area": area, "U": u,
                       "motivo": "" if u is not None else f"declare la U del suelo en contacto con el {contacto}"})
        if trazabilidad:
            referencias["opacos"].append({**de_sala(sala), "orientacion": "Horizontal",
                                          "origen_U": "U declarada en HEGLOBAL; " + (datos.get("referencia") or "sin referencia documental")})
    for sala, area, u, motivo in techos:
        opacos.append({"descripcion": f"Techo de {sala['nombre']} (cubierta)", "tipo": "cubierta",
                       "btr": 1, "area": area, "U": u, "motivo": motivo})
        if trazabilidad:
            referencias["opacos"].append({**de_sala(sala),
                                          "origen_U": "U de cubierta resuelta por el modelo de envolvente",
                                          "motivo_localizacion": "El modelo mide su proyección interior; no desglosa orientaciones de faldones"})
    from .cubiertas_huecos import nombre as nombre_pieza
    for parte in en_cubierta.values():
        pieza, titulo = parte["pieza"], nombre_pieza(parte["pieza"])
        huecos.append({"descripcion": titulo if pieza["tipo"] == "ventana" else "Ventana de " + titulo, "btr": 1,
                       "area": parte["ventana"], "U": pieza["u_value"], "clase_aire": pieza["air_class"],
                       "motivo": "" if pieza["u_value"] is not None else "U sin declarar en su ficha",
                       "orientacion": None, "g": None, "Fsh": None, "FF": None, "FF_origen": None, "sin_vidrio": False,
                       "motivo_solar": "hueco de la cubierta: el plugin no calcula su ganancia solar"})
        if trazabilidad:
            referencias["huecos"].append({"id": pieza["id"], "referencia": "hueco de cubierta",
                                          "planta": None, "orientacion": None,
                                          "origen_U": "U declarada en el hueco de la cubierta",
                                          "perfil_sombras": None,
                                          "motivo_sombras": "El modelo no calcula el perfil del hueco de cubierta"})
        if parte["opaco"]:
            opacos.append({"descripcion": "Paredes y cubierta de " + titulo, "tipo": "cubierta", "btr": 1,
                           "area": parte["opaco"], "U": pieza["u_opaque"],
                           "motivo": "" if pieza["u_opaque"] is not None else "U de paredes y cubierta sin declarar en su ficha"})
            if trazabilidad:
                referencias["opacos"].append({"id": pieza["id"], "referencia": "pieza de cubierta",
                                              "planta": None, "orientacion": None,
                                              "origen_U": "U declarada en la pieza de la cubierta"})
    resultado = {"opacos": opacos, "huecos": huecos, "encuentros": encuentros,
            "volumen": sum(s["volumen"] for s in salas), "area_util": sum(s["area"] for s in salas),
            "recintos": len(salas), "pendientes": pendientes}
    if trazabilidad:
        resultado["exportacion"] = referencias
    if limites_espacio:
        from .he_limites_espacio import generar

        resultado["limites_espacio"] = generar(modelo, result, salas)
    return resultado


def _u_cubierta(u, motivo, nombre, datos):
    """(U, motivo) de una cubierta; sin capas, la U declarada del proyecto."""
    if u is not None:
        return u, ""
    if datos["u_cubierta"] is not None:
        return datos["u_cubierta"], ""
    return None, (f"{nombre}: {motivo}; o declare la U de la cubierta" if nombre
                  else "declare la U de la cubierta (o dibuje la cubierta con capas)")


def _techo(sala, encima, result, cubiertas, datos, descubierta, atravesados=None):
    """[(área, U, motivo)] del techo de la sala, repartido entre las cubiertas que lo
    tapan. Lo que no tapa ninguna toma la U declarada."""
    if descubierta <= 1e-3:
        return []
    libres = [P.ccw(list(p)) for p in sala["room"]["pieces"]]
    for ocupada in [p for s in encima for p in s["room"]["pieces"]] + _huella_solidos(
            result, sala["base"] + sala["altura"] + MARGEN):
        libres = [parte for pieza in libres for parte in P.convex_difference(pieza, P.ccw(list(ocupada)))]
    partes, resto = [], descubierta
    for piezas, u, motivo, nombre in cubiertas:
        area = _area_comun(libres, piezas)
        if area <= 1e-3:
            continue
        if u == HUECO:
            if atravesados is not None:         # sus ventanas y buhardillas se cuentan aparte
                atravesados[nombre["pieza"]["id"]] = nombre
            libres = [parte for libre in libres for parte in P.convex_difference(libre, piezas[0])]
            resto -= area
            continue
        for pieza in piezas:                  # cada metro cuadrado, una sola cubierta
            libres = [parte for libre in libres for parte in P.convex_difference(libre, pieza)]
        partes.append((min(area, resto), *_u_cubierta(u, motivo, nombre, datos)))
        resto -= area
    if resto > 1e-3:
        partes.append((resto, *_u_cubierta(None, "", "", datos)))
    return partes


def _u_techo_en(tramo, cubiertas, datos):
    """(U, motivo) del techo junto a un tramo de fachada."""
    punto = tuple((tramo["a"][i] + tramo["b"][i]) / 2 - tramo["normal"][i] * MARGEN for i in range(2))
    for piezas, u, motivo, nombre in cubiertas:
        if u != HUECO and any(P.point_in_polygon(punto, pieza) for pieza in piezas):
            return _u_cubierta(u, motivo, nombre, datos)
    return _u_cubierta(None, "", "", datos)


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
atravesar_solidos = _atravesar
cortar_tramo = _cortar
punto_en_sala = _dentro
huellas_de_solidos = _huella_solidos
solapamiento_vertical = _solapan
solidos_de_planta = _solidos
tramos_de_envolvente = _tramos
