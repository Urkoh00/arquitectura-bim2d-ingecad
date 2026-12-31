# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: BIBLIOTECAHE: importa el catálogo de materiales, composiciones,
#   vidrios, marcos y huecos de la Herramienta Unificada (fichero .bdc) a una
#   biblioteca térmica del usuario y calcula la U de una composición.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Biblioteca térmica del usuario, importada del catálogo oficial.

El plugin **no distribuye** el catálogo de la Herramienta Unificada
LIDER-CALENER (``BDCatalogo.bdc``): es un dato del Ministerio. Cada usuario lo
importa desde su propia instalación, o desde el fichero que indique, como
hacen otros programas de cálculo. Se aceptan:

- el ``.bdc`` de la instalación (texto BDL en ISO-8859-1 o UTF-8);
- el ``.bdc.utf8.gz`` que publica el IETcc-CSIC;
- un ``.zip`` que contenga uno de los anteriores.

La biblioteca se guarda en un JSON en la carpeta de configuración del
usuario, nunca en el repositorio ni en el dibujo, y se reutiliza en todos los
proyectos. Su estructura sigue la del modelo de envolvente del IETcc
(materiales, composiciones de opacos, vidrios, marcos y huecos), para que el
futuro exportador de envolvente la use sin traducciones.

Bloques BDL que se leen: ``MATERIAL`` (PROPERTIES o RESISTANCE), ``LAYERS``,
``GLASS-TYPE``, ``NAME-FRAME`` y ``GAP``. El factor solar del vidrio es
``SHADING-COEF × 0,86``, el mismo criterio que el intérprete del IETcc.

``u_opaco`` calcula la transmitancia de una composición por capas con las
resistencias superficiales del DA DB-HE/1 (tabla 1). No sustituye a los
programas reconocidos: sirve para tantear tipos de muro durante el dibujo.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import unicodedata
import zipfile
from pathlib import Path

FORMATO = "arquitectura-biblioteca-termica"
VERSION = 1
#: factor del IETcc para pasar de SHADING-COEF a g⊥ (vidrio de referencia)
FACTOR_G = 0.86
#: resistencias superficiales (Rsi, Rse) en m²K/W, DA DB-HE/1, tabla 1
RESISTENCIAS_SUPERFICIALES = {
    "vertical": (0.13, 0.04),
    "ascendente": (0.10, 0.04),    # cubiertas y techos (flujo hacia arriba)
    "descendente": (0.17, 0.04),   # suelos sobre el exterior (flujo hacia abajo)
}
#: Copia pública del catálogo de la Herramienta Unificada que mantiene el IETcc-CSIC en el
#: repositorio de su conversor a EnvolventeCTE (licencia MIT del programa; el catálogo es
#: del Ministerio). ``BIBLIOTECAHE descargar`` la trae al ordenador del usuario; el plugin
#: no la distribuye.
#: La descarga va a un commit fijo, no a la rama ``master``: quien cambiase la rama no
#: alteraría en silencio el catálogo con el que se calculan U, condensaciones y DB-HE.
#: Es el último commit que modificó el fichero (17-09-2020), comprobado el 23-12-2026
#: en el que entonces era el último de la rama (73c9cb3).
COMMIT_DESCARGA = "b836b1e1fe33834562115569bb9ad997d03f817e"
SHA256_DESCARGA = "d69a0616f8e441e0192f80e745feff2bbe0dd2150a553ea1a495b2dfe5e4d539"
DESCARGA = ("https://raw.githubusercontent.com/pachi/hulc2envolventecte/"
            f"{COMMIT_DESCARGA}/src/parsers/BDCatalogo.bdc.utf8.gz")
#: Topes de lectura: el catálogo ocupa 30 KiB comprimido y 0,6 MiB descomprimido.
MAXIMO_DESCARGA = 8 * 1024 * 1024
MAXIMO_CATALOGO = 64 * 1024 * 1024
#: carpetas donde suele instalarse la Herramienta Unificada en Windows
CARPETAS_INSTALACION = (
    r"C:\ProgramasCTEyCEE\CTEHE2019",
    r"C:\ProgramasCTEyCEE",
)

_CABECERA = re.compile(r'^\s*"(.+?)"\s*=\s*([A-Z][A-Z-]*)\s*$')
_CAMPO = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_-]*)\s*=\s*(.*?)\s*$')
_TIPOS = ("MATERIAL", "LAYERS", "GLASS-TYPE", "NAME-FRAME", "GAP")


# ---------------------------------------------------------------- lectura

def _texto(datos: bytes) -> str:
    """Decodifica el BDL: UTF-8 si lo es; si no, ISO-8859-1 (el de la instalación)."""
    try:
        texto = datos.decode("utf-8")
    except UnicodeDecodeError:
        texto = datos.decode("iso-8859-1")
    return texto.replace("\r\n", "\n").replace("\r", "\n")


def leer_bytes(ruta) -> tuple[bytes, str]:
    """Contenido del catálogo y nombre del fichero que lo contenía."""
    from .lectura_acotada import descomprimir_gzip, leer_fichero, leer_miembro

    ruta = Path(ruta)
    datos = leer_fichero(ruta, MAXIMO_CATALOGO)
    if datos[:2] == b"\x1f\x8b":
        return descomprimir_gzip(datos, MAXIMO_CATALOGO, f"«{ruta.name}»"), ruta.name
    if datos[:4] == b"PK\x03\x04":
        try:
            z = zipfile.ZipFile(io.BytesIO(datos))
        except zipfile.BadZipFile as error:
            raise ValueError(f"{ruta.name}: ZIP dañado ({error})") from error
        with z:
            nombres = [n for n in z.namelist()
                       if n.lower().endswith((".bdc", ".bdc.utf8", ".bdc.utf8.gz"))]
            if not nombres:
                raise ValueError(f"{ruta.name}: el ZIP no contiene ningún catálogo .bdc")
            interior = leer_miembro(z, nombres[0], MAXIMO_CATALOGO)
            if interior[:2] == b"\x1f\x8b":
                interior = descomprimir_gzip(interior, MAXIMO_CATALOGO, f"«{nombres[0]}»")
            return interior, f"{ruta.name}/{nombres[0]}"
    return datos, ruta.name


def _bloques(texto: str):
    """Bloques BDL ``"nombre" = TIPO`` con sus campos, hasta ``..``.

    Cada bloque se entrega completo: al cerrarse con ``..``, al empezar el
    siguiente o al acabar el texto."""
    actual = None
    for linea in texto.split("\n"):
        if linea.lstrip().startswith("$"):
            continue
        m = _CABECERA.match(linea)
        if m:
            if actual is not None:
                yield actual
            actual = {"nombre": _nombre(m.group(1)), "tipo": m.group(2), "campos": {}}
            continue
        if linea.strip() == "..":
            if actual is not None:
                yield actual
            actual = None
            continue
        m = _CAMPO.match(linea)
        if m and actual is not None:
            actual["campos"][m.group(1).upper()] = m.group(2)
    if actual is not None:
        yield actual


def _nombre(texto) -> str:
    """Nombre sin espacios repetidos: algunas versiones del catálogo escriben
    «Hormigón convencional  d 2400» (dos espacios) en un sitio y no en otro."""
    return " ".join(str(texto).split())


def _valor(texto: str):
    texto = texto.strip()
    if texto.startswith("("):
        return [_valor(x) for x in re.findall(r'"[^"]*"|[^,()\s]+', texto)]
    if texto.startswith('"'):
        return texto.strip('"').strip()
    try:
        return float(texto)
    except ValueError:
        return texto


def _num(campos, clave):
    v = _valor(campos.get(clave, ""))
    return v if isinstance(v, float) else None


def _lista(v):
    return v if isinstance(v, list) else [v]


def importar(ruta) -> dict:
    """Lee el catálogo y devuelve la biblioteca (sin guardarla)."""
    datos, origen = leer_bytes(ruta)
    texto = _texto(datos)
    bib = {"formato": FORMATO, "version": VERSION,
           "origen": {"fichero": origen, "sha256": hashlib.sha256(datos).hexdigest()},
           "materiales": {}, "composiciones": {}, "vidrios": {}, "marcos": {}, "huecos": {},
           "avisos": []}
    for b in _bloques(texto):
        if b["tipo"] not in _TIPOS:
            continue
        c, nombre = b["campos"], b["nombre"]
        grupo = _valor(c.get("GROUP", "")) or ""
        if b["tipo"] == "MATERIAL":
            tipo = str(_valor(c.get("TYPE", "PROPERTIES")))
            m = {"grupo": grupo, "tipo": tipo}
            if tipo == "RESISTANCE":
                m["resistencia"] = _num(c, "RESISTANCE")
            else:
                m.update(conductividad=_num(c, "CONDUCTIVITY"), densidad=_num(c, "DENSITY"),
                         calor_especifico=_num(c, "SPECIFIC-HEAT"),
                         difusion_vapor=_num(c, "VAPOUR-DIFFUSIVITY-FACTOR"))
            bib["materiales"][nombre] = m
        elif b["tipo"] == "LAYERS":
            materiales = _lista(_valor(c.get("MATERIAL", "()")))
            espesores = _lista(_valor(c.get("THICKNESS", "()")))
            if len(materiales) != len(espesores):
                bib["avisos"].append(f"Composición «{nombre}»: capas y espesores no coinciden")
                continue
            bib["composiciones"][nombre] = {
                "grupo": grupo,
                "capas": [[_nombre(m), float(e)] for m, e in zip(materiales, espesores)]}
        elif b["tipo"] == "GLASS-TYPE":
            sc = _num(c, "SHADING-COEF")
            bib["vidrios"][nombre] = {"grupo": grupo, "u": _num(c, "GLASS-CONDUCTANCE"),
                                      "g": None if sc is None else sc * FACTOR_G}
        elif b["tipo"] == "NAME-FRAME":
            bib["marcos"][nombre] = {"grupo": grupo, "u": _num(c, "FRAME-CONDUCT"),
                                     "absortividad": _num(c, "FRAME-ABS"),
                                     "ancho": _num(c, "FRAME-WIDTH")}
        elif b["tipo"] == "GAP":
            porcentaje = _num(c, "PORCENTAGE")
            bib["huecos"][nombre] = {
                "grupo": grupo, "vidrio": _nombre(_valor(c.get("GLASS-TYPE", "")) or ""),
                "marco": _nombre(_valor(c.get("NAME-FRAME", "")) or ""),
                "fraccion_marco": None if porcentaje is None else porcentaje / 100.0,
                "permeabilidad_100pa": _num(c, "INF-COEF")}
    # referencias rotas: se avisan, no se descartan
    for nombre, comp in bib["composiciones"].items():
        for material, _e in comp["capas"]:
            if material not in bib["materiales"]:
                bib["avisos"].append(f"Composición «{nombre}»: falta el material «{material}»")
    for nombre, hueco in bib["huecos"].items():
        for clave, apartado in (("vidrio", "vidrios"), ("marco", "marcos")):
            if hueco[clave] and hueco[clave] not in bib[apartado]:
                bib["avisos"].append(f"Hueco «{nombre}»: falta el {clave} «{hueco[clave]}»")
    if not bib["materiales"]:
        raise ValueError(f"{origen}: no contiene ningún bloque MATERIAL; ¿es un catálogo .bdc?")
    return bib


def descargar(url=DESCARGA, abrir=None) -> tuple[dict, Path]:
    """Descarga el catálogo público, lo importa y conserva los materiales que el usuario
    hubiera añadido (p. ej. desde el catálogo autonómico). ``abrir``: para las pruebas."""
    import urllib.error
    import urllib.request

    from .escritura import abrir_atomico
    from .lectura_acotada import leer_respuesta

    abrir = abrir or (lambda u: urllib.request.urlopen(u, timeout=60))
    try:
        with abrir(url) as respuesta:
            datos = leer_respuesta(respuesta, MAXIMO_DESCARGA, "la descarga del catálogo")
    except (urllib.error.URLError, OSError) as error:
        raise OSError(f"no se pudo descargar el catálogo ({error}); impórtelo desde la instalación "
                      "de la Herramienta Unificada con «BIBLIOTECAHE importar»") from error
    huella = hashlib.sha256(datos).hexdigest()
    if huella != SHA256_DESCARGA:
        # No se escribe nada: la copia anterior, si la hay, queda como estaba.
        raise ValueError(f"el catálogo descargado no es el esperado (SHA-256 {huella[:12]}…, "
                         f"se esperaba {SHA256_DESCARGA[:12]}…); impórtelo desde la instalación "
                         "de la Herramienta Unificada con «BIBLIOTECAHE importar»")
    carpeta = ruta_usuario().parent
    carpeta.mkdir(parents=True, exist_ok=True)
    copia = carpeta / "BDCatalogo.bdc.utf8.gz"
    # Se importa una copia de paso: si no se lee, la copia anterior queda como estaba.
    paso = carpeta / "BDCatalogo.bdc.utf8.gz.nuevo"
    with abrir_atomico(paso, binario=True) as fichero:
        fichero.write(datos)
    leida = False
    try:
        bib = importar(paso)
        leida = True
    finally:
        if not leida:
            paso.unlink(missing_ok=True)
    os.replace(paso, copia)
    bib["origen"]["fichero"] = copia.name
    bib["origen"]["url"] = url
    bib["origen"]["sha256"] = huella
    anterior = cargar()
    if anterior:
        for nombre, material in anterior.get("materiales", {}).items():
            if nombre not in bib["materiales"]:
                bib["materiales"][nombre] = material
    return bib, copia


def complementar(bib: dict, ruta) -> tuple[dict, list[str]]:
    """Añade a ``bib`` los materiales de otro catálogo .bdc que no tenga.

    Sirve para la librería genérica de CALENER-GT (``LibreriaMatCALENERGT.bdc``),
    que trae materiales ausentes del BDCatalogo (p. ej. «Lana mineral MW32»).
    **Prevalece siempre el catálogo principal**: un material con el mismo
    nombre (sin tildes, mayúsculas ni espacios repetidos) no se toca. Cada
    material añadido lleva ``complemento`` con el fichero de origen, y el
    origen queda en ``bib["complementos"]``. Devuelve (bib, nombres añadidos)."""
    otra = importar(ruta)
    vistos = {" ".join(_plano(n).split()) for n in bib["materiales"]}
    fichero = otra["origen"]["fichero"]
    nuevos = []
    for nombre, datos in otra["materiales"].items():
        clave = " ".join(_plano(nombre).split())
        if clave in vistos:
            continue
        vistos.add(clave)
        bib["materiales"][nombre] = {**datos, "grupo": datos.get("grupo") or fichero,
                                     "complemento": fichero}
        nuevos.append(nombre)
    complementos = [c for c in bib.get("complementos", []) if c["fichero"] != fichero]
    complementos.append({**otra["origen"], "materiales": len(nuevos)})
    bib["complementos"] = complementos
    return bib, nuevos


# -------------------------------------------------------------- persistencia

def ruta_usuario() -> Path:
    """JSON de la biblioteca: ``ARQ_BIBLIOTECA_TERMICA`` o la carpeta de configuración."""
    propia = os.environ.get("ARQ_BIBLIOTECA_TERMICA")
    if propia:
        return Path(propia).expanduser()
    from .carpetas_usuario import configuracion
    return configuracion() / "biblioteca_termica.json"


def guardar(bib: dict, ruta=None) -> Path:
    destino = Path(ruta) if ruta else ruta_usuario()
    destino.parent.mkdir(parents=True, exist_ok=True)
    from .escritura import abrir_atomico

    with abrir_atomico(destino, modo_json=True) as fichero:
        json.dump(bib, fichero, ensure_ascii=False, indent=1)
    return destino


def cargar(ruta=None) -> dict | None:
    from .lectura_acotada import leer_json

    origen = Path(ruta) if ruta else ruta_usuario()
    if not origen.is_file():
        return None
    bib = leer_json(origen, MAXIMO_CATALOGO)
    if not isinstance(bib, dict) or bib.get("formato") != FORMATO:
        raise ValueError(f"{origen}: no es una biblioteca térmica del plugin")
    return bib


def catalogos_instalados() -> list[Path]:
    """Catálogos encontrados en las carpetas habituales de la instalación."""
    vistos = []
    for carpeta in CARPETAS_INSTALACION:
        raiz = Path(carpeta)
        if raiz.is_dir():
            for p in sorted(raiz.rglob("BDCatalogo.bdc")):
                if p not in vistos:
                    vistos.append(p)
    return vistos


# ------------------------------------------------------------------ consulta

def _plano(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto)
    return "".join(ch for ch in sin_tildes if not unicodedata.combining(ch)).casefold()


def buscar(bib: dict, texto: str, apartado: str = "materiales") -> list[str]:
    """Nombres que contienen todas las palabras de ``texto`` (sin tildes ni mayúsculas)."""
    palabras = _plano(texto).split()
    return [n for n in bib.get(apartado, {}) if all(p in _plano(n) for p in palabras)]


def nombre_material(bib: dict, texto: str):
    """(nombre en la biblioteca, motivo). Sin distinguir mayúsculas, tildes ni
    espacios repetidos, igual que ``complementar``. Con dos coincidencias no
    elige: devuelve ``None`` y el motivo."""
    materiales = bib.get("materiales", {})
    if texto in materiales:
        return texto, ""
    clave = " ".join(_plano(texto).split())
    iguales = [n for n in materiales if " ".join(_plano(n).split()) == clave]
    if len(iguales) == 1:
        return iguales[0], ""
    if iguales:
        return None, f"«{texto}» coincide con varios: " + ", ".join(iguales)
    return None, str(texto)


def resolver_capas(bib: dict, capas):
    """(capas con el nombre de la biblioteca, motivo) de ``[(espesor, material), …]``."""
    salida, faltan = [], []
    for espesor, material in capas:
        nombre, motivo = nombre_material(bib, material)
        if nombre is None:
            faltan.append(motivo)
        salida.append((espesor, nombre))
    return salida, ("faltan en la biblioteca térmica: " + ", ".join(dict.fromkeys(faltan)) if faltan else "")


def resistencia_capa(bib: dict, material: str, espesor: float) -> float:
    m = bib["materiales"].get(material)
    if m is None:
        raise KeyError(f"El material «{material}» no está en la biblioteca")
    if m.get("tipo") == "RESISTANCE":
        if m.get("resistencia") is None:
            raise ValueError(f"El material «{material}» no tiene resistencia")
        return m["resistencia"]
    lam = m.get("conductividad")
    if not lam or lam <= 0:
        raise ValueError(f"El material «{material}» no tiene conductividad")
    return espesor / lam


def u_opaco(bib: dict, capas, posicion: str = "vertical") -> float:
    """U (W/m²K) de una lista de capas ``[(material, espesor m), …]``."""
    rsi, rse = RESISTENCIAS_SUPERFICIALES[posicion]
    r = rsi + rse + sum(resistencia_capa(bib, m, float(e)) for m, e in capas)
    return 1.0 / r


# ------------------------------------------------------------------- orden

def _elegir_fichero(ctx):
    try:
        from .bim_dialogs import available
        if not available(ctx):
            return None
        from PySide6.QtWidgets import QFileDialog
        from .compat import dialog_parent
        inicio = next((str(p.parent) for p in catalogos_instalados()), "")
        nombre, _f = QFileDialog.getOpenFileName(
            dialog_parent(ctx), "Importar el catálogo de la Herramienta Unificada", inicio,
            "Catálogo (*.bdc *.gz *.zip);;Todos (*)")
        return Path(nombre) if nombre else None
    except (ImportError, RuntimeError, TypeError):
        return None


def _resumen(bib) -> str:
    return (f"{len(bib['materiales'])} materiales, {len(bib['composiciones'])} composiciones, "
            f"{len(bib['vidrios'])} vidrios, {len(bib['marcos'])} marcos, "
            f"{len(bib['huecos'])} huecos")


def biblioteca_he(ctx, *args):
    """BIBLIOTECAHE, biblioteca térmica del usuario (fuera del dibujo):
      BIBLIOTECAHE                          estado: fichero, origen y recuentos
      BIBLIOTECAHE importar [ruta]          importa el catálogo .bdc (sin ruta: el de la
                                            instalación o el que se elija)
      BIBLIOTECAHE descargar                descarga el catálogo público de la Herramienta
                                            Unificada (IETcc) y lo importa, sin perder los
                                            materiales añadidos desde el catálogo autonómico
      BIBLIOTECAHE complementar ruta        añade los materiales de otro .bdc que falten
                                            (p. ej. LibreriaMatCALENERGT.bdc); prevalece
                                            el catálogo importado
      BIBLIOTECAHE buscar texto             materiales que contienen el texto
      BIBLIOTECAHE u Nombre                 U de una composición del catálogo (vertical)
      BIBLIOTECAHE u Nombre / techo|suelo   … como cubierta o como suelo sobre el exterior
      BIBLIOTECAHE he Nombre [/ techo|suelo] [zona X]
                                            comprobación CTE DB-HE 1: U frente a U_lim de la
                                            zona (α,A,B,C,D,E; por defecto C) y condensaciones
                                            (Glaser). Vale para muro, cubierta o suelo.
      BIBLIOTECAHE zona [X]                 consulta o fija la zona climática de invierno del
                                            proyecto (la usan las fichas de tipo de muro)
      BIBLIOTECAHE climas [carpeta]         consulta o elige la carpeta de climas de referencia
                                            (.MET del CTE) para el cálculo geométrico de sombras
      BIBLIOTECAHE perfil ruta.csv          perfil de obstrucción de cada hueco, para CE3X o HULC"""
    palabras = " ".join(str(a) for a in args).strip()
    orden, _, resto = palabras.partition(" ")
    orden, resto = orden.casefold(), resto.strip()
    try:
        if orden in ("verano", "envolvente"):
            from .compat import require_document
            from .perfiles import TERMICO, incluye, perfil_activo
            from .parameters_arq import guardar_verano, general_options

            if not incluye(perfil_activo(), TERMICO):
                ctx.echo("BIBLIOTECAHE: disponible en el perfil Modelo Térmico.")
                return None
            documento = require_document(ctx)
            if orden == "envolvente":
                from .he_envolvente import escribir_csv
                if not resto:
                    raise ValueError("Indique la ruta escrita del CSV de la envolvente")
                ruta = escribir_csv(documento.doc, Path(resto).expanduser())
                ctx.echo(f"BIBLIOTECAHE: envolvente térmica guardada en {ruta}.")
                return ruta
            if not resto:
                datos = general_options(documento)
            else:
                entradas = resto.split()
                if len(entradas) not in (1, 2):
                    raise ValueError("Use BIBLIOTECAHE verano 1|2|3|4 [g_objetivo|sin_fijar]")
                severidad = None if entradas[0] == "sin_fijar" else int(entradas[0])
                datos = general_options(documento)
                objetivo = datos.get('g_objetivo')
                if len(entradas) == 2:
                    objetivo = None if entradas[1] == "sin_fijar" else float(entradas[1].replace(',', '.'))
                datos = guardar_verano(ctx, severidad, objetivo)
            ctx.echo(f"BIBLIOTECAHE: verano = {datos['severidad_verano']}; "
                     f"g objetivo del proyecto = {datos['g_objetivo']} (no es qsol,jul).")
            return datos
        if orden == "climas":
            from .clima_referencia import carpeta, disponibles, elegir
            if resto:
                hallados = elegir(Path(resto).expanduser())
                ctx.echo(f"BIBLIOTECAHE: carpeta de climas elegida, con {len(hallados)} climas "
                         "(para todos los proyectos).")
                return hallados
            hallados = disponibles()
            ctx.echo(f"BIBLIOTECAHE: climas en «{carpeta()}»: {len(hallados)}." if hallados else
                     "BIBLIOTECAHE: sin climas de referencia; elija la carpeta de los .MET del CTE con "
                     "«BIBLIOTECAHE climas <carpeta>».")
            return hallados
        if orden == "perfil":
            from .compat import require_document
            from .he_envolvente import escribir_perfiles
            if not resto:
                raise ValueError("Indique la ruta escrita del CSV de perfiles")
            ruta = escribir_perfiles(require_document(ctx).doc, Path(resto).expanduser())
            ctx.echo(f"BIBLIOTECAHE: perfiles de obstrucción guardados en {ruta}.")
            return ruta
        if orden == "descargar":
            bib, ruta = descargar()
            destino = guardar(bib)
            ctx.echo(f"BIBLIOTECAHE: descargado el catálogo público de la Herramienta Unificada: "
                     f"{_resumen(bib)}.")
            ctx.echo(f"  Guardada en {destino} (para todos los proyectos; no se copia al dibujo). "
                     f"Copia del catálogo en {ruta}.")
            return bib
        if orden == "importar":
            ruta = Path(resto).expanduser() if resto else None
            if ruta is None:
                instalados = catalogos_instalados()
                ruta = instalados[0] if len(instalados) == 1 else _elegir_fichero(ctx)
            if ruta is None:
                ctx.echo("BIBLIOTECAHE: indique el fichero, p. ej. BIBLIOTECAHE importar "
                         r"C:\ProgramasCTEyCEE\CTEHE2019\BDCatalogo.bdc")
                return None
            bib = importar(ruta)
            destino = guardar(bib)
            ctx.echo(f"BIBLIOTECAHE: importado {bib['origen']['fichero']}: {_resumen(bib)}.")
            ctx.echo(f"  Guardada en {destino} (para todos los proyectos; no se copia al dibujo).")
            for aviso in bib["avisos"][:5]:
                ctx.echo("  Aviso: " + aviso)
            if len(bib["avisos"]) > 5:
                ctx.echo(f"  … y {len(bib['avisos']) - 5} avisos más.")
            return bib
        if orden == "zona":
            from . import higrotermia as _hg
            from . import parameters_arq as _pa
            try:
                from .compat import require_document
                doc = require_document(ctx)
            except (RuntimeError, ValueError, AttributeError):
                doc = None
            if resto:
                try:
                    z = _pa._normaliza_zona(resto)
                except ValueError:
                    ctx.echo("BIBLIOTECAHE: zona no válida. Use alfa, A, B, C, D o E.")
                    return _pa.zona_cte(doc) if doc is not None else _hg.zona_proyecto()
                _hg.set_zona_proyecto(z)              # sesión (compatibilidad)
                if doc is not None:
                    _pa.guardar_zona(ctx, z)          # DXF, con Deshacer: viaja con el dibujo
                    ctx.echo(f"BIBLIOTECAHE: zona climática de invierno = {z}, guardada en el dibujo.")
                else:
                    ctx.echo(f"BIBLIOTECAHE: zona climática de invierno = {z} "
                             "(sin dibujo activo: solo en esta sesión).")
                return z
            # sin resto: consultar la del dibujo
            z = _pa.zona_cte(doc) if doc is not None else _hg.zona_proyecto()
            if z:
                ctx.echo(f"BIBLIOTECAHE: zona climática de invierno del dibujo = {z} "
                         "(cámbiela con «BIBLIOTECAHE zona D»).")
            else:
                ctx.echo("BIBLIOTECAHE: la zona climática no está fijada en este dibujo. "
                         "Fíjela con «BIBLIOTECAHE zona C» (se guarda en el DXF).")
            return z
        bib = cargar()
        if bib is None:
            ctx.echo("BIBLIOTECAHE: no hay biblioteca térmica. Use «BIBLIOTECAHE importar» con el "
                     "BDCatalogo.bdc de la Herramienta Unificada (el plugin no lo distribuye).")
            return None
        if orden == "complementar":
            if not resto:
                ctx.echo("BIBLIOTECAHE: indique el fichero, p. ej. BIBLIOTECAHE complementar "
                         r"C:\ProgramasCTEyCEE\CTEHE2019\LibreriaMatCALENERGT.bdc")
                return None
            bib, nuevos = complementar(bib, Path(resto).expanduser())
            destino = guardar(bib)
            ctx.echo(f"BIBLIOTECAHE: {len(nuevos)} materiales añadidos de "
                     f"{bib['complementos'][-1]['fichero']} (los que ya existían no se tocan); "
                     f"guardada en {destino}.")
            return nuevos
        if orden == "buscar":
            nombres = buscar(bib, resto)
            ctx.echo(f"BIBLIOTECAHE: {len(nombres)} materiales con «{resto}».")
            for n in nombres[:30]:
                m = bib["materiales"][n]
                dato = (f"R = {m['resistencia']} m²K/W" if m.get("tipo") == "RESISTANCE"
                        else f"λ = {m['conductividad']} W/mK")
                ctx.echo(f"  {n}  ({dato})")
            return nombres
        if orden == "u":
            nombre, _, pos = resto.partition("/")
            nombre, pos = nombre.strip(), pos.strip().casefold()
            posicion = {"techo": "ascendente", "cubierta": "ascendente",
                        "suelo": "descendente"}.get(pos, "vertical")
            comp = bib["composiciones"].get(nombre)
            if comp is None:
                parecidos = buscar(bib, nombre, "composiciones")[:5]
                ctx.echo(f"BIBLIOTECAHE: no existe la composición «{nombre}»."
                         + (" Parecidas: " + "; ".join(parecidos) if parecidos else ""))
                return None
            u = u_opaco(bib, comp["capas"], posicion)
            ctx.echo(f"BIBLIOTECAHE: U = {u:.2f} W/m²K ({nombre}, {posicion}).")
            return u
        if orden == "he":
            from . import higrotermia as _hg
            cuerpo = resto
            zona = "C"
            mz = re.search(r"\bzona\s+(alfa|[a-eA-E])\b", cuerpo, re.IGNORECASE)
            if mz:
                z = mz.group(1).casefold()
                zona = "alfa" if z == "alfa" else z.upper()
                cuerpo = (cuerpo[: mz.start()] + cuerpo[mz.end():]).strip()
            nombre, _, cola = cuerpo.partition("/")
            nombre, cola = nombre.strip(), cola.strip().casefold()
            elemento = {"techo": "cubierta", "cubierta": "cubierta",
                        "suelo": "suelo"}.get(cola, "fachada")
            comp = bib["composiciones"].get(nombre)
            if comp is None:
                parecidos = buscar(bib, nombre, "composiciones")[:5]
                ctx.echo(f"BIBLIOTECAHE: no existe la composición «{nombre}»."
                         + (" Parecidas: " + "; ".join(parecidos) if parecidos else ""))
                return None
            clima = None
            try:
                from .clima_mensual import del_proyecto
                from .compat import require_document
                from .parameters_arq import general_options
                clima = del_proyecto(general_options(require_document(ctx).doc))
            except (RuntimeError, ValueError, AttributeError):  # sin dibujo o clima válido la consulta sigue disponible para la U
                pass
            res = _hg.comprobar(bib, comp["capas"], elemento=elemento, zona=zona, clima=clima)
            ctx.echo(f"BIBLIOTECAHE: {nombre} ({elemento}) — " + _hg.resumen(res))
            for n, t, ps, p, c in res["intercaras"]:
                ctx.echo(f"  {n:<16} T={t:6.2f} °C  p={p:7.1f}  p_sat={ps:7.1f} Pa"
                         + ("  ← CONDENSA" if c else ""))
            return res
        o = bib["origen"]
        ctx.echo(f"BIBLIOTECAHE: {ruta_usuario()}")
        ctx.echo(f"  Origen: {o['fichero']} (SHA-256 {o['sha256'][:12]}…): {_resumen(bib)}.")
        for c in bib.get("complementos", []):
            ctx.echo(f"  Complemento: {c['fichero']} (SHA-256 {c['sha256'][:12]}…): "
                     f"{c['materiales']} materiales añadidos.")
        return bib
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        ctx.echo(f"BIBLIOTECAHE: {exc}")
        return None


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
normalizar_texto = _plano
