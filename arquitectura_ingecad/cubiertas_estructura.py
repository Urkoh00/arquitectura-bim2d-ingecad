# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: despieza la solución de cubierta en barras referidas a incidencias y estaciones (s,d).
import json
import math
import uuid
from copy import deepcopy

from . import estructura_secciones as secciones
from .geom import barras
from .geom import dominio_cubierta as D
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import primero

ESQUEMA = "arq.estructura-cubierta/v1"
PAPELES = ("cumbrera", "par", "correa", "lima", "brochal")


def configuracion():
    return {
        "schema": ESQUEMA,
        "enabled": True,
        "spacing_s": 0.6,
        "spacing_d": 1.2,
        "limas": True,
        "brochales": True,
        "brochales_en_piezas": True,
        "pares": True,
        "correas": True,
        "offset": 0.0,
        "table_insert": None,
        "table_include_bim": False,
        "identities": [],
        "frames": [],
        "profiles": {
            papel: {
                "width": 0.08,
                "height": 0.18,
                "material": "madera",
                "density": 500.0,
            }
            for papel in PAPELES
        },
    }


def validar(config):
    if not isinstance(config, dict) or config.get("schema") != ESQUEMA:
        raise ValueError("Esquema de subestructura desconocido")
    for clave in ("enabled", "limas", "brochales", "pares", "correas"):
        if type(config.get(clave)) is not bool:
            raise ValueError("Opción de estructura no válida: " + clave)
    if type(config.get("table_include_bim", False)) is not bool:
        raise ValueError("La opción de contenido del cuadro debe ser lógica")
    for clave in ("spacing_s", "spacing_d", "offset"):
        valor = config.get(clave)
        if (
            isinstance(valor, bool)
            or not isinstance(valor, (int, float))
            or not math.isfinite(valor)
        ):
            raise ValueError("Medida de estructura no finita: " + clave)
        if (clave != "offset" and valor <= TOLERANCIA) or (
            clave == "offset" and valor < 0
        ):
            raise ValueError("Separación o desfase de estructura no válido")
    perfiles = config.get("profiles")
    if not isinstance(perfiles, dict) or set(perfiles) != set(PAPELES):
        raise ValueError("Se requiere una sección para cada papel de la estructura")
    for papel in PAPELES:
        perfil = perfiles[papel]
        if not isinstance(perfil, dict):
            # La ficha y la transacción consumen ValueError como rechazo de entrada.
            raise ValueError("Registro de sección no válido")  # noqa: TRY004
        if perfil.get("material") not in ("madera", "acero"):
            raise ValueError("El material de barra debe ser madera o acero")
        for clave in ("width", "height", "density"):
            valor = perfil.get(clave)
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                raise ValueError("Sección o densidad de barra no numérica")  # noqa: TRY004
            if not math.isfinite(valor) or valor <= TOLERANCIA:
                raise ValueError(
                    "Sección y densidad de barra deben ser positivas y finitas"
                )
    if "verification" in config:
        from .estructura_modelo import validar_configuracion

        validar_configuracion(config["verification"])
    for perfil in perfiles.values():
        if perfil.get("catalogue_code") or perfil.get("resistance_class"):
            secciones.propiedades(perfil)
            secciones.contorno(perfil)
    if config.get("table_insert") is not None and (
        not isinstance(config["table_insert"], (list, tuple))
        or len(config["table_insert"]) != 2
        or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
            for v in config["table_insert"]
        )
    ):
        raise ValueError("Inserción de cuadro no válida")
    identidades = config.get("identities", [])
    if not isinstance(identidades, list):
        raise ValueError("Identidades de barras no válidas")  # noqa: TRY004
    if any(
        not isinstance(registro, dict)
        or not isinstance(registro.get("reference"), dict)
        for registro in identidades
    ):
        raise ValueError("Referencias de barras no válidas")
    referencias = [clave_referencia(registro["reference"]) for registro in identidades]
    if len(referencias) != len(set(referencias)):
        raise ValueError("Referencias de barras repetidas")
    ids = [registro.get("id") for registro in identidades]
    if any(not isinstance(ident, str) or not ident for ident in ids) or len(ids) != len(
        set(ids)
    ):
        raise ValueError("Identidad de barra vacía o repetida")
    marcos = config.get("frames", [])
    if not isinstance(marcos, list) or any(
        not isinstance(marco, dict)
        or not all(
            isinstance(marco.get(k), str) and marco[k]
            for k in ("facet_id", "start_vertex_id", "end_vertex_id")
        )
        for marco in marcos
    ):
        raise ValueError("Referencias de orientación de retícula no válidas")


def clave_referencia(referencia):
    """Solo referencias semánticas: ningún punto, dimensión ni proximidad da un ID."""

    def canonico(valor):
        if isinstance(valor, dict):
            return {clave: canonico(dato) for clave, dato in valor.items()}
        if isinstance(valor, list):
            # Las listas de referencias son conjuntos de incidencias, no caminos.
            # Copiar remapea sus UUID sin mantener el orden léxico anterior;
            # canonicalizarlos aquí evita inventar barras nuevas al Rehacer.
            return sorted((canonico(dato) for dato in valor), key=serializar)
        return valor

    def serializar(valor):
        return json.dumps(valor, sort_keys=True, separators=(",", ":"), allow_nan=False)

    return serializar(canonico(referencia))


def preparar_marcos(modelo):
    """La referencia lateral sigue vértices identificados también al reflejar.

    Una rotación de 90° de la gradiente cambia de mano bajo una simetría. Sin
    esta referencia, una retícula a media separación empezaría en el otro lado
    y dejaría de ser la imagen de la estructura anterior.
    """
    config = modelo["structure"]
    anteriores = {fila["facet_id"]: fila for fila in config.get("frames", [])}
    vertices = {
        v["id"] for a in [modelo["outer"], *modelo["holes"]] for v in a["vertices"]
    }
    lados = {lado["id"]: lado for lado in modelo["edges"]}
    nuevos = []
    for faceta in modelo["solution"]["facets"]:
        anterior = anteriores.get(faceta["id"])
        if anterior and all(
            anterior.get(k) in vertices for k in ("start_vertex_id", "end_vertex_id")
        ):
            nuevos.append(deepcopy(anterior))
            continue
        candidatos = sorted(
            ident for ident in faceta["source_edge_ids"] if ident in lados
        )
        if not candidatos:
            raise ValueError(
                "El paño requiere un lado fuente identificado para orientar la retícula"
            )
        lado = lados[candidatos[0]]
        nuevos.append(
            {
                "facet_id": faceta["id"],
                "start_vertex_id": lado["start_vertex_id"],
                "end_vertex_id": lado["end_vertex_id"],
            }
        )
    config["frames"] = nuevos


def _lateral(modelo, faceta, eje):
    marco = next(
        (
            fila
            for fila in modelo["structure"].get("frames", [])
            if fila["facet_id"] == faceta["id"]
        ),
        None,
    )
    if marco is None:
        raise ValueError("Falta la referencia lateral identificada del paño")
    vertices = {
        v["id"]: v["xy"]
        for a in [modelo["outer"], *modelo["holes"]]
        for v in a["vertices"]
    }
    a, b = (vertices[marco[k]] for k in ("start_vertex_id", "end_vertex_id"))
    signo = -1 if math.fsum((b[i] - a[i]) * eje[i] for i in range(2)) < 0 else 1
    return [signo * valor for valor in eje]


def _referencia_arista(arista):
    return {
        "facet_ids": sorted(arista["facet_ids"]),
        "source_edge_ids": sorted(arista["source_edge_ids"]),
    }


def _limite(punto, identificador, aristas):
    referencias = [
        _referencia_arista(arista)
        for arista in aristas
        if identificador in arista["facet_ids"]
        and D.en_tramo(punto, arista["a"], arista["b"])
    ]
    if not referencias:
        raise ValueError("Extremo de barra sin incidencia identificada en la cubierta")
    return sorted(referencias, key=clave_referencia)


def _en_hueco(punto, huecos):
    """El borde de una ventana o una buhardilla es el límite de la barra que interrumpe."""
    return next(([{"facet_ids": [], "source_edge_ids": [ident]}] for ident, anillo in huecos
                 if any(D.en_tramo(punto, a, b) for a, b in D.segmentos(anillo))), None)


def _rectangulo(faceta, base, anillo):
    """(s0, s1, d0, d1) del hueco en los ejes del paño, o None si ese rectángulo se sale de él."""
    origen = base["origen"][:2]
    en = lambda eje: [math.fsum((p[i] - origen[i]) * eje[i] for i in range(2)) for p in anillo]
    s, d = en(base["eje_s"]), en(base["eje_d"])
    caja = (min(s), max(s), min(d), max(d))
    esquinas = _esquinas(base, caja)
    if all(D.contiene(p, faceta["outer"]) and not any(D.contiene(p, h) for h in faceta["holes"]) for p in esquinas):
        return caja
    return None


def _punto_base(base, s, d):
    return [base["origen"][i] + base["eje_s"][i] * s + base["eje_d"][i] * d for i in range(2)]


def _esquinas(base, caja):
    s0, s1, d0, d1 = caja
    puntos = [_punto_base(base, s, d) for s, d in ((s0, d0), (s1, d0), (s1, d1), (s0, d1))]
    return puntos if D.area(puntos) > 0 else puntos[::-1]


def _tramos(faceta, origen, direccion):
    """Interseca una recta con el paño y sus huecos; no la sustituye por su caja."""
    parametros = []
    for anillo in [faceta["outer"], *faceta["holes"]]:
        for a, b in D.segmentos(anillo):
            da = direccion[0] * (a[1] - origen[1]) - direccion[1] * (a[0] - origen[0])
            db = direccion[0] * (b[1] - origen[1]) - direccion[1] * (b[0] - origen[0])
            if abs(da) <= TOLERANCIA:
                parametros.append(
                    math.fsum((a[i] - origen[i]) * direccion[i] for i in range(2))
                )
            if da * db < 0:
                proporcion = da / (da - db)
                punto = [a[i] + proporcion * (b[i] - a[i]) for i in range(2)]
                parametros.append(
                    math.fsum((punto[i] - origen[i]) * direccion[i] for i in range(2))
                )
    ordenados = []
    for valor in sorted(parametros):
        if not ordenados or valor - ordenados[-1] > TOLERANCIA:
            ordenados.append(valor)
    for indice in range(len(ordenados) - 1):
        a, b = ordenados[indice : indice + 2]
        medio = [origen[i] + direccion[i] * ((a + b) / 2) for i in range(2)]
        if D.contiene(medio, faceta["outer"]) and not any(
            D.contiene(medio, patio) for patio in faceta["holes"]
        ):
            yield (
                [origen[i] + direccion[i] * valor for i in range(2)] for valor in (a, b)
            )


def descriptores(modelo):
    from . import cubiertas as C

    config = modelo.get("structure")
    if not config:
        return []
    validar(config)
    if not config["enabled"]:
        return []
    C.validar_para_lectura(modelo)
    aristas = C.clasificar_aristas(modelo)
    facetas = {f["id"]: f for f in modelo["solution"]["facets"]}
    resultado = []

    def agregar(papel, a, b, ids, referencia):
        if math.dist(a, b) <= TOLERANCIA:
            return
        perfil = config["profiles"][papel]
        planos = [C.plano_inferior(modelo, facetas[ident]) for ident in ids]
        superior = facetas[ids[0]]["plane"]
        inicio = [*a, C.cota(superior, a)]
        final = [*b, C.cota(superior, b)]
        marco = barras.base(inicio, final, TOLERANCIA)
        # Cumbreras y limas cumplen los planos incidentes, incluso cuando los
        # intradoses de espesor normal no se encuentran a la misma cota.
        descenso = (
            max(
                C.cota(superior, punto)
                - C.cota(plano, punto)
                + barras.descenso(plano, marco, perfil["width"], perfil["height"])
                for plano in planos
                for punto in (a, b)
            )
            + config["offset"]
        )
        inicio[2] -= descenso
        final[2] -= descenso
        resultado.append(
            {
                "reference": {"role": papel, **referencia},
                "role": papel,
                "a": inicio,
                "b": final,
                "facet_ids": sorted(ids),
                "profile": deepcopy(perfil),
                "ifc_class": "IfcBeam"
                if papel in ("cumbrera", "lima")
                else "IfcMember",
            }
        )

    for arista in aristas:
        if arista["rol"] == "cumbrera" or (
            config["limas"] and arista["rol"] in ("limatesa", "limahoya")
        ):
            papel = "cumbrera" if arista["rol"] == "cumbrera" else "lima"
            agregar(
                papel,
                arista["a"],
                arista["b"],
                arista["facet_ids"],
                {"edge": _referencia_arista(arista)},
            )
    # Los pares y las correas se interrumpen en las ventanas y las buhardillas.
    huecos, cajas = [], []
    if modelo.get("openings"):
        from .cubiertas_huecos import resolver as resolver_piezas

        huecos = [(pieza["id"], trazado["hueco"], sitio.faceta["id"])
                  for pieza, sitio, trazado, motivo in resolver_piezas(modelo) if not motivo]
    for faceta in facetas.values():
        base = C.base_local(faceta)
        base["eje_s"] = _lateral(modelo, faceta, base["eje_s"])
        origen = base["origen"][:2]
        propios = [(ident, anillo) for ident, anillo, f in huecos if f == faceta["id"]]
        cortes = {"correa": propios, "par": propios}
        # Un dibujo de la 1.49.38 no tenía estos brochales ni sus identidades: aparecen al volver
        # a resolver la cubierta, no al leerla.
        if config["brochales"] and config["pares"] and config.get("brochales_en_piezas"):
            # El par para en su brochal, que es recto: se corta por el rectángulo del hueco.
            cortes["par"] = []
            for ident, anillo in propios:
                caja = _rectangulo(faceta, base, anillo)
                cortes["par"].append((ident, _esquinas(base, caja) if caja else anillo))
                if caja:
                    cajas.append((ident, faceta, base, caja))
        if (config["pares"] or config["correas"]) and math.hypot(
            *base["eje_d"]
        ) <= TOLERANCIA:
            raise ValueError(
                "Un paño horizontal no define la dirección de máxima pendiente"
            )
        for papel, transversal, direccion, paso, habilitado in (
            ("par", base["eje_s"], base["eje_d"], config["spacing_s"], config["pares"]),
            (
                "correa",
                base["eje_d"],
                base["eje_s"],
                config["spacing_d"],
                config["correas"],
            ),
        ):
            if not habilitado:
                continue
            propios = cortes[papel]
            perforada = {**faceta, "holes": [*faceta["holes"], *(anillo for _ident, anillo in propios)]}
            coordenadas = [
                math.fsum((p[i] - origen[i]) * transversal[i] for i in range(2))
                for p in faceta["outer"]
            ]
            minimo, maximo = min(coordenadas), max(coordenadas)
            cantidad = max(0, math.ceil((maximo - minimo) / paso - 0.5))
            if cantidad > 10000:
                raise ValueError(
                    "La separación produce más de 10000 estaciones en un paño"
                )
            for estacion in range(cantidad):
                posicion = minimo + (estacion + 0.5) * paso
                # El cociente puede quedar unos ulps por encima de un entero.
                # Una estación sobre el borde no es una nueva barra interior.
                if posicion >= maximo - TOLERANCIA or posicion <= minimo + TOLERANCIA:
                    continue
                punto = [origen[i] + transversal[i] * posicion for i in range(2)]
                for a, b in _tramos(perforada, punto, direccion):
                    bordes = sorted(
                        [
                            _en_hueco(a, propios) or _limite(a, faceta["id"], aristas),
                            _en_hueco(b, propios) or _limite(b, faceta["id"], aristas),
                        ],
                        key=clave_referencia,
                    )
                    agregar(
                        papel,
                        a,
                        b,
                        [faceta["id"]],
                        {
                            "facet_ids": [faceta["id"]],
                            "station": estacion,
                            "borders": bordes,
                        },
                    )
    if config["brochales"]:
        anillos_patio = {anillo["id"] for anillo in modelo["holes"]}
        lados_patio = {
            lado["id"]: lado["ring_id"]
            for lado in modelo["edges"]
            if lado["ring_id"] in anillos_patio
        }
        for arista in aristas:
            fuentes = sorted(set(arista["source_edge_ids"]) & set(lados_patio))
            if not fuentes:
                continue
            ids = arista["facet_ids"]
            medio = [(arista["a"][i] + arista["b"][i]) / 2 for i in range(2)]
            agregar(
                "brochal",
                arista["a"],
                arista["b"],
                ids,
                {"facet_ids": sorted(ids), "border": _limite(medio, ids[0], aristas)},
            )
            brochal = resultado[-1]
            extremos_declarados = []
            for punto in (brochal["a"], brochal["b"]):
                apoyos = []
                for miembro in resultado:
                    if miembro["role"] not in ("par", "lima") or not set(
                        miembro["facet_ids"]
                    ) & set(ids):
                        continue
                    if not D.en_tramo(punto[:2], miembro["a"][:2], miembro["b"][:2]):
                        continue
                    interior = (
                        min(
                            math.dist(punto[:2], miembro["a"][:2]),
                            math.dist(punto[:2], miembro["b"][:2]),
                        )
                        > TOLERANCIA
                    )
                    if miembro["role"] == "lima" or interior:
                        apoyos.append(deepcopy(miembro["reference"]))
                extremos_declarados.append(sorted(apoyos, key=clave_referencia))
            # Este enlace nace del borde identificado del patio y de sus
            # extremos de montaje; no convierte cruces interiores en apoyos.
            brochal["support_declaration"] = {
                "kind": "patio-edge",
                "ring_ids": sorted({lados_patio[ident] for ident in fuentes}),
                "source_edge_ids": fuentes,
                "end_support_references": extremos_declarados,
            }
        for ident, faceta, base, caja in cajas:
            _brochales_de_hueco(modelo, ident, faceta, base, caja, resultado, agregar)
    claves = [clave_referencia(barra["reference"]) for barra in resultado]
    if len(claves) != len(set(claves)):
        raise ValueError(
            "Incidencias de estructura ambiguas; no se emparejan barras por proximidad"
        )
    return resultado


def _brochales_de_hueco(modelo, ident, faceta, base, caja, resultado, agregar):
    """Dos brochales que recogen los pares cortados por una ventana o una buhardilla.

    Van del par entero más próximo de un lado al del otro. Si a algún lado no hay
    un par entero que los reciba, no se inventa el apoyo: quedan sin poner y se avisa."""
    s0, s1, d0, d1 = caja
    origen = base["origen"][:2]
    eje = lambda punto, cual: math.fsum((punto[i] - origen[i]) * base[cual][i] for i in range(2))
    pares = [b for b in resultado if b["role"] == "par" and b["facet_ids"] == [faceta["id"]]]
    borde = clave_referencia([{"facet_ids": [], "source_edge_ids": [ident]}])
    if not any(clave_referencia(extremo) == borde for b in pares for extremo in b["reference"]["borders"]):
        return                              # ningún par lo cruza: la pieza cabe entre dos
    lados = []
    for d in (d0, d1):
        izquierda, derecha = None, None
        for par in pares:
            s = eje(par["a"], "eje_s")
            extremos = sorted((eje(par["a"], "eje_d"), eje(par["b"], "eje_d")))
            if not extremos[0] + TOLERANCIA < d < extremos[1] - TOLERANCIA:
                continue
            if s < s0 - TOLERANCIA and (izquierda is None or s > izquierda[0]):
                izquierda = (s, par)
            elif s > s1 + TOLERANCIA and (derecha is None or s < derecha[0]):
                derecha = (s, par)
        lados.append((d, izquierda, derecha))
    paso = modelo["structure"]["spacing_s"]
    if any(a is None or b is None or s0 - a[0] > paso + TOLERANCIA or b[0] - s1 > paso + TOLERANCIA for _d, a, b in lados):
        return
    buhardilla = primero((p for p in modelo["openings"] if p["id"] == ident), "no se encuentra el dato buscado")["tipo"] == "buhardilla"
    for nombre, (d, a, b) in zip(("bajo", "alto"), lados):
        agregar("brochal", _punto_base(base, a[0], d), _punto_base(base, b[0], d), [faceta["id"]], {
            "facet_ids": [faceta["id"]], "side": nombre,
            "border": [{"facet_ids": [], "source_edge_ids": [ident]}]})
        resultado[-1]["support_declaration"] = {
            "kind": "opening-edge", "opening_id": ident, "source_edge_ids": [ident], "dormer": buhardilla,
            "end_support_references": [[deepcopy(x[1]["reference"])] for x in (a, b)]}


def pares_sin_brochal(modelo):
    """Pares y correas cortados por una ventana o una buhardilla cuyo extremo no recoge nadie."""
    piezas = {p["id"] for p in modelo.get("openings") or ()}
    barras_ = descriptores(modelo)
    puestos = {b["support_declaration"]["opening_id"] for b in barras_
               if b.get("support_declaration", {}).get("kind") == "opening-edge"}
    sueltos = piezas - puestos
    return [b for b in barras_ if b["role"] == "par"
            and any(sueltos & set(lado["source_edge_ids"]) for borde in b["reference"]["borders"] for lado in borde)]


def sincronizar_identidades(modelo):
    """Se llama al resolver la fuente, nunca para inventar identidades al leer."""
    config = modelo.get("structure")
    if config is None:
        return
    if not config.get("brochales_en_piezas"):
        from .cubiertas import huella_entrada

        config["brochales_en_piezas"] = True
        modelo["solution"]["input_fingerprint"] = huella_entrada(modelo)
    anteriores = {
        clave_referencia(fila["reference"]): fila["id"]
        for fila in config.get("identities", [])
    }
    config["identities"] = [
        {
            "id": anteriores.get(clave_referencia(barra["reference"]))
            or uuid.uuid4().hex,
            "reference": barra["reference"],
        }
        for barra in descriptores(modelo)
    ]


def generar(modelo):
    despiece = descriptores(modelo)
    identidades = {
        clave_referencia(fila["reference"]): fila["id"]
        for fila in modelo.get("structure", {}).get("identities", [])
    }
    for barra in despiece:
        identificador = identidades.get(clave_referencia(barra["reference"]))
        if not identificador:
            raise ValueError(
                "La identidad de la subestructura está desactualizada; resuelva la cubierta"
            )
        barra["id"] = identificador
    return despiece


def medir(modelo):
    grupos = {}
    for barra in generar(modelo):
        perfil = barra["profile"]
        grupo = (
            barra["role"],
            perfil["material"],
            perfil["width"],
            perfil["height"],
            perfil["density"],
            perfil.get("catalogue_code", ""),
            perfil.get("resistance_class", ""),
        )
        fila = grupos.setdefault(
            grupo,
            {
                "papel": grupo[0],
                "material": grupo[1],
                "ancho": grupo[2],
                "canto": grupo[3],
                "densidad": grupo[4],
                "piezas": 0,
                "longitud": 0.0,
                "volumen": 0.0,
                "masa": 0.0,
            },
        )
        longitud = math.dist(barra["a"], barra["b"])
        volumen = longitud * secciones.area(perfil)
        fila["piezas"] += 1
        fila["longitud"] += longitud
        fila["volumen"] += volumen
        fila["masa"] += longitud * secciones.masa_lineal(perfil)
    filas = [grupos[k] for k in sorted(grupos)]
    return {
        "despiece": filas,
        "volumen_madera": math.fsum(
            f["volumen"] for f in filas if f["material"] == "madera"
        ),
        "masa_acero": math.fsum(f["masa"] for f in filas if f["material"] == "acero"),
        "piezas": sum(f["piezas"] for f in filas),
    }
