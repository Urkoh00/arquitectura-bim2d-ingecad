# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: biblioteca de tipologías del proyecto (muros, huecos, pilares, forjados, cubiertas) y de usuario.
"""Tipologías: definir una vez, modelar con ellas y llevarlas al siguiente proyecto.

Cada familia guarda sus tipologías en los parámetros del dibujo, en la clave
que ya usaba (``wall_types``, ``opening_types``) o en una nueva
(``column_types``, ``slab_types``, ``roof_types``). Una tipología tiene un
``id`` estable; el elemento la señala con ``tipologia`` (su id) o, si no lo
tiene, por su ``type_name`` igual al nombre de la tipología. Los valores siguen
copiados en el elemento: la geometría no depende de la biblioteca y el
contrato ``.arqbim`` no cambia.

Estados de un elemento frente a su tipología:

- ``vinculado``: sus campos coinciden con la tipología;
- ``modificado``: la señala pero algún campo difiere (se listan);
- ``huerfano``: señala una tipología que ya no existe;
- ``sin``: no tiene tipología.

``cambios_propagar`` prepara las órdenes de edición que llevan una tipología a
todos sus elementos; quien llama las aplica en un solo Deshacer junto con los
parámetros. La biblioteca de usuario es un JSON fuera del dibujo
(``ruta_biblioteca``) para reutilizar tipologías entre proyectos.

Sin dependencias de Qt.
"""
import json
import math
import os
import unicodedata
import uuid
from copy import deepcopy
from pathlib import Path

from .fijos import CLAVES as CLAVES_FIJOS
from .sombras_fijas import CLAVES as CLAVES_SOMBRAS
from .doble import CLAVES as CLAVES_DOBLE
from .protecciones import CLAVES as CLAVES_PROTECCION

FORMATO = "arquitectura-tipologias"
VERSION = 1
TOLERANCIA_CAMPO = 1e-6

#: familia: (título, clave en los parámetros, kind del elemento)
FAMILIAS = {
    "muro": ("Muros", "wall_types", "wall"),
    "hueco": ("Puertas y ventanas", "opening_types", "opening"),
    "pilar": ("Pilares", "column_types", "column"),
    "forjado": ("Forjados y soleras", "slab_types", "slab"),
    "cubierta": ("Cubiertas", "roof_types", "roof"),
}
FAMILIA_DE_KIND = {kind: familia for familia, (_t, _c, kind) in FAMILIAS.items()}

FORMAS_PILAR = (("Rectangular", "rect"), ("Circular", "circ"), ("Hexagonal", "hex"), ("Octogonal", "oct"))
TIPOS_HUECO = (("Puerta", "door"), ("Ventana", "window"), ("Hueco libre", "gap"))
NOMBRE_HUECO = {valor: titulo for titulo, valor in TIPOS_HUECO}

#: Campos que la tipología impone al elemento, además de ``type_name``.
CAMPOS_PILAR = ("shape", "width", "depth", "radius", "material", "cover", "cover_type",
                "cover_material", "insulation_mode", "insulation_thickness", "insulation_material")
CAMPOS_HUECO = ("width", "height", "sill", "operation", "leaves", "frame_width", "frame_depth",
                "frame_material", "leaf_material", "glass_material", "leaf_thickness", "sill_kind",
                "sill_material", "tapajuntas_ancho", "tapajuntas_espesor", "tapajuntas_caras",
                "tapajuntas_umbral", "handle_material", "he_uh", "he_clase_aire",
                "he_fraccion_vidrio", "he_g_vidrio", "he_proteccion", "he_g_protegido", "he_referencia") + CLAVES_PROTECCION + CLAVES_FIJOS + CLAVES_SOMBRAS + CLAVES_DOBLE


def _plano(texto):
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(texto.casefold().split())


def ident_por_nombre(familia, nombre):
    """Id determinista de una tipología sin id guardado (tipos anteriores a 1.49.04)."""
    return uuid.uuid5(uuid.NAMESPACE_URL, f"arquitectura:tipologia:{familia}:{_plano(nombre)}").hex


def _numero(valor, nombre, *, positivo=False, minimo=None):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f"{nombre}: número finito")
    if positivo and valor <= 0:
        raise ValueError(f"{nombre}: debe ser positivo")
    if minimo is not None and valor < minimo:
        raise ValueError(f"{nombre}: mínimo {minimo:g}")
    return float(valor)


def _capas(capas, nombre):
    """[[espesor, material], ...] validadas; [] si no hay."""
    if capas in (None, []):
        return []
    if not isinstance(capas, list):
        raise ValueError(f"{nombre}: lista de capas")
    salida = []
    for capa in capas:
        if isinstance(capa, dict):
            capa = [capa.get("thickness"), capa.get("material")]
        if not isinstance(capa, (list, tuple)) or len(capa) != 2:
            raise ValueError(f"{nombre}: cada capa es espesor y material")
        espesor = _numero(capa[0], f"{nombre}: espesor de capa", positivo=True)
        material = str(capa[1] or "").strip()
        if not material:
            raise ValueError(f"{nombre}: capa sin material")
        salida.append([espesor, material])
    return salida


def normalizar(familia, tipo):
    """Tipología validada con su id; ValueError con el motivo."""
    if familia not in FAMILIAS:
        raise ValueError(f"Familia de tipologías desconocida: {familia}")
    if not isinstance(tipo, dict):
        raise ValueError("Tipología: diccionario")
    nombre = str(tipo.get("name", "")).strip()
    if not nombre:
        raise ValueError(f"{FAMILIAS[familia][0]}: tipología sin nombre")
    if familia == "muro":
        from .parameters_arq import normalise_type

        salida = normalise_type(tipo)
        if not salida["layers"]:
            raise ValueError(f"Muro «{nombre}»: indique al menos una capa")
    elif familia == "hueco":
        if tipo.get("type") not in [v for _t, v in TIPOS_HUECO]:
            raise ValueError(f"Hueco «{nombre}»: puerta, ventana o hueco libre")
        valores = deepcopy(tipo.get("values") or {})
        if not isinstance(valores, dict):
            raise ValueError(f"Hueco «{nombre}»: valores")
        for clave in ("width", "height"):
            if clave in valores:
                _numero(valores[clave], f"Hueco «{nombre}»: {clave}", positivo=True)
        from .he_huecos import validar

        validar(valores)
        salida = {"name": nombre, "type": tipo["type"], "values": valores,
                  "cabinet": bool(tipo.get("cabinet"))}
        if tipo.get("clase_vidrio"):
            from .seguridad_sua import leer_vidrio

            salida["clase_vidrio"] = leer_vidrio(tipo["clase_vidrio"])
        if tipo.get("derivado"):
            salida["derivado"] = True
    elif familia == "pilar":
        salida = {"name": nombre}
        forma = tipo.get("shape", "rect")
        if forma not in [v for _t, v in FORMAS_PILAR]:
            raise ValueError(f"Pilar «{nombre}»: forma no válida")
        salida["shape"] = forma
        for clave in ("width", "depth", "radius"):
            salida[clave] = _numero(tipo.get(clave, 0.30 if clave != "radius" else 0.15),
                                    f"Pilar «{nombre}»: {clave}", positivo=True)
        salida["material"] = str(tipo.get("material") or "Hormigón armado")
        from .recubrimientos_pilar import normalizar as recubrimiento

        datos = recubrimiento({k: tipo[k] for k in CAMPOS_PILAR if k in tipo})
        salida.update({k: datos[k] for k in CAMPOS_PILAR if k in datos and k not in salida})
    elif familia == "forjado":
        from .slabs import KINDS

        clase = tipo.get("slab_kind", "forjado")
        if clase not in KINDS:
            raise ValueError(f"Forjado «{nombre}»: clase no válida")
        capas = _capas(tipo.get("layers"), f"Forjado «{nombre}»")
        espesor = math.fsum(e for e, _m in capas) if capas else _numero(
            tipo.get("thickness"), f"Forjado «{nombre}»: espesor", positivo=True)
        salida = {"name": nombre, "slab_kind": clase, "thickness": espesor, "layers": capas,
                  "material": str(tipo.get("material") or (max(capas)[1] if capas else "Sin definir"))}
    else:
        capas = _capas(tipo.get("layers"), f"Cubierta «{nombre}»")
        espesor = math.fsum(e for e, _m in capas) if capas else _numero(
            tipo.get("thickness"), f"Cubierta «{nombre}»: espesor", positivo=True)
        salida = {"name": nombre, "thickness": espesor, "layers": capas,
                  "material": str(tipo.get("material") or (max(capas)[1] if capas else "Sin definir"))}
    ident = tipo.get("id") or ident_por_nombre(familia, nombre)
    if not isinstance(ident, str) or not ident.strip():
        raise ValueError(f"Tipología «{nombre}»: identificador no válido")
    salida["id"] = ident
    descripcion = tipo.get("descripcion", "")
    if not isinstance(descripcion, str):
        raise ValueError(f"Tipología «{nombre}»: descripción de texto")
    if descripcion:
        salida["descripcion"] = descripcion
    for clave in ("catalogo", "orden_capas"):
        if clave in tipo and clave not in salida:
            salida[clave] = deepcopy(tipo[clave])
    from .acustica import normalizar as acustica

    datos = acustica(familia, tipo.get("acustica"), nombre)   # DB-HR (v1.49.65): se lee de la tipología
    if datos:
        salida["acustica"] = datos
    else:
        salida.pop("acustica", None)
    if tipo.get("resistencia_fuego") and familia != "cubierta":
        from .fuego import normalizar as clase_fuego

        # No se copia al elemento: se lee de su tipología (fuego.Declaradas).
        salida["resistencia_fuego"] = clase_fuego(tipo["resistencia_fuego"], FAMILIAS[familia][2])
    return salida


def validar_familia(familia, tipos):
    """Lista normalizada; nombres e ids únicos dentro de la familia."""
    if not isinstance(tipos, list):
        raise ValueError(f"{FAMILIAS[familia][0]}: lista de tipologías")
    salida, nombres, ids = [], set(), set()
    for tipo in tipos:
        normal = normalizar(familia, tipo)
        clave = _plano(normal["name"])
        if clave in nombres:
            raise ValueError(f"{FAMILIAS[familia][0]}: tipología repetida «{normal['name']}»")
        if normal["id"] in ids:
            raise ValueError(f"{FAMILIAS[familia][0]}: identificador repetido en «{normal['name']}»")
        nombres.add(clave)
        ids.add(normal["id"])
        salida.append(normal)
    return salida


def lista(valores, familia):
    """Tipologías de la familia, con id (los tipos anteriores lo toman de su nombre)."""
    return [{**t, "id": t.get("id") or ident_por_nombre(familia, t.get("name", ""))}
            for t in valores.get(FAMILIAS[familia][1]) or []]


def valores_de(familia, tipo):
    """Campos del elemento que fija la tipología (incluidos type_name y tipologia)."""
    comunes = {"type_name": tipo["name"], "tipologia": tipo["id"]}
    if familia == "muro":
        datos = {"thickness": tipo["thickness"], "layers": deepcopy(tipo["layers"]),
                 "wall_category": tipo["wall_category"], "material": tipo["material"]}
        if "orden_capas" in tipo:
            datos["orden_capas"] = tipo["orden_capas"]
    elif familia == "hueco":
        datos = {"type": tipo["type"], **{k: deepcopy(v) for k, v in tipo["values"].items() if k in CAMPOS_HUECO}}
    elif familia == "pilar":
        datos = {k: tipo[k] for k in CAMPOS_PILAR if k in tipo}
    else:
        datos = {"thickness": tipo["thickness"], "material": tipo["material"], "layers": deepcopy(tipo["layers"])}
        if familia == "forjado":
            datos["slab_kind"] = tipo["slab_kind"]
    return {**datos, **comunes}


def _valor_elemento(familia, registro, clave):
    valor = registro.get(clave)
    if clave == "proteccion":
        return valor or "ninguna"
    if familia == "cubierta" and clave == "thickness" and isinstance(valor, dict):
        return valor.get("value")
    if familia == "cubierta" and clave == "layers":
        return [[c["thickness"], c["material"]] for c in valor or []]
    if familia == "forjado" and clave == "layers":
        return valor or []
    return valor


def _iguales(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b or a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= TOLERANCIA_CAMPO
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_iguales(x, y) for x, y in zip(a, b))
    return a == b


def tipologia_de(valores, familia, registro):
    """(tipología o None, estado) del elemento según su id o su nombre de tipo."""
    ident = registro.get("tipologia")
    tipos = lista(valores, familia)
    if ident:
        tipo = next((t for t in tipos if t.get("id") == ident), None)
        return (tipo, None) if tipo else (None, "huerfano")
    nombre = registro.get("type_name")
    if nombre:
        tipo = next((t for t in tipos if _plano(t["name"]) == _plano(nombre)), None)
        if tipo is not None:
            return tipo, None
    return None, "sin"


def estado(valores, familia, registro):
    """{'estado', 'tipologia', 'diferencias'} de un elemento."""
    tipo, motivo = tipologia_de(valores, familia, registro)
    if tipo is None:
        return {"estado": motivo, "tipologia": None, "diferencias": []}
    esperados = valores_de(familia, tipo)
    diferencias = [clave for clave, valor in esperados.items()
                   if clave != "tipologia" and not _iguales(_valor_elemento(familia, registro, clave), valor)]
    return {"estado": "modificado" if diferencias else "vinculado", "tipologia": tipo,
            "diferencias": diferencias}


def elementos(dibujo, familia=None):
    """[(familia, entidad, registro)] de los elementos BIM con familia de tipologías."""
    from .architectural import metadata

    salida = []
    for entidad in dibujo.modelspace():
        registro = metadata(entidad) or {}
        fam = FAMILIA_DE_KIND.get(registro.get("kind"))
        if fam is None or (familia and fam != familia) or not registro.get("id"):
            continue
        if fam == "hueco" and registro.get("cabinet"):
            continue
        salida.append((fam, entidad, registro))
    return salida


def recuento(valores, dibujo):
    """{(familia, id): {'vinculado': n, 'modificado': n}} y huérfanos por familia."""
    cuenta, huerfanos = {}, {}
    for familia, _entidad, registro in elementos(dibujo):
        info = estado(valores, familia, registro)
        if info["estado"] == "huerfano":
            huerfanos[familia] = huerfanos.get(familia, 0) + 1
        elif info["tipologia"] is not None:
            celda = cuenta.setdefault((familia, info["tipologia"]["id"]), {"vinculado": 0, "modificado": 0})
            celda[info["estado"]] += 1
    return cuenta, huerfanos


def cambio_elemento(familia, entidad, tipo):
    """Orden de edición (con Deshacer) que aplica la tipología a un elemento."""
    datos = valores_de(familia, tipo)
    if familia == "muro":
        from .architectural_v10 import edit_wall

        return edit_wall(entidad, **datos)
    if familia == "hueco":
        from .architectural_v10 import edit_opening

        return edit_opening(entidad, **datos)
    if familia == "pilar":
        from .columns import EditColumnCommand

        return EditColumnCommand(entidad, datos)
    if familia == "forjado":
        from .slabs import EditSlab, read

        registro = read(entidad)
        # La cara superior queda en su sitio: cambia la cara inferior.
        superior = float(registro["base"]) + float(registro["thickness"])
        registro.update(datos)
        registro["base"] = superior - float(datos["thickness"])
        return EditSlab(entidad, registro)
    from .cubiertas_cad import editar, leer

    return editar(entidad, modelo_cubierta(leer(entidad), datos))


def modelo_cubierta(modelo, datos):
    """Fuente de cubierta con el espesor, los estratos y el material de la tipología."""
    modelo = deepcopy(modelo)
    modelo["thickness"] = {**modelo["thickness"], "value": datos["thickness"]}
    # Cada estrato lleva identidad propia: se heredan las de los estratos anteriores por posición.
    anteriores = [c.get("id") for c in modelo.get("layers") or []]
    modelo["layers"] = [
        {"id": anteriores[i] if i < len(anteriores) and anteriores[i] else uuid.uuid4().hex,
         "thickness": e, "material": m}
        for i, (e, m) in enumerate(datos["layers"])]
    for clave in ("material", "type_name", "tipologia"):
        modelo[clave] = datos[clave]
    return modelo


def cambios_propagar(valores, dibujo, familia, tipo, *, solo_vinculados=False):
    """(órdenes, avisos) para llevar ``tipo`` a sus elementos.

    ``valores`` son los parámetros con la definición ANTERIOR de la tipología:
    frente a ella se decide qué elementos estaban vinculados y cuáles se
    retocaron a mano. Con ``solo_vinculados`` no toca los modificados. Un elemento que no
    admite la tipología (p. ej. un hueco que no cabe en el muro) queda igual y
    se informa: el resto se actualiza.
    """
    ordenes, avisos = [], []
    for fam, entidad, registro in elementos(dibujo, familia):
        info = estado(valores, fam, registro)
        if info["tipologia"] is None or info["tipologia"]["id"] != tipo["id"]:
            continue
        if solo_vinculados and info["estado"] == "modificado":
            continue
        try:
            ordenes.append(cambio_elemento(fam, entidad, tipo))
        except ValueError as error:
            avisos.append(f"{registro.get('name') or registro['id'][:6]}: {error}")
    return ordenes, avisos


def desde_elemento(familia, registro, nombre):
    """Tipología nueva con los valores de un elemento del dibujo."""
    if familia == "muro":
        tipo = {"name": nombre, "layers": registro.get("layers") or [[registro["thickness"], registro.get("material") or "Sin definir"]],
                "wall_category": registro.get("wall_category", "fachada")}
        if registro.get("orden_capas"):
            tipo["orden_capas"] = registro["orden_capas"]
    elif familia == "hueco":
        tipo = {"name": nombre, "type": registro["type"],
                "values": {"proteccion": "ninguna", **{k: deepcopy(registro[k]) for k in CAMPOS_HUECO if k in registro}}}
    elif familia == "pilar":
        tipo = {"name": nombre, **{k: registro[k] for k in CAMPOS_PILAR if k in registro}}
    elif familia == "forjado":
        tipo = {"name": nombre, "slab_kind": registro.get("slab_kind", "forjado"),
                "thickness": registro["thickness"], "material": registro.get("material"),
                "layers": registro.get("layers") or []}
    else:
        tipo = {"name": nombre, "thickness": _valor_elemento("cubierta", registro, "thickness"),
                "material": registro.get("material"),
                "layers": _valor_elemento("cubierta", registro, "layers")}
    tipo["id"] = uuid.uuid4().hex
    return normalizar(familia, tipo)


def resumen(familia, tipo):
    """Una línea con lo esencial de la tipología."""
    return _resumen(familia, tipo) + (f" · {tipo['resistencia_fuego']}" if tipo.get("resistencia_fuego") else "")


def _resumen(familia, tipo):
    def m(valor):
        return f"{valor:.3f}".rstrip("0").rstrip(".").replace(".", ",")

    def capas(n):
        return f"{n} capa" if n == 1 else f"{n} capas"

    if familia == "muro":
        return f"{m(tipo['thickness'])} m · {tipo['wall_category']} · {capas(len(tipo['layers']))}"
    if familia == "hueco":
        v = tipo["values"]
        medidas = f"{m(v['width'])} × {m(v['height'])} m" if "width" in v and "height" in v else "medidas libres"
        uh = f" · Uh {m(v['he_uh'])}" if v.get("he_uh") is not None else ""
        return f"{NOMBRE_HUECO[tipo['type']]} · {medidas}{uh}"
    if familia == "pilar":
        if tipo["shape"] == "circ":
            return f"Circular Ø {m(2 * tipo['radius'])} m · {tipo['material']}"
        return f"{m(tipo['width'])} × {m(tipo['depth'])} m · {tipo['material']}"
    estratos = f" · {capas(len(tipo['layers']))}" if tipo["layers"] else ""
    clase = f" · {tipo['slab_kind']}" if familia == "forjado" else ""
    return f"{m(tipo['thickness'])} m{clase} · {tipo['material']}{estratos}"


# --- Biblioteca de usuario (entre proyectos) ---------------------------------

def ruta_biblioteca():
    """JSON de tipologías del usuario: ``ARQ_BIBLIOTECA_TIPOLOGIAS`` o la carpeta de configuración."""
    propia = os.environ.get("ARQ_BIBLIOTECA_TIPOLOGIAS")
    if propia:
        return Path(propia).expanduser()
    from .carpetas_usuario import configuracion
    return configuracion() / "tipologias.json"


#: Tope del fichero de la biblioteca de tipologías (las del usuario ocupan KiB).
MAXIMO_BIBLIOTECA = 16 * 1024 * 1024


def leer_biblioteca(ruta=None):
    """{familia: [tipologías]} del fichero; {} si no existe."""
    ruta = Path(ruta) if ruta else ruta_biblioteca()
    if not ruta.is_file():
        return {}
    from .lectura_acotada import leer_json

    try:
        datos = leer_json(ruta, MAXIMO_BIBLIOTECA, f"«{ruta.name}»")
    except json.JSONDecodeError as error:
        raise ValueError(f"{ruta}: JSON no válido ({error})") from error
    if not isinstance(datos, dict) or datos.get("formato") != FORMATO:
        raise ValueError(f"{ruta}: no es una biblioteca de tipologías del plugin")
    familias = datos.get("familias") or {}
    return {f: validar_familia(f, familias.get(f, [])) for f in FAMILIAS if familias.get(f)}


def escribir_biblioteca(familias, ruta=None):
    from .escritura import abrir_atomico

    ruta = Path(ruta) if ruta else ruta_biblioteca()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    datos = {"formato": FORMATO, "version": VERSION,
             "familias": {f: validar_familia(f, familias.get(f, [])) for f in FAMILIAS if familias.get(f)}}
    with abrir_atomico(ruta, modo_json=True) as fichero:
        json.dump(datos, fichero, ensure_ascii=False, indent=1)
    return ruta


def combinar(destino, origen, *, sustituir=False):
    """Añade a ``destino`` ({familia: lista}) las tipologías de ``origen``.

    Por nombre: una tipología con el mismo nombre se conserva (o se sustituye
    con ``sustituir``, manteniendo el id del destino para no romper vínculos).
    Devuelve (resultado, {'añadidas': n, 'sustituidas': n, 'conservadas': [nombres]}).
    """
    resultado = {f: deepcopy(destino.get(f) or []) for f in FAMILIAS}
    informe = {"añadidas": 0, "sustituidas": 0, "conservadas": []}
    for familia in FAMILIAS:
        actuales = resultado[familia]
        ids = {t.get("id") for t in actuales}
        for tipo in origen.get(familia) or []:
            indice = next((i for i, t in enumerate(actuales) if _plano(t["name"]) == _plano(tipo["name"])), None)
            if indice is None:
                nuevo = deepcopy(tipo)
                if nuevo.get("id") in ids:
                    nuevo["id"] = uuid.uuid4().hex
                actuales.append(nuevo)
                ids.add(nuevo["id"])
                informe["añadidas"] += 1
            elif sustituir:
                actuales[indice] = {**deepcopy(tipo), "id": actuales[indice].get("id") or tipo.get("id")}
                informe["sustituidas"] += 1
            else:
                informe["conservadas"].append(f"{FAMILIAS[familia][0]}: {tipo['name']}")
        resultado[familia] = validar_familia(familia, actuales)
    return resultado, informe


def de_proyecto(valores):
    """{familia: lista normalizada} de las tipologías guardadas en los parámetros del dibujo."""
    return {f: validar_familia(f, lista(valores, f)) for f in FAMILIAS}


def a_proyecto(valores, familias):
    """Copia de ``valores`` con las tipologías de ``familias`` (validadas)."""
    nuevo = deepcopy(valores)
    for familia, (_titulo, clave, _kind) in FAMILIAS.items():
        if familia in familias:
            nuevo[clave] = validar_familia(familia, familias[familia])
    return nuevo
