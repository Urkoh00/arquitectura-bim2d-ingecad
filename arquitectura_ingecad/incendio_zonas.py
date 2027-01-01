# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: qué resistencia al fuego exige el DB-SI a cada muro, puerta, forjado y pilar del modelo.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""DB-SI 1 (compartimentación), SI 2 (medianeras) y SI 6 (estructura), sin interfaz.

Cada recinto interior pertenece a una zona: una vivienda, las zonas comunes, un
establecimiento de otro uso, un aparcamiento, un local de riesgo especial o una
escalera que debe ser protegida. ``exigencia`` dice qué se pide entre dos zonas;
``filas`` lo compara con lo declarado (``fuego.py``).

Límites: los muros dobles con cámara no se reconocen como separación y los
vestíbulos de independencia no se deducen.
"""
from __future__ import annotations

from collections import namedtuple

from . import planta_recintos as PR
from .cumplimiento import numero_comprobado as _num, detalle, fila, peor
from .incidencias_ejecucion import primero

Zona = namedtuple("Zona", "clase nombre uso riesgo bajo")
Exigencia = namedtuple("Exigencia", "minutos puerta motivo")
#: puerta: (minutos, cierre, hace falta vestíbulo de independencia)

#: tabla 1.2: (h ≤ 15 m, h ≤ 28 m, h > 28 m, bajo rasante)
PAREDES = {"general": (60, 90, 120, 120), "publico": (90, 120, 180, 120)}
#: tabla 3.1 de SI 6: (sótano, h ≤ 15, h ≤ 28, h > 28)
ESTRUCTURA = {"general": (120, 60, 90, 120), "publico": (120, 90, 120, 180), "unifamiliar": (30, 30, 30, 30)}
#: tabla 2.2: (R y EI, minutos de la puerta, vestíbulo)
RIESGO = {"bajo": (90, 45, False), "medio": (120, 30, True), "alto": (180, 45, True)}
TRASTEROS = ((50, ""), (100, "bajo"), (500, "medio"), (float("inf"), "alto"))
GARAJE_LOCAL = 100.0
APARCAMIENTO = {"bajo_otro_uso": 120, "exclusivo": 90}
PROTEGIDA = 14.0
MEDIANERA = 120
#: otros usos que, en edificios de viviendas y hasta 500 m², no tienen que ser sector aparte (tabla 1.1)
SUBSIDIARIOS, SUBSIDIARIO_MAX = ("Docente", "Administrativo", "Residencial público"), 500.0


def _tramo(altura):
    return 0 if altura <= 15 else 1 if altura <= 28 else 2


def paredes(uso, altura, bajo):
    """EI de paredes y techos entre sectores (tabla 1.2)."""
    valores = PAREDES[uso]
    if bajo:
        return 180 if uso == "publico" and altura > 28 else valores[3]
    return valores[_tramo(altura)]


def estructura(uso, altura, bajo):
    """R de los elementos estructurales principales (SI 6, tabla 3.1)."""
    valores = ESTRUCTURA[uso]
    if bajo:
        return 180 if uso == "publico" and altura > 28 else valores[0]
    return valores[1 + _tramo(altura)]


def _uso(recintos):
    """Columna de las tablas según la clasificación SI de los recintos de un establecimiento."""
    etiquetas = [(r["registro"].get("cte") or {}).get("SI", "") for r in recintos]
    publico = any(e.startswith(("Comercial", "Pública concurrencia", "Hospitalario")) for e in etiquetas)
    return "publico" if publico else "general"


def _subsidiario(recintos):
    etiquetas = [e for r in recintos if (e := (r["registro"].get("cte") or {}).get("SI", ""))
                 and not e.startswith("Cualquiera")]
    return (bool(etiquetas) and all(e.startswith(SUBSIDIARIOS) for e in etiquetas)
            and sum(r["util"]["area"] for r in recintos) <= SUBSIDIARIO_MAX)


def zonas(modelo, unidades, altura, cota, con_escalera=()):
    """{id de recinto: Zona}. ``con_escalera``: recintos comunes con una escalera de evacuación."""
    salida = {}
    residencial = any(u["tipo"] == "vivienda" for u in unidades.values())
    for nombre, unidad in unidades.items():
        dentro = [r for r in unidad["recintos"] if r["interior"]]
        garaje = sum(r["util"]["area"] for r in dentro if "garaje" in r["grupos"])
        trasteros = sum(r["util"]["area"] for r in dentro if "trastero" in r["grupos"])
        uso = _uso(dentro) if unidad["tipo"] == "otro" else "general"
        juntos = unidad["tipo"] == "comun" or (unidad["tipo"] == "otro" and residencial and _subsidiario(dentro))
        for r in dentro:
            bajo = r["base"] < cota - 1.0
            zona = Zona(unidad["tipo"], nombre, uso, "", bajo)
            if juntos:
                zona = Zona("comun", "", uso, "", bajo)
            if "garaje" in r["grupos"]:
                local = unidad["tipo"] == "vivienda" or garaje <= GARAJE_LOCAL
                zona = Zona("riesgo", f"garaje de {nombre}", uso, "bajo", bajo) if local else Zona(
                    "aparcamiento", "", uso, "", bajo)
            elif "trastero" in r["grupos"]:
                riesgo = primero((nivel for limite, nivel in TRASTEROS if trasteros <= limite), "el valor queda fuera de la tabla")
                if riesgo:
                    zona = Zona("riesgo", f"trasteros de {nombre}", uso, riesgo, bajo)
            elif r["id"] in con_escalera and altura > PROTEGIDA:
                zona = Zona("escalera", "", uso, "", bajo)
            salida[r["id"]] = zona
    return salida


def exigencia(a, b, altura):
    """Lo que pide el DB-SI a lo que separa las zonas ``a`` y ``b``, o None."""
    if a[:2] == b[:2]:
        return None
    bajo = a.bajo or b.bajo
    sector = max(paredes(z.uso, altura, bajo) for z in (a, b))
    casos = []
    for z in (a, b):
        if z.riesgo:
            minutos, puerta, vestibulo = RIESGO[z.riesgo]
            casos.append(Exigencia(max(minutos, sector), (puerta, 5, vestibulo), f"local de riesgo especial {z.riesgo}"))
        elif z.clase == "aparcamiento":
            casos.append(Exigencia(120, (30, 5, True), "sector de aparcamiento"))
        elif z.clase == "escalera":
            casos.append(Exigencia(120, (60, 5, False), "recinto de escalera protegida"))
        elif z.clase == "otro":
            casos.append(Exigencia(sector, (sector // 2, 5, False), "sectores de incendio distintos"))
    if a.clase == b.clase == "vivienda":
        casos.append(Exigencia(60, (30, 5, False), "separación entre viviendas"))
    return max(casos, key=lambda c: (c.minutos, c.puerta[2], c.puerta[0]), default=None)


class _Cuenta:
    """Agrupa los elementos por tipo, exigencia y resultado, y guarda sus manejadores."""

    def __init__(self, declaradas, manejadores):
        self.declaradas, self.manejadores, self.grupos, self.estados = declaradas, manejadores, {}, []

    def anota(self, registro, ident, letras, minutos, motivo, *, cierre=None, pedido="", falta=""):
        from . import fuego

        clase, _origen = self.declaradas.de(registro)
        pedido = pedido or f"{letras} {minutos}"
        if falta:
            estado = "INCUMPLE"
        else:
            estado = "PENDIENTE" if not clase else (
                "CUMPLE" if fuego.cumple(clase, letras, minutos, cierre) else "INCUMPLE")
        self.estados.append(estado)
        nombre = registro.get("type_name") or registro.get("name") or "Sin tipo"
        clave = (estado, nombre, clase or "sin declarar", pedido, motivo, falta)
        self.grupos.setdefault(clave, []).append(self.manejadores.get(ident, ident))

    def lineas(self):
        salida = []
        for (estado, nombre, clase, pedido, motivo, falta), handles in sorted(self.grupos.items()):
            cuantos = f" ({len(handles)})" if len(handles) > 1 else ""
            salida.append(detalle(f"{nombre}{cuantos}: {clase}; exige {pedido}, {motivo}" + (f". {falta}" if falta else ""),
                                  estado, handles))
        return salida


def _fila(clave, exigencia_, articulo, cuenta, alcance, limite=""):
    faltan = "PENDIENTE" in cuenta.estados
    return fila(clave, "DB-SI", exigencia_, articulo, peor(cuenta.estados) if cuenta.estados else "NO APLICA",
                valor=f"{cuenta.estados.count('CUMPLE')} de {len(cuenta.estados)} cumplen" if cuenta.estados else "",
                limite=limite, detalle=cuenta.lineas(),
                alcance=alcance + (" Declare la clase con FUEGOARQ o en TIPOLOGIAS" if faltan else ""))


def filas(modelo, unidades, altura, cota, tipo_edificio, manejadores, declaradas, con_escalera=()):
    zona = zonas(modelo, unidades, altura, cota, con_escalera)
    pared, puerta, vecina, resistente = (_Cuenta(declaradas, manejadores) for _ in range(4))

    # Un muro que separa varias parejas de zonas responde a la más exigente.
    peores = {}
    for (a, b), muros in PR.contactos(modelo).items():
        pide = exigencia(zona[a], zona[b], altura)
        for ident in muros if pide else ():
            if ident not in peores or pide.minutos > peores[ident].minutos:
                peores[ident] = pide
    for ident, pide in peores.items():
        pared.anota(modelo["muros"][ident], ident, "EI", pide.minutos, pide.motivo)
    pisos = {}
    for abajo, encima, forjado, _area in PR.superpuestos(modelo):
        pide = exigencia(zona[abajo["id"]], zona[encima["id"]], altura)
        if pide is None:
            continue
        clave = forjado["registro"]["id"] if forjado else (abajo["id"], encima["id"])
        if clave not in pisos or pide.minutos > pisos[clave][1].minutos:
            pisos[clave] = (forjado, pide, abajo)
    for forjado, pide, abajo in pisos.values():
        if forjado:
            pared.anota(forjado["registro"], forjado["registro"]["id"], "REI", pide.minutos, pide.motivo)
        else:
            pared.estados.append("PENDIENTE")
            clave = ("PENDIENTE", f"Techo de {abajo['nombre']}", "sin forjado dibujado", f"REI {pide.minutos}",
                     pide.motivo, "")
            pared.grupos.setdefault(clave, []).append(abajo["handle"])

    for hueco in modelo["huecos"]:
        lados = [r for r in hueco["recintos"].values() if r is not None and r["interior"]]
        pide = exigencia(zona[lados[0]["id"]], zona[lados[1]["id"]], altura) if len(lados) == 2 else None
        if pide is None:
            continue
        minutos, cierre, vestibulo = pide.puerta
        if hueco["tipo"] == "door":
            puerta.anota(hueco["registro"], hueco["id"], "EI", minutos, pide.motivo, cierre=cierre,
                         pedido=f"EI2 {minutos}-C{cierre}" + (" en las dos puertas de un vestíbulo" if vestibulo else ""),
                         falta="Necesita vestíbulo de independencia" if vestibulo else "")
        elif hueco["tipo"] == "window":
            puerta.anota(hueco["registro"], hueco["id"], "EI", pide.minutos, pide.motivo)
        else:
            puerta.anota({"name": "Hueco sin puerta"}, hueco["id"], "EI", minutos, pide.motivo,
                         falta="Deja comunicadas las dos zonas")

    from .wall_categories import category

    for ident, muro in modelo["muros"].items():
        if category(muro) == "medianera":
            vecina.anota(muro, ident, "EI", MEDIANERA, "separa de otro edificio")

    _estructura(modelo, zona, altura, cota, tipo_edificio, unidades, resistente, declaradas)
    return [
        _fila("si1_ei", "SI 1 · Muros y forjados que separan", "DB-SI 1, tablas 1.1, 1.2 y 2.2", pared,
              "Entre viviendas, con otros usos, aparcamientos, locales de riesgo especial y escaleras protegidas. "
              "Entre una vivienda y las zonas comunes de su sector no se exige. No reconoce muros dobles con cámara."),
        _fila("si1_puertas", "SI 1 · Puertas entre zonas separadas", "DB-SI 1, tablas 1.2 y 2.2", puerta,
              "Clase EI2 con cierre automático C5. Los vestíbulos de independencia no se deducen del dibujo."),
        _fila("si2_medianeras", "SI 2 · Medianeras", "DB-SI 2, 1", vecina,
              "Muros de categoría medianera.", "EI 120"),
        _fila("si6_estructura", "SI 6 · Resistencia de la estructura", "DB-SI 6, tablas 3.1 y 3.2", resistente,
              "Pilares, forjados y los muros cuya clase lleva R, que se toman por muros de carga. No comprueba vigas, "
              "escaleras ni la estructura de las cubiertas inclinadas."),
    ]


def _estructura(modelo, zona, altura, cota, tipo_edificio, unidades, cuenta, declaradas):
    from . import fuego

    usos = {z.uso for z in zona.values()}
    general = ("unifamiliar" if tipo_edificio == "ViviendaUnifamiliar" else
               "publico" if usos == {"publico"} or (
                   "publico" in usos and not any(u["tipo"] == "vivienda" for u in unidades.values())) else "general")
    hay_otro = any(z.clase != "aparcamiento" for z in zona.values())

    def pide(techo, recinto):
        """R del elemento cuyo extremo superior está en ``techo`` y que sirve a ``recinto``."""
        minutos, motivo = estructura(general, altura, techo <= cota + 0.30), f"altura de evacuación {_num(altura)} m"
        z = zona.get(recinto["id"]) if recinto else None
        if z is not None and z.riesgo:
            minutos, motivo = max(minutos, RIESGO[z.riesgo][0]), f"local de riesgo especial {z.riesgo}"
        elif z is not None and z.clase == "aparcamiento":
            minutos, motivo = APARCAMIENTO["bajo_otro_uso" if hay_otro else "exclusivo"], "aparcamiento"
        return minutos, motivo

    for ident, pilar in modelo["pilares"].items():
        base, alto = float(pilar.get("base", 0.0)), float(pilar["height"])
        minutos, motivo = pide(base + alto, _junto(modelo, pilar["center"], base, alto))
        cuenta.anota(pilar, ident, "R", minutos, motivo)
    for forjado in modelo["forjados"]:
        if forjado["registro"].get("slab_kind") == "solera":
            continue                                          # apoyada en el terreno
        # La R la fija el sector de debajo (nota 1 de la tabla 3.1).
        debajo = [r for r in modelo["recintos"] if r["interior"] and r["id"] in zona
                  and abs(r["base"] + float(r["registro"]["height"]) - forjado["registro"]["base"]) <= 1.0
                  and _pisa(r, forjado)]
        casos = [pide(forjado["arriba"], r) for r in debajo] or [pide(forjado["arriba"], None)]
        cuenta.anota(forjado["registro"], forjado["registro"]["id"], "R", *max(casos))
    for ident, muro in modelo["muros"].items():
        clase = declaradas.de(muro)[0]
        if clase and "R" in fuego.leer(clase)["letras"]:
            cuenta.anota(muro, ident, "R", *pide(float(muro.get("base", 0.0)) + float(muro["height"]), None))


def _pisa(recinto, forjado):
    from .geom import polygon as P

    return P.overlap_area(recinto["sala"]["pieces"], forjado["piezas"]) > 0.05


def _junto(modelo, centro, base, alto):
    """Recinto en el que está el pilar o, si está en un muro, el de riesgo o aparcamiento que tiene al lado."""
    import math

    vecinos = [PR.recinto_en(modelo, centro, base, alto)]
    vecinos += [PR.recinto_en(modelo, (centro[0] + 0.45 * math.cos(a), centro[1] + 0.45 * math.sin(a)), base, alto)
                for a in (k * math.pi / 4 for k in range(8))]
    vecinos = [v for v in vecinos if v is not None]
    return next((v for v in vecinos if v["grupos"] & {"garaje", "trastero"}), vecinos[0] if vecinos else None)
