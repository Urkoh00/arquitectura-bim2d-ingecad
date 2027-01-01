# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: deriva tributarias, canalones y puntos de recogida desde la cubierta única.
import math
import uuid
from copy import deepcopy

from . import pluviales_hs5 as HS
from .cubiertas_estructura import clave_referencia
from .geom import dominio_cubierta as D
from .geom import tributarias as TR
from .geom.soldadura import TOLERANCIA, Soldador
from .incidencias_ejecucion import primero

ESQUEMA = "arq.pluviales-cubierta/v1"


def configuracion():
    return {
        "schema": ESQUEMA,
        "enabled": True,
        "preset": "C",
        "intensity": 100.0,
        "slope_pct": 0.5,
        "max_run": 16.0,
        "ground_offset": 0.0,
        "section": "semicircular",
        "material": "Metal",
        "wall": 0.002,
        "directions": [],
        "identities": [],
        "table_insert": None,
        "table_include_bim": False,
    }


def validar(config):
    if not isinstance(config, dict) or config.get("schema") != ESQUEMA:
        raise ValueError("Esquema de pluviales desconocido")
    if (
        type(config.get("enabled")) is not bool
        or type(config.get("table_include_bim")) is not bool
    ):
        raise ValueError("Opciones de pluviales no válidas")
    if config.get("preset") not in HS.PREAJUSTES:
        raise ValueError("Preajuste pluviométrico desconocido")
    for clave in ("intensity", "slope_pct", "max_run", "wall"):
        HS.positivo(config.get(clave), clave)
    HS.columna_pendiente(config["slope_pct"])
    if config["wall"] >= 0.01:
        raise ValueError("Espesor de pared fuera del intervalo admitido (0 a 0,01 m)")
    if config.get("section") not in ("semicircular", "rectangular"):
        raise ValueError("Sección de canalón no válida")
    if not isinstance(config.get("material"), str) or not config["material"].strip():
        raise ValueError("Material de pluviales vacío")
    suelo = config.get("ground_offset")
    if type(suelo) not in (int, float) or not math.isfinite(suelo):
        raise ValueError("Cota de suelo no finita")
    punto = config.get("table_insert")
    if punto is not None and (
        not isinstance(punto, (list, tuple))
        or len(punto) != 2
        or any(type(v) not in (int, float) or not math.isfinite(v) for v in punto)
    ):
        raise ValueError("Inserción del cuadro de pluviales no válida")
    for clave in ("identities", "directions"):
        if not isinstance(config.get(clave), list):
            # La ficha y las transacciones rechazan entradas con ValueError.
            raise ValueError("Referencias de pluviales no válidas")  # noqa: TRY004
    from .cubiertas_reparto import validar_aceptacion

    validar_aceptacion(config.get('distribution_approval'))
    registros = config["identities"]
    if any(
        not isinstance(r, dict)
        or not isinstance(r.get("reference"), dict)
        or not isinstance(r.get("id"), str)
        or not r["id"]
        for r in registros
    ):
        raise ValueError("Identidades de pluviales no válidas")
    ids = [r["id"] for r in registros]
    claves = [clave_referencia(r["reference"]) for r in registros]
    if len(ids) != len(set(ids)) or len(claves) != len(set(claves)):
        raise ValueError("Identidades o referencias de pluviales repetidas")
    if any(
        not isinstance(r, dict)
        or not isinstance(r.get("reference"), dict)
        or not isinstance(r.get("start"), dict)
        for r in config["directions"]
    ):
        raise ValueError("Orientaciones de pluviales no válidas")


def referencia_arista(arista):
    return {
        "facet_ids": sorted(arista["facet_ids"]),
        "source_edge_ids": sorted(arista["source_edge_ids"]),
    }


def referencia_nudo(punto, aristas, modelo):
    incidentes = [a for a in aristas if D.en_tramo(punto, a["a"], a["b"])]
    return {
        "facet_ids": sorted({i for a in incidentes for i in a["facet_ids"]}),
        "source_edge_ids": sorted(
            {i for a in incidentes for i in a["source_edge_ids"]}
        ),
        "vertex_ids": sorted(
            v["id"]
            for anillo in [modelo["outer"], *modelo["holes"]]
            for v in anillo["vertices"]
            if math.dist(v["xy"], punto) <= TOLERANCIA
        ),
    }


def tributarias(modelo):
    """Áreas disjuntas en proyección horizontal hasta el primer colector.

    Los quiebros transmiten la trayectoria al paño siguiente. Una limahoya
    recoge su área y tiene descarga propia: no se vuelve a sumar al alero.
    """
    from . import cubiertas as C
    from . import cubiertas_formacion as F

    C.validar_para_lectura(modelo)
    if F.tiene(modelo):
        return F.tributarias(modelo)
    aristas = C.clasificar_aristas(modelo)
    facetas = {f["id"]: f for f in modelo["solution"]["facets"]}
    salidas = {ident: TR.salidas_faceta(f, aristas) for ident, f in facetas.items()}
    filas = {}

    def recorrer(ident, piezas, transformar, visitadas):
        if ident in visitadas:
            raise ValueError(
                "Ciclo de desagüe entre paños: revise la solución de cubierta"
            )
        direccion, bordes = salidas[ident]
        for arista, pieza, datos in TR.repartir(piezas, bordes, direccion, transformar):
            if arista["rol"] == "quiebro":
                siguientes = [i for i in arista["facet_ids"] if i != ident]
                if len(siguientes) != 1:
                    raise ValueError("Quiebro sin un único paño receptor")
                recorrer(siguientes[0], [pieza], datos["salida"], {*visitadas, ident})
                continue
            if arista["rol"] not in ("alero", "limahoya", "medianera"):
                if arista["rol"] == "piñon":
                    raise ValueError(
                        "El agua de un faldón llega al borde de un piñón que no es perpendicular "
                        "a su alero y ahí no hay canalón que la recoja. Dibuje el piñón "
                        "perpendicular al alero o declare ese lado como medianera con canalón")
                raise ValueError("Trayectoria sin colector válido: " + arista["rol"])
            ref = referencia_arista(arista)
            fila = filas.setdefault(
                clave_referencia(ref),
                {**deepcopy(arista), "reference": ref, "catchments": [], "area": 0.0},
            )
            fila["catchments"].append(
                {"polygon": pieza, "u": datos["u"], "facet_id": ident}
            )
            fila["area"] += abs(D.area(pieza))

    for ident, faceta in facetas.items():
        recorrer(ident, D.celdas(faceta["outer"], faceta["holes"]), lambda p: p, set())
    proyectada = math.fsum(
        abs(D.area(p))
        for f in facetas.values()
        for p in D.celdas(f["outer"], f["holes"])
    )
    calculada = math.fsum(f["area"] for f in filas.values())
    perimetro = math.fsum(math.dist(a["a"], a["b"]) for a in aristas)
    if abs(proyectada - calculada) > TOLERANCIA * max(perimetro, 1.0):
        raise ValueError("Las tributarias no cubren exactamente el área proyectada")
    return [filas[k] for k in sorted(filas)]


def preparar_orientaciones(modelo):
    from . import cubiertas as C
    from . import cubiertas_formacion as F

    if F.tiene(modelo):
        modelo["drainage"]["directions"] = []      # sin canalones: nada que orientar
        return
    aristas = C.clasificar_aristas(modelo)
    config = modelo["drainage"]
    anteriores = {
        clave_referencia(r["reference"]): r["start"] for r in config["directions"]
    }
    filas = []
    for arista in aristas:
        if arista["rol"] not in ("alero", "medianera", "limahoya"):
            continue
        referencia = referencia_arista(arista)
        extremos = [referencia_nudo(arista[k], aristas, modelo) for k in ("a", "b")]
        if clave_referencia(extremos[0]) == clave_referencia(extremos[1]):
            raise ValueError(
                "Colector sin extremos distinguibles por sus referencias fuente"
            )
        inicio = anteriores.get(clave_referencia(referencia))
        if inicio is None or clave_referencia(inicio) not in {
            clave_referencia(e) for e in extremos
        }:
            inicio = min(extremos, key=clave_referencia)
        filas.append({"reference": referencia, "start": inicio})
    config["directions"] = filas


def orientar(fila, modelo, aristas):
    inicio = primero((
        r["start"]
        for r in modelo["drainage"]["directions"]
        if clave_referencia(r["reference"]) == clave_referencia(fila["reference"])
    ), "no se encuentra el dato buscado")
    if clave_referencia(
        referencia_nudo(fila["a"], aristas, modelo)
    ) == clave_referencia(inicio):
        return fila
    salida = deepcopy(fila)
    salida["a"], salida["b"] = fila["b"], fila["a"]
    for captacion in salida["catchments"]:
        x, y, constante = captacion["u"]
        captacion["u"] = [-x, -y, 1.0 - constante]
    return salida


def superficie_tramo(fila, desde, hasta):
    area = []
    for captacion in fila["catchments"]:
        x, y, constante = captacion["u"]
        pieza = TR.aplicar(
            captacion["polygon"],
            [(x, y, constante - desde), (-x, -y, hasta - constante)],
        )
        if pieza:
            area.append(abs(D.area(pieza)))
    return math.fsum(area)


def _normal_exterior(fila, faceta):
    medio = [(fila["a"][i] + fila["b"][i]) / 2 for i in range(2)]
    for anillo in [faceta["outer"], *faceta["holes"]]:
        for a, b in D.segmentos(anillo):
            if D.en_tramo(medio, a, b):
                largo = math.dist(a, b)
                return [(b[1] - a[1]) / largo, (a[0] - b[0]) / largo]
    raise ValueError("No se encuentra la cara exterior del colector")


def _descriptores_completos(modelo):
    from . import cubiertas as C

    config = modelo.get("drainage")
    if not config or not config["enabled"]:
        return [], []
    validar(config)
    from . import cubiertas_formacion as F

    if F.tiene(modelo):
        return _descriptores_formacion(modelo, config)
    from . import cubiertas_reparto as R

    propuesta, planes = R.preparar(modelo)
    if propuesta['repartos'] and (
        not propuesta['aplicable']
        or not R.aceptado(config.get('distribution_approval'), propuesta)
    ):
        raise HS.CapacidadFueraDeTabla(
            'Capacidad tabulada superada. Reparto pendiente de aceptación: ' + R.texto(propuesta))
    facetas = {f["id"]: f for f in modelo["solution"]["facets"]}
    bordes_patio = {
        e["id"]
        for e in modelo["edges"]
        if any(e["ring_id"] == h["id"] for h in modelo["holes"])
    }
    piezas = []
    colectores = []
    desagues = []
    total_area = math.fsum(fila['area'] for fila, _tramos in planes)
    minimo = HS.minimo_sumideros(total_area)
    for fila, tramos in planes:
        seccion = "rectangular" if fila["rol"] == "medianera" else config["section"]
        areas = [tramo['area'] for tramo in tramos]
        medidas = [HS.canalon(a, config["intensity"], config["slope_pct"], seccion)
                   for a in areas]
        diametros = [HS.bajante(a, config["intensity"]) for a in areas]
        plano = facetas[fila["facet_ids"][0]]["plane"]
        patio = bool(bordes_patio.intersection(fila["source_edge_ids"]))
        referencia = fila["reference"]
        registro = {
            "reference": referencia,
            "a": fila["a"],
            "b": fila["b"],
            "role": fila["rol"],
            "area": fila["area"],
            "area_corrected": HS.superficie_corregida(
                fila["area"], config["intensity"]
            ),
            "patio": patio,
            "segments": [],
        }
        for indice, (area, medida, dn_bajante) in enumerate(
            zip(areas, medidas, diametros)
        ):
            if area <= TOLERANCIA**2:
                continue
            a, b = (
                [fila["a"][i] + (fila["b"][i] - fila["a"][i]) * t for i in range(2)]
                for t in (tramos[indice]['desde'], tramos[indice]['hasta'])
            )
            normal = (
                [0.0, 0.0]
                if fila["rol"] == "limahoya"
                else _normal_exterior(fila, facetas[fila["facet_ids"][0]])
            )
            signo = -1 if fila["rol"] == "medianera" else 1
            separacion = signo * (medida["ancho_m"] / 2.0 + 0.02)
            a3, b3 = (
                [
                    p[0] + normal[0] * separacion,
                    p[1] + normal[1] * separacion,
                    C.cota(plano, p) - 0.02,
                ]
                for p in (a, b)
            )
            pendiente = config["slope_pct"] / 100.0
            if abs(a3[2] - b3[2]) >= pendiente * math.dist(a, b):
                bajo = a3 if a3[2] < b3[2] else b3
                brazos = [(a3, b3)]
            else:
                bajo = [(a3[i] + b3[i]) / 2 for i in range(3)]
                bajo[2] = min(a3[2], b3[2]) - pendiente * math.dist(a, b) / 2.0
                brazos = [(a3, bajo), (bajo, b3)]
            ref_tramo = tramos[indice]['reference']
            for brazo, (inicio, final) in enumerate(brazos):
                area_brazo = area
                if len(brazos) == 2:
                    # Los brazos conservan el DN conservador del tramo completo,
                    # pero su dato BIM corresponde solo a la mitad que recogen.
                    area_brazo = superficie_tramo(
                        fila,
                        tramos[indice]['desde'] + brazo / 2 * (
                            tramos[indice]['hasta'] - tramos[indice]['desde']),
                        tramos[indice]['desde'] + (brazo + 1) / 2 * (
                            tramos[indice]['hasta'] - tramos[indice]['desde']),
                    )
                piezas.append(
                    {
                        "reference": {**ref_tramo, "role": "canalon", "arm": brazo},
                        "role": "canalon",
                        "a": inicio,
                        "b": final,
                        "hidden": fila["rol"] == "medianera",
                        "patio": patio,
                        "sizing": medida,
                        "material": config["material"],
                        "wall": config["wall"],
                        "area": area_brazo,
                        "collector_role": fila["rol"],
                    }
                )
            desagues.append(
                {
                    "point": bajo,
                    "area": area,
                    "reference": ref_tramo,
                    "sump": patio or fila["rol"] in ("medianera", "limahoya"),
                    "dn": dn_bajante,
                }
            )
            registro["segments"].append(
                {
                    "reference": ref_tramo,
                    "area": area,
                    "sizing": medida,
                    "downspout_mm": dn_bajante,
                    "length": math.fsum(
                        math.dist(inicio, final) for inicio, final in brazos
                    ),
                }
            )
        colectores.append(registro)
    # La unión por distancia solo construye la incidencia física. El UUID del
    # nudo depende de todas sus referencias fuente, nunca del índice del soldador.
    soldador = Soldador()
    grupos = {}
    for desague in desagues:
        grupos.setdefault(soldador.indice(desague["point"]), []).append(desague)
    if len(grupos) < minimo:
        raise ValueError(
            "Puntos de recogida insuficientes para la tabla 4.6; revise el trazado"
        )
    suelo = config["ground_offset"] - modelo["base_offset"]
    diametros_reales = {}
    for grupo in grupos.values():
        area = math.fsum(d["area"] for d in grupo)
        diametro = HS.bajante(area, config["intensity"])
        for desague in grupo:
            diametros_reales[clave_referencia(desague["reference"])] = diametro
        punto = grupo[0]["point"]
        if punto[2] - suelo <= TOLERANCIA:
            raise ValueError(
                "La cota de suelo debe quedar por debajo de la recogida de agua"
            )
        referencias = sorted((d["reference"] for d in grupo), key=clave_referencia)
        comun = {
            "a": punto,
            "b": [punto[0], punto[1], suelo],
            "area": area,
            "diameter_mm": diametro,
            "material": config["material"],
            "wall": config["wall"],
        }
        piezas.append(
            {
                **comun,
                "reference": {"role": "bajante", "collectors": referencias},
                "role": "bajante",
            }
        )
        if any(d["sump"] for d in grupo):
            piezas.append(
                {
                    **comun,
                    "reference": {"role": "cazoleta", "collectors": referencias},
                    "role": "cazoleta",
                    "filter_area_m2": 1.75 * math.pi * (diametro / 2000) ** 2,
                }
            )
    for colector in colectores:
        for tramo in colector["segments"]:
            tramo["downspout_mm"] = diametros_reales[
                clave_referencia(tramo["reference"])
            ]
    return piezas, colectores


def _descriptores_formacion(modelo, config):
    """Cubierta plana con formación de pendientes: una cazoleta y su bajante por cada punto
    de recogida, con la bajante de la tabla 4.8 para el área que recoge, y el número de
    sumideros de la tabla 4.6 del DB HS 5 para toda la cubierta."""
    from . import cubiertas_formacion as F

    filas = tributarias(modelo)
    total = math.fsum(f["area"] for f in filas)
    minimo = HS.minimo_sumideros(total)
    if len(filas) < minimo:
        # Mientras se van poniendo cazoletas, la red queda pendiente sin impedir la cubierta.
        raise HS.CapacidadFueraDeTabla(
            f"Cazoletas insuficientes para la tabla 4.6 del DB HS 5: {total:.0f} m² "
            f"piden {minimo} y hay {len(filas)}")
    cota = F.cota_cazoletas(modelo)
    suelo = config["ground_offset"] - modelo["base_offset"]
    if cota - suelo <= TOLERANCIA:
        raise ValueError("La cota de suelo debe quedar por debajo de la recogida de agua")
    piezas, colectores = [], []
    for fila in filas:
        diametro = HS.bajante(fila["area"], config["intensity"])
        q = fila["a"]
        referencias = [fila["reference"]]
        comun = {
            "a": [q[0], q[1], cota],
            "b": [q[0], q[1], suelo],
            "area": fila["area"],
            "diameter_mm": diametro,
            "material": config["material"],
            "wall": config["wall"],
        }
        piezas.append({**comun, "reference": {"role": "bajante", "collectors": referencias},
                       "role": "bajante"})
        piezas.append({**comun, "reference": {"role": "cazoleta", "collectors": referencias},
                       "role": "cazoleta", "filter_area_m2": 1.75 * math.pi * (diametro / 2000) ** 2})
        colectores.append({
            "reference": fila["reference"], "a": q, "b": q, "role": "sumidero",
            "area": fila["area"],
            "area_corrected": HS.superficie_corregida(fila["area"], config["intensity"]),
            "patio": False, "segments": [], "downspout_mm": diametro,
        })
    return piezas, colectores


def descriptores(modelo):
    """Solo una capacidad excedida deja pendiente la red; los demás errores se propagan."""
    try:
        return _descriptores_completos(modelo)
    except HS.CapacidadFueraDeTabla as error:
        config = modelo["drainage"]
        filas = []
        for original in tributarias(modelo):
            filas.append({**original, "role": original["rol"], "segments": [],
                          "area_corrected": HS.superficie_corregida(
                              original["area"], config["intensity"]),
                          "state": "pendiente", "reason": str(error)})
        # Una red parcialmente dimensionada parecería completa. No se generan
        # sólidos ni DN mientras quede sin resolver alguna recogida del conjunto.
        return [], filas


def estado(colectores, config):
    avisos = sorted({fila["reason"] for fila in colectores if fila.get("state") == "pendiente"})
    # Una cubierta sin recogidas no tiene red, aunque la configuración por defecto la active.
    valor = "pendiente" if avisos else "resuelto" if config.get("enabled") and colectores else "sin-red"
    return {"state": valor, "issues": avisos}


def sincronizar_identidades(modelo):
    config = modelo.get("drainage")
    if config is None:
        return
    previas = {clave_referencia(r["reference"]): r["id"] for r in config["identities"]}
    piezas, colectores = descriptores(modelo)
    config["sizing_status"] = estado(colectores, config)
    if config["sizing_status"]["state"] == "pendiente":
        return
    claves = [clave_referencia(p["reference"]) for p in piezas]
    if len(claves) != len(set(claves)):
        raise ValueError("Referencias de pluviales ambiguas")
    config["identities"] = [
        {
            "id": previas.get(clave_referencia(p["reference"])) or uuid.uuid4().hex,
            "reference": p["reference"],
        }
        for p in piezas
    ]


def generar(modelo):
    piezas, _colectores = descriptores(modelo)
    ids = {
        clave_referencia(r["reference"]): r["id"]
        for r in modelo.get("drainage", {}).get("identities", [])
    }
    for pieza in piezas:
        pieza["id"] = ids.get(clave_referencia(pieza["reference"]))
        if not pieza["id"]:
            raise ValueError("Pluviales sin identidad vigente; resuelva la cubierta")
    return piezas


def medir(modelo):
    piezas, colectores = descriptores(modelo)
    grupos = {}
    for pieza in piezas:
        seccion = pieza.get("sizing", {}).get("seccion", "circular")
        dn = pieza.get("diameter_mm") or pieza["sizing"]["diametro_mm"]
        clave = (pieza["role"], seccion, dn, pieza["material"])
        fila = grupos.setdefault(
            clave,
            {
                "papel": clave[0],
                "seccion": seccion,
                "diametro_mm": dn,
                "material": clave[3],
                "piezas": 0,
                "longitud": 0.0,
            },
        )
        fila["piezas"] += 1
        if pieza["role"] != "cazoleta":
            fila["longitud"] += math.dist(pieza["a"], pieza["b"])
    config = modelo.get("drainage") or configuracion()
    resultado_estado = estado(colectores, config)
    return {
        "estado": resultado_estado["state"],
        "avisos": resultado_estado["issues"],
        "despiece": [grupos[k] for k in sorted(grupos)],
        "tributarias": colectores,
        "superficie_proyectada": math.fsum(f["area"] for f in colectores),
        "superficie_corregida": math.fsum(f["area_corrected"] for f in colectores),
        "preajuste": config["preset"],
        "intensidad": config["intensity"],
        "bajantes": sum(p["role"] == "bajante" for p in piezas),
        "cazoletas": sum(p["role"] == "cazoleta" for p in piezas),
    }
