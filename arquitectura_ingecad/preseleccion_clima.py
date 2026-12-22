# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: preselección de soluciones constructivas multicapa que pueden cumplir el DB-HE en una zona climática.
"""Preselección de elementos constructivos por clima.

Para un tipo de elemento (fachada, cubierta, suelo, terreno, medianera o hueco) y una zona
climática de invierno, recorre las soluciones de las bibliotecas del usuario:

- las composiciones del catálogo del Ministerio (biblioteca térmica, ``BIBLIOTECAHE``). Son
  plantillas con el aislante por definir («AT», «Aquí va el aislante»): se calcula el
  espesor de aislante que necesitan en la zona, en escalones de 1 cm, y se descartan las
  que no tienen hueco para él o necesitan más del máximo (20 cm por omisión);
- las soluciones del catálogo autonómico importado (``CATALOGOEC``), con los materiales
  equivalentes del Ministerio, que prevalece;
- en los huecos, las combinaciones de vidrio y marco del Ministerio, con la fracción de
  marco indicada: ``U_H = (1 − FM)·U_g + FM·U_m`` (DA DB-HE/1).

Cada solución se comprueba con ``higrotermia.comprobar``: U frente a U_lim (DB-HE 1, tabla
3.1.1.a), factor de temperatura superficial fRsi (DA DB-HE/2) y, con el clima de la
provincia del proyecto, las condensaciones intersticiales con su balance anual. Queda:

- **APTA** si cumple las tres;
- **DESCARTADA** si incumple alguna, con el motivo;
- **SIN DATOS** si no se puede calcular (un material sin λ, una capa sin equivalente…).

Es una preselección elemento a elemento: el cumplimiento del edificio lo decide el
coeficiente global K (``HEGLOBAL``) y, en verano, qsol;jul."""
from . import higrotermia as H

ELEMENTOS = (
    ("fachada", "Fachadas"),
    ("cubierta", "Cubiertas"),
    ("suelo", "Suelos sobre el exterior o espacios no habitables"),
    ("terreno", "En contacto con el terreno"),
    ("medianera", "Medianeras y particiones con espacios no habitables"),
    ("hueco", "Huecos: vidrio y marco"),
)
#: Grupos de composiciones del catálogo del Ministerio por elemento.
GRUPOS = {
    "fachada": {"Fachadas"},
    "cubierta": {"Cubiertas"},
    "suelo": {"Suelos", "Partición interior horizontal"},
    "terreno": {"Cerramientos en contacto con el terreno", "Cerramiento en contacto con el terreno"},
    "medianera": {"Medianeras", "Partición interior vertical", "Separación de espacios no habitables"},
}
#: Familias del catálogo autonómico por elemento, y si sus capas van de exterior a interior.
FAMILIAS_IVE = {"fachada": ("FC", True), "cubierta": ("QB", False), "suelo": ("FJ", False),
                "medianera": ("PT", False)}
FRACCION_MARCO = 0.25
#: Marcadores del catálogo del Ministerio donde va el aislante, con espesor nulo: la
#: composición es una plantilla y el aislante se dimensiona aquí.
HUECOS_AISLANTE = {"AT", "Aquí va el aislante"}
#: Aislante por omisión para dimensionar (λ = 0,037 W/mK) y espesor máximo razonable.
AISLANTE = "EPS Poliestireno Expandido [ 0.037 W/[mK]]"
ESPESOR_MAXIMO = 0.20
#: Escalón comercial del aislante (m).
ESCALON = 0.01
APTA, DESCARTADA, SIN_DATOS = "APTA", "DESCARTADA", "SIN DATOS"


def _fila(fuente, nombre, elemento, espesor, capas=None):
    return {"fuente": fuente, "nombre": nombre, "elemento": elemento, "espesor": espesor,
            "capas": capas or [], "U": None, "U_lim": None, "estado": SIN_DATOS, "motivos": []}


def _juzgar(fila, termica, capas, elemento, zona, clima):
    try:
        res = H.comprobar(termica, capas, elemento=elemento, zona=zona, clima=clima)
    except ZeroDivisionError:
        # Una chapa o lámina con μ «infinito» (1e30) impide el cálculo de difusión de vapor:
        # se juzgan la U y el fRsi, y las condensaciones quedan por revisar.
        if clima is None:
            fila["motivos"].append("capa con datos que impiden el cálculo")
            return fila
        _juzgar(fila, termica, capas, elemento, zona, None)
        fila["revisar"] = "condensaciones no calculables: hay una capa estanca al vapor (μ infinito)"
        return fila
    except (KeyError, ValueError) as error:
        fila["motivos"].append(str(error).strip("'\""))
        return fila
    fila.update(U=res["U"], U_lim=res["U_lim"])
    if not res["cumple_U"]:
        fila["motivos"].append(f"U {res['U']:.2f} > {res['U_lim']:.2f} W/m²K".replace(".", ","))
    if not res["cumple_fRsi"]:
        fila["motivos"].append(f"fRsi {res['fRsi']:.2f} < {res['fRsi_min']:.2f}: riesgo de mohos"
                               .replace(".", ","))
    if clima is not None:
        estado, motivo = H.estado_condensaciones(res)
        if estado == "INCUMPLE":
            fila["motivos"].append(motivo)
        elif estado == "REVISAR" and res["cumple_fRsi"]:
            fila["revisar"] = motivo
    else:
        fila["revisar"] = "condensaciones sin evaluar"
    fila["estado"] = DESCARTADA if fila["motivos"] else APTA
    return fila


def _espesor_aislante(termica, capas, indice, aislante, elemento, zona):
    """Espesor de ``aislante`` en la capa ``indice`` para llegar a U_lim, en escalones de 1 cm."""
    import math

    lam = termica["materiales"][aislante]["conductividad"]
    base = list(capas)
    base[indice] = (aislante, 0.0)
    u0 = H.comprobar(termica, base, elemento=elemento, zona=zona)["U"]
    falta = 1.0 / H.u_lim(elemento, zona) - 1.0 / u0
    if falta <= 0:
        return 0.0
    return math.ceil(lam * falta / ESCALON - 1e-9) * ESCALON


def _ministerio(termica, elemento, zona, clima, aislante, espesor_maximo):
    for nombre, comp in sorted(termica.get("composiciones", {}).items()):
        if comp.get("grupo") not in GRUPOS[elemento]:
            continue
        # Una capa de espesor nulo que no está en la biblioteca («Aquí va el aislamiento
        # acústico») es opcional: no cuenta.
        capas = [(m, float(e)) for m, e in comp["capas"]
                 if float(e) > 0 or m in termica["materiales"]]
        huecos = [i for i, (m, _e) in enumerate(capas) if m in HUECOS_AISLANTE]
        fila = _fila("Ministerio", nombre, elemento, None, capas)
        if huecos:
            try:
                espesor = _espesor_aislante(termica, capas, huecos[0], aislante, elemento, zona)
            except (KeyError, ValueError, ZeroDivisionError) as error:
                fila["motivos"].append(str(error).strip("'\""))
                yield fila
                continue
            capas = [(aislante, espesor) if i == huecos[0] else
                     ((m, e) if m not in HUECOS_AISLANTE else None) for i, (m, e) in enumerate(capas)]
            capas = [c for c in capas if c is not None]
            fila.update(capas=capas, aislante=aislante, espesor_aislante=espesor)
            if espesor > espesor_maximo + 1e-9:
                fila["motivos"].append(f"necesita {espesor * 100:.0f} cm de aislante, más de "
                                       f"{espesor_maximo * 100:.0f} cm")
        if any(e == 0 and m not in HUECOS_AISLANTE and termica["materiales"].get(m, {}).get("tipo") != "RESISTANCE"
               for m, e in capas):
            fila["sin_espesor"] = True
        fila["espesor"] = sum(e for _m, e in capas)
        if fila["motivos"]:
            fila["estado"] = DESCARTADA
            yield fila
            continue
        _juzgar(fila, termica, capas, elemento, zona, clima)
        if fila.get("sin_espesor"):
            fila["revisar"] = "; ".join(x for x in (fila.get("revisar"), "hay capas sin espesor en el catálogo: "
                                                   "se han contado como nulas, del lado de la seguridad") if x)
        if not huecos and fila["estado"] == DESCARTADA and any(m.startswith("U ") for m in fila["motivos"]):
            fila["motivos"].append("no tiene capa de aislante")
        yield fila


def _autonomico(catalogo, termica, elemento, zona, clima):
    from .catalogo_constructivo import contrastar, material_termico

    if not catalogo or elemento not in FAMILIAS_IVE:
        return
    familia, ordenada = FAMILIAS_IVE[elemento]
    # Copia de trabajo: los materiales sin equivalente en el Ministerio se evalúan con los
    # datos del propio catálogo, como hace CATALOGOEC al crear un tipo. No se guarda nada.
    termica = {**termica, "materiales": dict(termica["materiales"])}
    for codigo, sol in sorted(catalogo.get("soluciones", {}).items()):
        if sol.get("familia") != familia:
            continue
        fila = _fila("Catálogo autonómico", codigo, elemento, sol.get("espesor"))
        fila["denominacion"] = sol.get("denominacion", "")
        contraste = contrastar(sol, termica)
        capas, propios = [], []
        for c, capa in zip(contraste["capas"], sol["capas"]):
            nombre = c.get("ministerio") or (c.get("interpolado") or {}).get("nombre")
            if nombre is None:
                datos = material_termico(capa)
                if datos is None:
                    fila["motivos"].append(f"«{c['material']}» sin equivalente en el Ministerio ni λ en el catálogo")
                else:
                    nombre = c["material"]
                    termica["materiales"].setdefault(nombre, datos)
                    propios.append(nombre)
            capas.append((nombre, float(c["espesor"])))
        if propios:
            fila["propios"] = sorted(set(propios))
        if fila["motivos"]:
            yield _con_u_declarada(fila, sol, elemento, zona)
            continue
        fila["capas"] = capas
        # Las condensaciones solo con el orden de capas confirmado (exterior → interior).
        _juzgar(fila, termica, capas, elemento, zona, clima if ordenada else None)
        if fila.get("propios"):
            nota = "sin equivalente en el Ministerio, con datos del catálogo: " + ", ".join(fila["propios"])
            fila["revisar"] = "; ".join(x for x in (fila.get("revisar"), nota) if x)
        yield fila


def _con_u_declarada(fila, sol, elemento, zona):
    """Sin datos para recalcularla (p. ej. fábricas con «ResistenciaTermica = T»), se juzga
    con la U que declara el propio catálogo, que se calculó con su proyecto y parámetros."""
    u = (sol.get("comunes") or {}).get("ThermalTransmitance")
    if not isinstance(u, (int, float)) or u <= 0:
        return fila
    limite = H.u_lim(elemento, zona)
    frsi = 1.0 - 0.25 * u
    faltan = "; ".join(fila["motivos"])
    fila.update(U=u, U_lim=limite, motivos=[], capas=[])
    if u > limite + 1e-12:
        fila["motivos"].append(f"U {u:.2f} > {limite:.2f} W/m²K (declarada por el catálogo)".replace(".", ","))
    if frsi < H.FRSI_MIN[zona]:
        fila["motivos"].append(f"fRsi {frsi:.2f} < {H.FRSI_MIN[zona]:.2f}: riesgo de mohos".replace(".", ","))
    fila["estado"] = DESCARTADA if fila["motivos"] else APTA
    fila["revisar"] = ("U declarada por el catálogo, no recalculada con el Ministerio; condensaciones sin "
                       "evaluar. Falta: " + faltan)
    return fila


def _huecos(termica, zona, fraccion_marco):
    limite = H.u_lim("hueco", zona)
    for marco, datos_marco in sorted(termica.get("marcos", {}).items()):
        um = datos_marco.get("u")
        for vidrio, datos_vidrio in sorted(termica.get("vidrios", {}).items()):
            ug = datos_vidrio.get("u")
            fila = _fila("Ministerio", f"{vidrio} + {marco}", "hueco", None)
            fila.update(vidrio=vidrio, marco=marco, g=datos_vidrio.get("g"))
            if ug is None or um is None:
                fila["motivos"].append("vidrio o marco sin U")
                yield fila
                continue
            u = (1.0 - fraccion_marco) * ug + fraccion_marco * um
            fila.update(U=u, U_lim=limite)
            if u > limite + 1e-12:
                fila["motivos"].append(f"U {u:.2f} > {limite:.2f} W/m²K".replace(".", ","))
            fila["estado"] = DESCARTADA if fila["motivos"] else APTA
            yield fila


def preseleccionar(elemento, zona, termica, catalogo=None, clima=None, *, fraccion_marco=FRACCION_MARCO,
                   aislante=AISLANTE, espesor_maximo=ESPESOR_MAXIMO):
    """Filas de todas las soluciones del elemento, las aptas primero y, entre ellas, las más
    delgadas (en los huecos, las de menor U)."""
    if elemento not in dict(ELEMENTOS):
        raise ValueError("Elemento no válido: " + ", ".join(k for k, _r in ELEMENTOS))
    if zona not in H.ZONAS:
        raise ValueError("Zona de invierno no válida: alfa, A, B, C, D o E")
    if not termica:
        raise ValueError("No hay biblioteca térmica: impórtela con BIBLIOTECAHE descargar o importar")
    if elemento == "hueco":
        if not 0 <= fraccion_marco <= 1:
            raise ValueError("La fracción de marco va de 0 a 1")
        filas = list(_huecos(termica, zona, fraccion_marco))
    else:
        if aislante not in termica["materiales"] or not termica["materiales"][aislante].get("conductividad"):
            raise ValueError(f"El aislante «{aislante}» no está en la biblioteca térmica con su λ")
        filas = [*_ministerio(termica, elemento, zona, clima, aislante, espesor_maximo),
                 *_autonomico(catalogo, termica, elemento, zona, clima)]
    orden = {APTA: 0, DESCARTADA: 1, SIN_DATOS: 2}

    def clave(f):
        grosor = f["espesor"] if f["espesor"] is not None else 0.0
        u = f["U"] if f["U"] is not None else 99.0
        return (orden[f["estado"]], u if elemento == "hueco" else grosor, u, f["nombre"])
    return sorted(filas, key=clave)


def recuento(filas):
    return {e: sum(f["estado"] == e for f in filas) for e in (APTA, DESCARTADA, SIN_DATOS)}


def linea(fila):
    """Una línea legible de una fila."""
    u = "" if fila["U"] is None else f"U {fila['U']:.2f}".replace(".", ",")
    grosor = "" if not fila["espesor"] else f"{fila['espesor'] * 100:.1f} cm".replace(".", ",")
    datos = ", ".join(x for x in (u, grosor) if x)
    if fila.get("espesor_aislante"):
        datos += f", con {fila['espesor_aislante'] * 100:.0f} cm de aislante".replace(".", ",")
    texto = f"{fila['estado']:<10} {fila['nombre']}" + (f" ({datos})" if datos else "")
    if fila["motivos"]:
        texto += ": " + "; ".join(fila["motivos"])
    elif fila.get("revisar"):
        texto += " — " + fila["revisar"]
    return texto


def tipo_de_muro(fila):
    """Tipo de muro del plugin desde una composición de fachada, medianera o terreno del
    Ministerio (capas de exterior a interior)."""
    categoria = {"fachada": "fachada", "medianera": "medianera", "terreno": "sotano"}.get(fila["elemento"])
    if categoria is None or fila["fuente"] != "Ministerio" or not fila["capas"]:
        raise ValueError("Solo las fachadas, medianeras y muros en contacto con el terreno del "
                         "Ministerio se convierten aquí en tipo de muro")
    from .parameters_arq import normalise_type

    return normalise_type({"name": fila["nombre"], "layers": [[e, m] for m, e in fila["capas"]],
                           "wall_category": categoria, "orden_capas": "exterior-interior",
                           "catalogo": {"codigo": fila["nombre"], "fuente": "Catálogo del Ministerio (HULC)"}})
