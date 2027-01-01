# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fuente y solución únicas de cubierta, sus paños, mediciones y superficie inferior.
import hashlib
import itertools
import json
import math
import uuid
from copy import deepcopy
from contextlib import contextmanager
from contextvars import ContextVar

from .geom import dominio_cubierta as D
from .geom import polygon as P
from .geom.indice_cajas import IndiceCajas
from .geom.esqueleto_cubierta import ErrorEsqueleto, esqueleto, panos_de_segmentos
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import primero

ESQUEMA = "arq.cubierta/v1"
ALGORITMO = {"name": "Tejados y tejas / Pesi: frente ponderado adaptado", "version": "1.3+arq.3"}
CAPA = "ARQ-CUBIERTAS"
# El frente busca sus eventos comparando todos los vértices vivos: con 400 lados de contorno
# irregular tarda unos segundos y crece con el cubo de los lados. Más allá se rechaza con aviso.
MAXIMO_LADOS_AUTOMATICO = 500
_MODELO_EN_CONSTRUCCION = ContextVar('arq_cubierta_en_construccion', default=None)


@contextmanager
def _validacion_aplazada(modelo):
    testigo = _MODELO_EN_CONSTRUCCION.set(modelo)
    try:
        yield
    finally:
        _MODELO_EN_CONSTRUCCION.reset(testigo)


def validar_para_lectura(modelo):
    """Los lectores validan; solo resolver aplaza la validación hasta su salida."""
    if _MODELO_EN_CONSTRUCCION.get() is not modelo:
        return validar_solucion(modelo)
    return modelo


def nivel(modelo, catalogo):
    """El nivel del catálogo al que pertenece la cubierta (``level_id``)."""
    encontrado = next((n for n in catalogo["levels"] if n["id"] == modelo["level_id"]), None)
    if encontrado is None:
        raise ValueError("La cubierta referencia un nivel inexistente")
    return encontrado


def huella_entrada(modelo):
    # «solution» es el resultado; «representation» es presentación (curvas,
    # flechas, cotas, nombres, cuadro): ninguno es entrada geométrica, así que
    # no invalidan la solución. Cambiar la representación no re-resuelve.
    # «openings» son las ventanas y buhardillas: perforan los paños ya resueltos.
    ignoradas = {"solution", "representation", "openings", "openings_drawn"}
    entrada = {clave: valor for clave, valor in modelo.items() if clave not in ignoradas}
    texto = json.dumps(
        entrada, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def cota(plano, punto):
    origen = plano["point"]
    return origen[2] + math.fsum(plano["gradient"][i] * (punto[i] - origen[i]) for i in range(2))


def crear_fuente(
    exterior,
    *,
    patios=(),
    nivel_id,
    origen=(0, 0),
    desfase=0,
    pendiente=0.5,
    vuelo=0,
    espesor=0.2,
    criterio="vertical",
    nombre="Cubierta",
    material="Sin definir",
    modo="automatic",
):
    anillos = []
    lados = []
    for puntos in [exterior, *patios]:
        vertices = [{"id": uuid.uuid4().hex, "xy": list(p)} for p in puntos]
        anillo = {"id": uuid.uuid4().hex, "vertices": vertices}
        anillos.append(anillo)
        for inicio, final in D.segmentos(vertices):
            lados.append(
                {
                    "id": uuid.uuid4().hex,
                    "ring_id": anillo["id"],
                    "start_vertex_id": inicio["id"],
                    "end_vertex_id": final["id"],
                    "role": "eave",
                    "slope": pendiente,
                    "start_offset": 0.0,
                    "overhang": vuelo,
                }
            )
    modelo = {
        "schema": ESQUEMA,
        "kind": "roof",
        "ifc_class": "IfcRoof",
        "id": uuid.uuid4().hex,
        "name": nombre,
        "level_id": nivel_id,
        "base_offset": desfase,
        "origin_xy": list(origen),
        "mode": modo,
        "outer": anillos[0],
        "holes": anillos[1:],
        "edges": lados,
        "thickness": {"value": espesor, "direction": criterio},
        "material": material,
        "layers": [],
        "support_slab_id": None,
        "solution": None,
    }
    validar_fuente(modelo)
    return modelo


def contorno_desde_muros(documento, entidades):
    """Contorno exterior (cara exterior) de un conjunto de muros designados,
    para crear una cubierta sin dibujar una polilínea (M5-a). Reutiliza el
    solucionador de encuentros del núcleo (``junctions.solve``) y la unión de
    huellas (``spaces.components``): no duplica geometría de caras. Devuelve el
    anillo exterior como lista de ``(x, y)``; lanza ``ValueError`` si los muros
    no cierran un contorno.
    """
    from .architectural import metadata
    from .exchange import read_model
    from .geom import junctions as J
    from .geom import spaces
    ids = {(metadata(e) or {}).get("id") for e in entidades
           if (metadata(e) or {}).get("kind") == "wall"}
    ids.discard(None)
    if not ids:
        raise ValueError("Designe muros con identidad BIM para construir el contorno.")
    registros, _columnas, _huecos, _incid = read_model(documento.doc, strict=False)
    elegidos = [(i, m) for i, m in registros if i in ids]
    if len(elegidos) < 3:
        raise ValueError("Designe al menos tres muros exteriores que cierren un contorno.")
    resultado = J.solve(J.walls_from_records(elegidos))
    componentes = spaces.components(resultado)
    if not componentes:
        raise ValueError("Los muros designados no cierran un contorno exterior.")
    exterior, _islas = max(componentes, key=lambda c: abs(D.area(c[0])))
    if len(exterior) < 3 or abs(D.area(exterior)) < 1e-9:
        raise ValueError("Los muros designados no cierran un contorno exterior.")
    return [(float(p[0]), float(p[1])) for p in exterior]


def _numero(valor, nombre, positivo=False):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        # La API de validación presenta errores del usuario como ValueError.
        raise ValueError(nombre + ": se requiere un número")  # noqa: TRY004
    if not math.isfinite(valor) or (positivo and valor <= 0):
        raise ValueError(nombre + ": medida no finita o no positiva")


def lados_ordenados(modelo, anillo):
    resultado = []
    for inicio, final in D.segmentos(anillo["vertices"]):
        encontrados = [
            lado
            for lado in modelo["edges"]
            if lado["ring_id"] == anillo["id"]
            and lado["start_vertex_id"] == inicio["id"]
            and lado["end_vertex_id"] == final["id"]
        ]
        if len(encontrados) != 1:
            raise ValueError("Cada tramo requiere exactamente un lado identificado")
        resultado.append(encontrados[0])
    return resultado


#: Peto (v1.49.51; con vuelo, en inclinadas y por lados desde la 1.49.52):
#: ``parapet`` = {"height": m, "thickness": m, "edges": [id de lado]}; sin ``edges``, en
#: todo el contorno. Va por el borde de la cubierta, con su vuelo, apoyado en la cara
#: superior de cada faldón; su coronación es horizontal, a ``height`` sobre el punto más
#: alto de la cubierta bajo él.
PETO_ESPESOR = 0.15
#: En una cubierta inclinada el peto es raro: en Portugal se usa en ciertos lados como
#: límite, de 25 cm como mucho. Más alto, o delante de un alero, se avisa.
PETO_INCLINADA = 0.25


def validar_peto(modelo):
    """Peto perimetral: altura y espesor positivos y razonables."""
    peto = modelo["parapet"]
    for clave, nombre in (("height", "Altura del peto"), ("thickness", "Espesor del peto")):
        _numero(peto[clave], nombre, positivo=True)
    if peto["height"] > 3.0 or peto["thickness"] > 1.0:
        raise ValueError("Peto de más de 3 m de alto o 1 m de espesor; revise el dato")
    if "edges" in peto:
        ids = {lado["id"] for lado in modelo["edges"] if lado["ring_id"] == modelo["outer"]["id"]}
        if not peto["edges"] or not set(peto["edges"]) <= ids:
            raise ValueError("El peto debe ir en algún lado del contorno exterior")


def lados_con_peto(modelo):
    """[bool] por lado del contorno exterior, en su orden."""
    peto = modelo.get("parapet") or {}
    lados = lados_ordenados(modelo, modelo["outer"])
    return [("edges" not in peto) or lado["id"] in peto["edges"] for lado in lados]


def avisos_peto(modelo):
    """Lo que conviene revisar de un peto: en inclinada, la altura y los aleros que vierten
    contra él (canalón oculto tras el peto)."""
    peto = modelo.get("parapet")
    if not peto or modelo["mode"] == "flat":
        return []
    avisos = []
    if peto["height"] > PETO_INCLINADA + TOLERANCIA:
        avisos.append(f"peto de {peto['height']:.2f} m en cubierta inclinada: lo habitual es no ponerlo, "
                      f"o de {PETO_INCLINADA:.2f} m como mucho en ciertos lados".replace(".", ","))
    contra = [i for i, (lado, con) in enumerate(zip(lados_ordenados(modelo, modelo["outer"]),
                                                     lados_con_peto(modelo)), 1)
              if con and lado["role"] == "eave"]
    if contra:
        lados = (f"del lado {contra[0]}" if len(contra) == 1
                 else "de los lados " + ", ".join(map(str, contra[:-1])) + f" y {contra[-1]}")
        avisos.append(f"el agua {lados} vierte contra el peto: "
                      "necesita un canalón oculto tras él, punto conflictivo; revise su evacuación y su "
                      "impermeabilización")
    return avisos


def franja_peto(modelo):
    """(piezas de la franja del peto, líneas de su cara interior y de sus testeros), en local.

    Cada lado con peto es un cuadrilátero entre el borde (con su vuelo) y su paralela a
    ``thickness`` hacia dentro. Donde el lado vecino también lleva peto se encuentran en
    inglete; donde no, el peto termina en un testero perpendicular."""
    puntos = _desplazar([v["xy"] for v in modelo["outer"]["vertices"]], lados_ordenados(modelo, modelo["outer"]))
    signo = 1.0 if D.area(puntos) > 0 else -1.0            # hacia dentro: la izquierda si es antihorario
    con = lados_con_peto(modelo)
    t = modelo["parapet"]["thickness"]
    n = len(puntos)
    rectas = []
    for i in range(n):
        a, b = puntos[i], puntos[(i + 1) % n]
        nx, ny = _normal(a, b)
        rectas.append(((a[0] + signo * nx * t, a[1] + signo * ny * t), (b[0] - a[0], b[1] - a[1]),
                       (signo * nx, signo * ny)))

    def inglete(i, j):
        (p, u, _n), (q, v, _m) = rectas[i], rectas[j]
        det = u[0] * v[1] - u[1] * v[0]
        if abs(det) <= 1e-12:
            return q
        k = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / det
        return (p[0] + u[0] * k, p[1] + u[1] * k)

    piezas, lineas = [], []
    for i in range(n):
        if not con[i]:
            continue
        a, b = puntos[i], puntos[(i + 1) % n]
        _p, _u, (nx, ny) = rectas[i]
        anterior, siguiente = (i - 1) % n, (i + 1) % n
        a_in = inglete(anterior, i) if con[anterior] else (a[0] + nx * t, a[1] + ny * t)
        b_in = inglete(i, siguiente) if con[siguiente] else (b[0] + nx * t, b[1] + ny * t)
        cuadro = [a, b, b_in, a_in]
        if D.area(cuadro) < 0:
            cuadro = cuadro[::-1]
        piezas += D.celdas(cuadro)
        lineas.append((a_in, b_in))
        if not con[anterior]:
            lineas.append((a, a_in))
        if not con[siguiente]:
            lineas.append((b, b_in))
    return piezas, lineas


def celdas_peto(modelo, elevacion=0.0):
    """(celdas afines, contorno exterior, contorno interior, cota de coronación) del peto.

    Cada celda es la parte de la franja del peto sobre un trozo de faldón: su suelo es
    la cara superior del faldón y su techo, horizontal. Así el peto se apoya en una
    cubierta inclinada sin hueco ni solape."""
    from .geom.solido_afin import altura, horizontal

    validar_para_lectura(modelo)
    origen = modelo["origin_xy"]
    piezas, _lineas = franja_peto(modelo)
    franja = [[(p[0] + origen[0], p[1] + origen[1]) for p in pieza] for pieza in piezas]
    exterior = [(p[0] + origen[0], p[1] + origen[1]) for p in modelo["solution"]["outer"]]
    interior = anillo_interior(exterior, modelo["parapet"]["thickness"])
    if D.area(interior) <= TOLERANCIA or any(D.se_cruzan(a, b, c, d)
                                             for a, b in D.segmentos(interior)
                                             for c, d in D.segmentos(exterior)):
        raise ValueError("El peto es más grueso que lo que permite el contorno de la cubierta")
    cubierta = celdas_cubierta(modelo, elevacion)
    comunes = []
    for poligono, _inferior, superior in cubierta:
        for trozo in franja:
            comun = D.interseccion(poligono, trozo)
            if comun and D.area(comun) > TOLERANCIA ** 2:
                comunes.append((comun, superior))
    if not comunes:
        raise ValueError("El peto no encuentra la cubierta bajo él")
    cima = max(altura(superior, p) for comun, superior in comunes for p in comun)
    techo = horizontal(cima + modelo["parapet"]["height"])
    return ([(comun, superior, techo) for comun, superior in comunes], exterior, interior,
            cima + modelo["parapet"]["height"], franja)


def anillo_interior(anillo, espesor):
    """El contorno a ``espesor`` hacia dentro, con las esquinas en inglete (antihorario)."""
    anillo = [tuple(p[:2]) for p in anillo]
    if D.area(anillo) < 0:
        anillo = anillo[::-1]
    n = len(anillo)
    lineas = []
    for i in range(n):
        a, b = anillo[i], anillo[(i + 1) % n]
        largo = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / largo, (b[0] - a[0]) / largo          # izquierda: dentro
        lineas.append(((a[0] + nx * espesor, a[1] + ny * espesor), (b[0] - a[0], b[1] - a[1])))
    salida = []
    for i in range(n):
        (p, u), (q, v) = lineas[i - 1], lineas[i]
        det = u[0] * v[1] - u[1] * v[0]
        if abs(det) <= 1e-12:
            salida.append(q)
            continue
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / det
        salida.append((p[0] + u[0] * t, p[1] + u[1] * t))
    return salida


def validar_fuente(modelo):
    try:
        huella_entrada(modelo)
        if modelo["schema"] != ESQUEMA or modelo["kind"] != "roof":
            raise ValueError("Esquema de cubierta desconocido")
        if modelo.get("ifc_class", "IfcRoof") != "IfcRoof":
            raise ValueError("La clase de una cubierta es IfcRoof")
        if modelo["mode"] not in ("manual", "automatic", "flat"):
            raise ValueError("Modo de cubierta desconocido")
        if not all(
            isinstance(modelo[k], str) and modelo[k].strip()
            for k in ("id", "name", "level_id", "material")
        ):
            raise ValueError("La cubierta requiere identidad, nombre, nivel y material")
        _numero(modelo["base_offset"], "Desfase")
        if len(modelo["origin_xy"]) != 2:
            raise ValueError("Origen XY no válido")
        for valor in modelo["origin_xy"]:
            _numero(valor, "Origen")
        if "structure" in modelo:
            from .cubiertas_estructura import validar as validar_estructura

            validar_estructura(modelo["structure"])
        if "drainage" in modelo:
            from .cubiertas_pluviales import validar as validar_pluviales

            validar_pluviales(modelo["drainage"])
        if "parapet" in modelo:
            validar_peto(modelo)
        if "formation" in modelo:
            from .cubiertas_formacion import validar as validar_formacion

            validar_formacion(modelo)
        if "raised_finish" in modelo:
            from .cubiertas_acabado import validar as validar_acabado

            validar_acabado(modelo)
        if "openings" in modelo:
            from .cubiertas_huecos import validar as validar_piezas

            validar_piezas(modelo["openings"])
        _numero(modelo["thickness"]["value"], "Espesor", positivo=True)
        if modelo["thickness"]["direction"] not in ("vertical", "normal"):
            raise ValueError("Criterio de espesor desconocido")
        identificadores = {modelo["id"]}
        anillos = [modelo["outer"], *modelo["holes"]]
        registros = [*anillos, *modelo["edges"], *modelo["layers"], *modelo.get("openings", [])]
        registros += [vertice for anillo in anillos for vertice in anillo["vertices"]]
        for registro in registros:
            identificador = registro["id"]
            if (
                not isinstance(identificador, str)
                or not identificador
                or identificador in identificadores
            ):
                raise ValueError("Identificador de cubierta vacío o repetido")
            identificadores.add(identificador)
        puntos = [[vertice["xy"] for vertice in anillo["vertices"]] for anillo in anillos]
        D.dominio(puntos[0], puntos[1:])
        asignados = []
        for anillo in anillos:
            asignados.extend(lados_ordenados(modelo, anillo))
        if len(asignados) != len(modelo["edges"]):
            raise ValueError("Hay lados ajenos a los anillos")
        for lado in modelo["edges"]:
            if lado["role"] not in ("eave", "gable", "manual"):
                raise ValueError("Papel de lado desconocido")
            _numero(lado["start_offset"], "Arranque")
            _numero(lado["overhang"], "Vuelo")
            if lado["overhang"] < 0:
                raise ValueError("El vuelo no puede ser negativo")
            if lado["role"] == "eave":
                _numero(lado["slope"], "Pendiente")
                if lado["slope"] < 0 or (modelo["mode"] != "flat" and lado["slope"] == 0):
                    raise ValueError("El alero inclinado requiere pendiente positiva")
                if modelo["mode"] == "flat" and lado["slope"] != 0:
                    raise ValueError("La cubierta plana requiere pendiente cero")
            elif lado["slope"] is not None:
                raise ValueError("Un piñón o borde manual debe tener slope=null")
        if modelo["layers"]:
            for capa in modelo["layers"]:
                _numero(capa["thickness"], "Espesor de estrato", positivo=True)
                if not isinstance(capa["material"], str) or not capa["material"].strip():
                    raise ValueError("Estrato sin material")
            if (
                abs(
                    math.fsum(c["thickness"] for c in modelo["layers"])
                    - modelo["thickness"]["value"]
                )
                > TOLERANCIA
            ):
                raise ValueError("Los estratos no suman el espesor de cubierta")
        dominio_resuelto(modelo)
    except (KeyError, TypeError, IndexError, OverflowError) as error:
        raise ValueError("Fuente de cubierta incompleta o mal formada") from error
    return modelo


def _normal(inicio, final):
    largo = math.dist(inicio, final)
    return (-(final[1] - inicio[1]) / largo, (final[0] - inicio[0]) / largo)


def _desplazar(puntos, lados):
    rectas = []
    for (inicio, final), lado in zip(D.segmentos(puntos), lados):
        normal = _normal(inicio, final)
        apoyo = tuple(inicio[i] - normal[i] * lado["overhang"] for i in range(2))
        direccion = tuple((final[i] - inicio[i]) / math.dist(inicio, final) for i in range(2))
        rectas.append((apoyo, direccion, normal))
    resultado = []
    for indice, (actual, direccion, normal) in enumerate(rectas):
        anterior, rumbo, normal_anterior = rectas[indice - 1]
        diferencia = tuple(actual[i] - anterior[i] for i in range(2))
        determinante = rumbo[0] * direccion[1] - rumbo[1] * direccion[0]
        if abs(determinante) <= 1e-14:
            if (
                math.fsum(normal[i] * normal_anterior[i] for i in range(2)) < 0
                or abs(math.fsum(diferencia[i] * normal[i] for i in range(2))) > TOLERANCIA
            ):
                raise ValueError("Lados paralelos con vuelos incompatibles")
            resultado.append(actual)
        else:
            parametro = (diferencia[0] * direccion[1] - diferencia[1] * direccion[0]) / determinante
            resultado.append(tuple(anterior[i] + parametro * rumbo[i] for i in range(2)))
    for indice, (inicio, final) in enumerate(D.segmentos(resultado)):
        if math.fsum((final[i] - inicio[i]) * rectas[indice][1][i] for i in range(2)) <= TOLERANCIA:
            raise ValueError("El vuelo colapsa o invierte un lado del contorno")
    return resultado


def dominio_resuelto(modelo):
    anillos = [modelo["outer"], *modelo["holes"]]
    desplazados = [
        _desplazar([v["xy"] for v in a["vertices"]], lados_ordenados(modelo, a)) for a in anillos
    ]
    return D.dominio(desplazados[0], desplazados[1:])


def plano_lado(modelo, anillo, indice):
    vertices = anillo["vertices"]
    lado = lados_ordenados(modelo, anillo)[indice]
    inicio = vertices[indice]["xy"]
    final = vertices[(indice + 1) % len(vertices)]["xy"]
    normal = _normal(inicio, final)
    return {
        "point": [inicio[i] - normal[i] * lado["overhang"] for i in range(2)]
        + [lado["start_offset"]],
        "gradient": [normal[i] * lado["slope"] for i in range(2)],
    }


def _frente(modelo, exterior, anillo=None):
    lados = lados_ordenados(modelo, anillo or modelo["outer"])
    grupos = [
        {"punto": punto, "ids": [lado["id"]], "lado": lado} for punto, lado in zip(exterior, lados)
    ]
    cambio = True
    while cambio and len(grupos) > 3:
        cambio = False
        for indice, actual in enumerate(grupos):
            previo = grupos[indice - 1]
            siguiente = grupos[(indice + 1) % len(grupos)]
            a, b, c = previo["punto"], actual["punto"], siguiente["punto"]
            compatibles = all(
                previo["lado"][k] == actual["lado"][k]
                for k in ("role", "slope", "start_offset", "overhang")
            )
            if compatibles and D.en_tramo(b, a, c):
                previo["ids"].extend(actual["ids"])
                grupos.pop(indice)
                cambio = True
                break
    return grupos


def _identidad_pano(referencias, anteriores, usados):
    candidatos = [
        f["id"]
        for f in anteriores
        if set(f["source_edge_ids"]) & set(referencias) and f["id"] not in usados
    ]
    identificador = candidatos[0] if len(candidatos) == 1 else uuid.uuid4().hex
    usados.add(identificador)
    return identificador


def resolver(modelo, *, panos_manuales=None):
    modelo = deepcopy(modelo)
    if panos_manuales is not None:
        modelo["manual_facets"] = deepcopy(panos_manuales)
    validar_fuente(modelo)
    exterior, patios = dominio_resuelto(modelo)
    anteriores = (modelo.get("solution") or {}).get("facets", [])
    if modelo["mode"] == "manual":
        if not modelo.get("manual_facets"):
            raise ValueError("El modo manual requiere sus paños fuente y planos afines")
        facetas = deepcopy(modelo["manual_facets"])
        algoritmo = {"name": "Paños manuales validados", "version": "arq.1"}
    elif modelo["mode"] == "flat":
        niveles = {lado["start_offset"] for lado in modelo["edges"]}
        if len(niveles) != 1:
            raise ValueError("La cubierta plana requiere una única cota de arranque")
        referencias = [lado["id"] for lado in modelo["edges"] if lado["role"] == "eave"]
        if modelo.get("formation"):
            from .cubiertas_formacion import facetas as facetas_formacion

            facetas = facetas_formacion(modelo, exterior, primero((iter(niveles)), "el nivel no figura en el catálogo de niveles"))
            algoritmo = {"name": "Formación de pendientes hacia cazoletas", "version": "arq.1"}
        else:
            facetas = [
                {
                    "id": _identidad_pano(referencias, anteriores, set()),
                    "source_edge_ids": referencias,
                    "outer": exterior,
                    "holes": patios,
                    "plane": {"point": [*exterior[0], primero((iter(niveles)), "el nivel no figura en el catálogo de niveles")], "gradient": [0.0, 0.0]},
                }
            ]
            algoritmo = {"name": "Plano horizontal validado", "version": "arq.1"}
    else:
        aleros = [lado for lado in modelo["edges"] if lado["role"] == "eave"]
        if not aleros or any(lado["role"] == "manual" for lado in modelo["edges"]):
            raise ValueError("El automático requiere aleros y, opcionalmente, piñones")
        arranque = aleros[0]["start_offset"]
        desniveles = any(abs(lado["start_offset"] - arranque) > TOLERANCIA for lado in aleros)
        if desniveles:
            if patios or any(D.cruz(a, b, exterior[(i + 2) % len(exterior)]) < -TOLERANCIA**2
                             for i, (a, b) in enumerate(D.segmentos(exterior))):
                raise ValueError('Arranques distintos: se requiere contorno convexo sin patios')
        grupos = []
        poligonos = []
        for anillo, puntos in zip([modelo["outer"], *modelo["holes"]], [exterior, *patios]):
            locales = _frente(modelo, puntos, anillo)
            for grupo in locales:
                grupo["anillo"] = anillo
            grupos.extend(locales)
            poligonos.append(([g["punto"] for g in locales], [g["ids"][0] for g in locales]))
        lados = sum(len(puntos) for puntos, _etiquetas in poligonos)
        if lados > MAXIMO_LADOS_AUTOMATICO:
            raise ValueError(
                f"La cubierta automática admite hasta {MAXIMO_LADOS_AUTOMATICO} lados y este contorno tiene "
                f"{lados}: simplifique el contorno o divida la cubierta en varias")
        etiquetas = [g["ids"][0] for g in grupos]
        velocidades = {
            g["ids"][0]: 1 / g["lado"]["slope"] if g["lado"]["role"] == "eave" else 0.0
            for g in grupos
        }
        try:
            if desniveles:
                inicio = min(lado['start_offset'] for lado in aleros)
                arranques = {g['ids'][0]: g['lado']['start_offset'] for g in grupos}
                trazas, _frentes = esqueleto(poligonos, velocidades, tiempo_inicial=inicio,
                                             arranques=arranques)
            else:
                trazas, _frentes = esqueleto(poligonos, velocidades)
            encontrados = panos_de_segmentos(trazas, etiquetas, tol=TOLERANCIA)
        except ErrorEsqueleto as error:
            raise ValueError("Cubierta automática no resuelta: " + str(error)) from error
        facetas = []
        usados = set()
        for grupo in grupos:
            if grupo["lado"]["role"] == "gable":
                continue
            anillos = encontrados.get(grupo["ids"][0], [])
            if len(anillos) != 1:
                raise ValueError("El frente no entrega un paño único cerrado para cada alero")
            contorno = D.limpiar([p[:2] for p in anillos[0]])
            if D.area(contorno) < 0:
                contorno.reverse()
            if desniveles:
                # El frente inicial puede prolongar las rectas de un alero alto.
                # Se recorta el paño al dominio real, sin ampliar la cubierta.
                contorno = D.interseccion(contorno, exterior)
                if len(contorno) < 3:
                    raise ValueError('El arranque deja un alero sin superficie dentro del dominio')
            indice = primero((
                i
                for i, l in enumerate(lados_ordenados(modelo, grupo["anillo"]))
                if l["id"] == grupo["ids"][0]
            ), "no se encuentra el dato buscado")
            facetas.append(
                {
                    "id": _identidad_pano(grupo["ids"], anteriores, usados),
                    "source_edge_ids": grupo["ids"],
                    "outer": contorno,
                    "holes": [],
                    "plane": plano_lado(modelo, grupo["anillo"], indice),
                }
            )
        if desniveles:
            for i, grupo in enumerate(grupos):
                if grupo['lado']['role'] != 'eave':
                    continue
                puntos = [grupo['punto'], grupos[(i + 1) % len(grupos)]['punto']]
                for punto in puntos:
                    visibles = [f for f in facetas if D.contiene(punto, f['outer'])]
                    if not visibles or any(abs(cota(f['plane'], punto)
                                               - grupo['lado']['start_offset']) > TOLERANCIA
                                           for f in visibles):
                        raise ValueError('Arranques incompatibles en un vértice entre aleros')
        algoritmo = dict(ALGORITMO)
    modelo["solution"] = {
        "algorithm": algoritmo,
        "input_fingerprint": huella_entrada(modelo),
        "outer": exterior,
        "holes": patios,
        "facets": facetas,
    }
    with _validacion_aplazada(modelo):
        if "structure" in modelo:
            from .cubiertas_estructura import preparar_marcos

            preparar_marcos(modelo)
            modelo["solution"]["input_fingerprint"] = huella_entrada(modelo)
        if "drainage" in modelo:
            from .cubiertas_pluviales import preparar_orientaciones

            preparar_orientaciones(modelo)
            modelo["solution"]["input_fingerprint"] = huella_entrada(modelo)
    # La solución es JSON desde su salida, también antes de guardarla en XDATA.
    modelo = json.loads(json.dumps(modelo, ensure_ascii=False, allow_nan=False))
    with _validacion_aplazada(modelo):
        if "structure" in modelo:
            from .cubiertas_estructura import sincronizar_identidades

            # La solución queda completa antes de validarla: las identidades
            # no cambian los paños ni justifican repetir el contraste geométrico.
            sincronizar_identidades(modelo)
            modelo["solution"]["input_fingerprint"] = huella_entrada(modelo)
        if "drainage" in modelo:
            from .cubiertas_pluviales import sincronizar_identidades as sincronizar_pluviales

            sincronizar_pluviales(modelo)
            modelo["solution"]["input_fingerprint"] = huella_entrada(modelo)
    validar_solucion(modelo)
    return modelo


def validar_solucion(modelo):
    validar_fuente(modelo)
    solucion = modelo.get("solution")
    if not solucion or solucion["input_fingerprint"] != huella_entrada(modelo):
        raise ValueError("La solución de cubierta falta o está desactualizada")
    exterior, patios = dominio_resuelto(modelo)
    dominio = D.celdas(exterior, patios)
    indice_dominio = IndiceCajas([P.bbox([celda]) for celda in dominio])
    perimetro = math.fsum(
        math.dist(a, b) for anillo in [exterior, *patios] for a, b in D.segmentos(anillo)
    )
    error_area = TOLERANCIA * max(perimetro, 1.0)
    esperado = math.fsum(D.area(p) for p in dominio)
    dibujado = D.celdas(*D.dominio(solucion["outer"], solucion["holes"]))
    if abs(math.fsum(D.area(p) for p in dibujado) - esperado) > error_area:
        raise ValueError("El contorno resuelto no coincide con el vuelo")
    dentro = math.fsum(
        abs(D.area(i)) for a in dibujado
        for k in indice_dominio.candidatos(P.bbox([a]), margen=TOLERANCIA)
        if (i := D.interseccion(a, dominio[k]))
    )
    if abs(dentro - esperado) > error_area:
        raise ValueError("La solución dibujada sale del dominio")
    facetas = solucion["facets"]
    if not facetas or len({p["id"] for p in facetas}) != len(facetas):
        raise ValueError("Paños sin identidad única")
    piezas = []
    indices_piezas = []
    cajas_facetas = [P.bbox([faceta.get('outer') or []]) for faceta in facetas]
    indice_facetas = IndiceCajas(cajas_facetas)
    referencias = set()
    lados = {lado["id"]: lado for lado in modelo["edges"]}
    for numero_faceta, faceta in enumerate(facetas):
        plano = faceta["plane"]
        if len(plano["point"]) != 3 or len(plano["gradient"]) != 2:
            raise ValueError("Plano afín de cubierta mal formado")
        for valor in [*plano["point"], *plano["gradient"]]:
            _numero(valor, "Plano afín")
        for identificador in faceta["source_edge_ids"]:
            if identificador not in lados or lados[identificador]["role"] == "gable":
                raise ValueError("Paño asociado a un lado ausente o a un piñón")
            referencias.add(identificador)
            if lados[identificador]["role"] == "eave":
                anillo = primero((
                    a
                    for a in [modelo["outer"], *modelo["holes"]]
                    if a["id"] == lados[identificador]["ring_id"]
                ), "no se encuentra el dato buscado")
                indice = primero((
                    i
                    for i, l in enumerate(lados_ordenados(modelo, anillo))
                    if l["id"] == identificador
                ), "no se encuentra el dato buscado")
                previsto = plano_lado(modelo, anillo, indice)
                if any(
                    abs(cota(plano, p) - cota(previsto, p)) > TOLERANCIA
                    for p in [previsto["point"][:2], *[v["xy"] for v in anillo["vertices"]]]
                ):
                    raise ValueError("Plano del paño incompatible con su alero")
        exterior_pano, patios_pano = D.dominio(faceta["outer"], faceta["holes"])
        celdas = D.celdas(exterior_pano, patios_pano)
        superficie = math.fsum(D.area(p) for p in celdas)
        dentro = math.fsum(
            abs(D.area(i)) for a in celdas
            for k in indice_dominio.candidatos(P.bbox([a]), margen=TOLERANCIA)
            if (i := D.interseccion(a, dominio[k]))
        )
        if abs(superficie - dentro) > error_area:
            raise ValueError("Un paño sale del dominio de cubierta")
        for numero_otra in indice_facetas.candidatos(cajas_facetas[numero_faceta], margen=TOLERANCIA):
            if numero_otra >= numero_faceta:
                continue
            otras = piezas[numero_otra]
            solape = math.fsum(
                abs(D.area(i)) for a in celdas
                for k in indices_piezas[numero_otra].candidatos(P.bbox([a]), margen=TOLERANCIA)
                if (i := D.interseccion(a, otras[k]))
            )
            if solape > error_area:
                raise ValueError("Los paños de cubierta se solapan")
        piezas.append(celdas)
        indices_piezas.append(IndiceCajas([P.bbox([celda]) for celda in celdas]))
    if abs(math.fsum(D.area(p) for grupo in piezas for p in grupo) - esperado) > error_area:
        raise ValueError("Los paños no cubren exactamente el dominio")
    if not modelo.get("formation") and any(
        l["id"] not in referencias for l in modelo["edges"] if l["role"] == "eave"
    ):
        raise ValueError("Alero sin paño asociado")
    bordes = []
    for faceta in facetas:
        anillos = []
        for anillo in [faceta['outer'], *faceta['holes']]:
            segmentos = tuple(D.segmentos(anillo))
            anillos.append((anillo, segmentos, IndiceCajas([P.bbox([s]) for s in segmentos])))
        bordes.append(anillos)
    for indice, faceta in enumerate(facetas):
        for numero_anterior in indice_facetas.candidatos(cajas_facetas[indice], margen=TOLERANCIA):
            if numero_anterior >= indice:
                continue
            anterior = facetas[numero_anterior]
            for anillo, segmentos, indice_borde in bordes[indice]:
                for otro, segmentos_otros, indice_otro in bordes[numero_anterior]:
                    for punto in [*anillo, *otro]:
                        caja_punto = (*punto, *punto)
                        compartido = any(D.en_tramo(punto, *segmentos[k]) for k in
                                         indice_borde.candidatos(caja_punto, margen=TOLERANCIA))
                        compartido = compartido and any(
                            D.en_tramo(punto, *segmentos_otros[k]) for k in
                            indice_otro.candidatos(caja_punto, margen=TOLERANCIA)
                        )
                        if (
                            compartido
                            and abs(cota(faceta["plane"], punto) - cota(anterior["plane"], punto))
                            > TOLERANCIA
                        ):
                            raise ValueError("Paños contiguos que no coinciden en cota")
    return modelo


def medir(modelo):
    validar_para_lectura(modelo)
    area_real = []
    integral = []
    material = []
    for faceta in modelo["solution"]["facets"]:
        plano = faceta["plane"]
        factor = math.sqrt(1 + math.fsum(v * v for v in plano["gradient"]))
        for pieza in D.celdas(faceta["outer"], faceta["holes"]):
            superficie = D.area(pieza)
            area_real.append(superficie * factor)
            integral.append(superficie * cota(plano, D.centroide(pieza)))
            espesor_vertical = modelo["thickness"]["value"]
            if modelo.get("formation"):
                from .cubiertas_formacion import cota_cazoletas

                espesor_vertical += cota(plano, D.centroide(pieza)) - cota_cazoletas(modelo)
            elif modelo["thickness"]["direction"] == "normal":
                espesor_vertical *= factor
            material.append(superficie * espesor_vertical)
    exterior = [v["xy"] for v in modelo["outer"]["vertices"]]
    patios = [[v["xy"] for v in a["vertices"]] for a in modelo["holes"]]
    longitudes = {}
    for arista in clasificar_aristas(modelo):
        longitudes[arista["rol"]] = longitudes.get(arista["rol"], 0.0) + arista["longitud"]
    medicion = {
        "area_soporte": D.area(exterior) + math.fsum(D.area(p) for p in patios),
        "area_planta": D.area(modelo["solution"]["outer"])
        + math.fsum(D.area(p) for p in modelo["solution"]["holes"]),
        "area_faldones": math.fsum(area_real),
        "volumen_bajo_cota_cero_local": math.fsum(integral),
        "volumen_material": math.fsum(material),
        "longitudes": longitudes,
    }
    if "structure" in modelo:
        from .cubiertas_estructura import medir as medir_estructura

        medicion["estructura"] = medir_estructura(modelo)
    if "drainage" in modelo:
        from .cubiertas_pluviales import medir as medir_pluviales

        medicion["pluviales"] = medir_pluviales(modelo)
    return medicion


def plano_inferior(modelo, faceta):
    if modelo.get("formation"):
        # La formación de pendientes va sobre la cara superior horizontal del soporte: la
        # cara inferior de la cubierta queda a su espesor bajo las cazoletas.
        from .cubiertas_formacion import cota_cazoletas

        return {"point": [*faceta["plane"]["point"][:2], cota_cazoletas(modelo) - modelo["thickness"]["value"]],
                "gradient": [0.0, 0.0]}
    plano = deepcopy(faceta["plane"])
    descenso = modelo["thickness"]["value"]
    if modelo["thickness"]["direction"] == "normal":
        descenso *= math.sqrt(1 + math.fsum(v * v for v in plano["gradient"]))
    plano["point"][2] -= descenso
    return plano


def celdas_cubierta(modelo, elevacion=0.0, *, perforada=False):
    """Celdas (polígono, plano inferior, plano superior) de la cubierta, en el dibujo.

    Sin ``perforada`` es la cubierta entera: la que limita los muros. Con ella faltan
    los huecos de las ventanas y las buhardillas, como en el sólido que se exporta."""
    validar_para_lectura(modelo)
    resultado = []
    huecos = []
    if perforada and modelo.get("openings"):
        from .cubiertas_huecos import abiertos

        huecos = abiertos(modelo)
    origen = modelo["origin_xy"]
    base = elevacion + modelo["base_offset"]
    for faceta in modelo["solution"]["facets"]:
        superior = deepcopy(faceta["plane"])
        inferior = plano_inferior(modelo, faceta)
        for plano in (superior, inferior):
            plano["point"] = [
                plano["point"][0] + origen[0],
                plano["point"][1] + origen[1],
                plano["point"][2] + base,
            ]
        piezas = D.celdas(faceta["outer"], faceta["holes"])
        for anillo, identificador in huecos:
            if identificador == faceta["id"]:
                piezas = [p for p in map(D.limpiar, D.restar(piezas, anillo))
                          if len(p) >= 3 and D.area(p) > TOLERANCIA**2]
        for pieza in piezas:
            poligono = [(p[0] + origen[0], p[1] + origen[1]) for p in pieza]
            resultado.append((poligono, inferior, superior))
    return resultado


def solido(modelo, elevacion=0.0):
    from .geom.solido_afin import frontera

    return frontera(celdas_cubierta(modelo, elevacion, perforada=True))


def aristas(modelo):
    from .geom.soldadura import Soldador

    validar_para_lectura(modelo)
    soldador = Soldador()
    facetas = modelo["solution"]["facets"]
    puntos = [
        p for faceta in facetas for anillo in [faceta["outer"], *faceta["holes"]] for p in anillo
    ]
    puntos += [
        p for anillo in [modelo["solution"]["outer"], *modelo["solution"]["holes"]] for p in anillo
    ]
    tramos = {}
    for faceta in facetas:
        for anillo in [faceta["outer"], *faceta["holes"]]:
            for inicio, final in D.segmentos(anillo):
                rumbo = [final[i] - inicio[i] for i in range(2)]
                nodos = [p for p in puntos if D.en_tramo(p, inicio, final)]
                nodos.sort(key=lambda p: math.fsum((p[i] - inicio[i]) * rumbo[i] for i in range(2)))
                indices = []
                for punto in nodos:
                    indice = soldador.indice((*punto, 0.0))
                    if not indices or indice != indices[-1]:
                        indices.append(indice)
                for a, b in itertools.pairwise(indices):
                    tramos.setdefault(tuple(sorted((a, b))), set()).add(faceta["id"])
    anillos = [modelo["outer"], *modelo["holes"]]
    frontera = []
    for anillo in anillos:
        puntos_anillo = _desplazar(
            [v["xy"] for v in anillo["vertices"]], lados_ordenados(modelo, anillo)
        )
        frontera.extend(
            (a, b, lado["id"])
            for (a, b), lado in zip(D.segmentos(puntos_anillo), lados_ordenados(modelo, anillo))
        )
    resultado = []
    for (a, b), incidentes in tramos.items():
        inicio = soldador.representantes[a][:2]
        final = soldador.representantes[b][:2]
        medio = [(inicio[i] + final[i]) / 2 for i in range(2)]
        lados = [identificador for p, q, identificador in frontera if D.en_tramo(medio, p, q)]
        resultado.append(
            {"a": inicio, "b": final, "facet_ids": sorted(incidentes), "source_edge_ids": lados}
        )
    return resultado


def base_local(faceta):
    """Base local del faldón para situar elementos derivados (vigas, canalones, remates).

    Devuelve el origen 3D (centroide del paño sobre su plano) y dos ejes unitarios
    horizontales: ``eje_d`` en la dirección de máxima pendiente (de la gradiente, hacia
    arriba) y ``eje_s`` paralelo al alero (perpendicular a ``eje_d``). Un paño horizontal
    no tiene pendiente: sus ejes salen nulos y quien lo use decide la referencia.
    """
    plano = faceta["plane"]
    centro = D.centroide(faceta["outer"])
    gx, gy = plano["gradient"]
    modulo = math.hypot(gx, gy)
    if modulo <= TOLERANCIA:
        eje_d = [0.0, 0.0]
        eje_s = [0.0, 0.0]
    else:
        eje_d = [gx / modulo, gy / modulo]
        eje_s = [-eje_d[1], eje_d[0]]
    return {
        "origen": [centro[0], centro[1], cota(plano, centro)],
        "eje_s": eje_s,
        "eje_d": eje_d,
    }


def _desciende_hacia_interior(faceta, medio):
    """¿El paño baja al alejarse de la arista hacia su interior?

    El interior de un anillo queda a la izquierda de cada tramo recorrido en sentido
    antihorario. Con la normal interior exacta (no el centroide, que engaña en faldones
    no convexos) se decide si la cota decrece hacia dentro. Devuelve ``None`` si el tramo
    es horizontal en esa dirección (no decide cima ni valle).
    """
    anillo = faceta["outer"]
    orientacion = 1.0 if D.area(anillo) >= 0 else -1.0
    gx, gy = faceta["plane"]["gradient"]
    for p, q in D.segmentos(anillo):
        if D.en_tramo(medio, p, q):
            interior = (-(q[1] - p[1]) * orientacion, (q[0] - p[0]) * orientacion)
            pendiente = gx * interior[0] + gy * interior[1]
            if abs(pendiente) <= TOLERANCIA:
                return None
            return pendiente < 0
    return None


def _rol_borde(modelo, source_edge_ids):
    por_id = {lado["id"]: lado for lado in modelo["edges"]}
    roles = []
    medianera = False
    for identificador in source_edge_ids:
        lado = por_id.get(identificador)
        if lado is None:
            continue
        roles.append(lado["role"])
        if lado.get("medianera"):
            medianera = True
    if medianera:
        return "medianera"
    if "gable" in roles:
        return "piñon"
    return "alero"


def clasificar_aristas(modelo):
    """Asigna a cada arista de la solución su papel constructivo.

    - borde de un solo paño: ``alero``, ``piñon`` o ``medianera`` según el lado fuente;
    - arista interior entre dos paños: ``cumbrera`` (quiebro horizontal de dos faldones que
      bajan a ambos lados), ``limatesa`` (igual pero inclinada, esquina saliente),
      ``limahoya`` (dos faldones que suben a ambos lados, esquina entrante) o ``quiebro``
      (cambio de pendiente que ni es cima ni es valle, p. ej. un amansardado).

    El convexo/cóncavo se decide con la normal interior exacta del anillo de cada paño
    (el interior queda a la izquierda de la arista recorrida en sentido antihorario), no
    con el centroide, que engaña en faldones no convexos; sin ``round()`` ni umbrales de
    coordenada.
    """
    validar_para_lectura(modelo)
    facetas = {f["id"]: f for f in modelo["solution"]["facets"]}
    resultado = []
    for arista in aristas(modelo):
        a, b = arista["a"], arista["b"]
        ids = arista["facet_ids"]
        # Longitud real 3D: las limas y los piñones son inclinados, no en planta.
        plano_z = facetas[ids[0]]["plane"]
        longitud = math.hypot(math.dist(a, b), cota(plano_z, b) - cota(plano_z, a))
        if len(ids) <= 1:
            rol = _rol_borde(modelo, arista["source_edge_ids"])
        else:
            medio = [(a[i] + b[i]) / 2 for i in range(2)]
            bajan = [_desciende_hacia_interior(facetas[fid], medio) for fid in ids[:2]]
            definidos = [valor for valor in bajan if valor is not None]
            plano0 = facetas[ids[0]]["plane"]
            desnivel = cota(plano0, b) - cota(plano0, a)
            horizontal = abs(desnivel) <= TOLERANCIA * max(longitud, 1.0)
            if definidos and all(definidos):
                rol = "cumbrera" if horizontal else "limatesa"
            elif definidos and not any(definidos):
                rol = "limahoya"
            else:
                # Pendientes opuestas (ni cima ni valle) o indecisas: cambio de pendiente.
                rol = "quiebro"
        registro = dict(arista)
        registro["rol"] = rol
        registro["longitud"] = longitud
        resultado.append(registro)
    return resultado
