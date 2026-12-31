# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: CATALOGOEC: importa a una biblioteca del usuario las soluciones del
#   catálogo autonómico de elementos constructivos (IFC exportados desde su
#   aplicación web), las contrasta con la biblioteca térmica del Ministerio y
#   crea con ellas tipos de muro (fachadas y particiones) y tipologías de
#   forjado.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Catálogo de elementos constructivos del usuario.

**Qué se lee.** La aplicación web del catálogo de elementos constructivos del
Instituto Valenciano de la Edificación (v04.00) exporta las soluciones elegidas
en IFC4: un ``IfcWallType``, ``IfcSlabType`` o ``IfcRoofType`` por solución,
con su conjunto de capas (``IfcMaterialLayerSet``), las propiedades de cada
material (``IfcMaterialProperties``) y los conjuntos ``IVE_Prestaciones``,
``IVE_Documentacion`` y ``Pset_*Common`` del tipo.

**Qué no se hace.** El plugin **no distribuye** el catálogo ni ningún dato
suyo: cada usuario importa los IFC que exportó, y la biblioteca se guarda en un
JSON de su carpeta de configuración, nunca en el repositorio ni en el dibujo,
igual que la biblioteca térmica (``biblioteca_termica.py``). No hace falta
IfcOpenShell: un lector STEP mínimo basta para estas entidades.

**Correcciones al importar** (defectos comprobados en los IFC del catálogo):

- los GlobalId se repiten entre ficheros: se ignoran; la clave es el código;
- ``OffsetFromReferenceLine`` = −140 m: se ignora (no es un dato constructivo);
- números escritos como texto con coma (``'207,00'``) y reales con la coma
  como separador dentro del valor (``IFCREAL(15,00)``): se leen como número;
- un 0 en magnitudes que no pueden ser nulas (densidad, calor específico,
  masa, conductividad, transmitancia…) significa «sin dato»: se guarda vacío;
- los comentarios ``/* … */`` del fichero se descartan.

**Rango de las fuentes.** El catálogo del Ministerio (Herramienta Unificada,
``biblioteca_termica``) tiene rango superior: **no puede haber
contradicciones**. Por eso:

- los tipos de muro creados desde el catálogo guardan solo **nombres de
  material y espesores**; las propiedades térmicas de cada capa se toman
  siempre de la biblioteca térmica del Ministerio por nombre;
- ``contrastar`` busca el material del Ministerio por nombre idéntico (sin
  tildes, mayúsculas ni espacios repetidos), por la misma denominación con
  otra notación o por una equivalencia **escrita** en ``EQUIVALENCIAS`` con
  su motivo; no se presupone ninguna otra. Un forjado de canto intermedio
  (270 mm) se interpola entre los dos cantos vecinos del Ministerio. Si los
  valores difieren, prevalece el del Ministerio y se avisa;
- las tipologías de forjado (FJ) llevan en cada capa el nombre del material
  del Ministerio; los que faltan se añaden a la biblioteca térmica del
  usuario (grupo «Añadidos (catálogo IVE)»), nunca sustituyen a uno suyo;
- la U declarada por el catálogo autonómico se muestra como dato informativo
  junto a la que resulta de la biblioteca del Ministerio, cuando se puede
  calcular; si difieren, prevalece la del Ministerio.

**Referencias al catálogo estatal.** Solo se anotan las que el propio fichero
declara (el código ``P5.1`` en el nombre de la solución o «CEC P5.1» en el
nombre de un material), marcadas como «declarada»; nunca se deducen.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import unicodedata
import zipfile
from pathlib import Path

FORMATO = "arquitectura-catalogo-constructivo"
VERSION = 1
FUENTE = "Catálogo de elementos constructivos (IVE)"

#: familia del código → (denominación, categoría de muro o None)
FAMILIAS = {
    "FC": ("Fachada", "fachada"),
    "PT": ("Partición", "particion"),
    "FJ": ("Forjado", None),
    "QB": ("Cubierta", None),
}
#: clase del tipo IFC → clase del elemento
TIPOS_IFC = {"IFCWALLTYPE": "IfcWall", "IFCSLABTYPE": "IfcSlab", "IFCROOFTYPE": "IfcRoof"}
#: magnitudes en las que un 0 del catálogo significa «sin dato»
SIN_CERO = {
    "MassDensity", "SpecificHeatCapacity", "ThermalConductivity", "Masa", "Espesor",
    "MasaSuperficial", "ThermalTransmitance", "IndiceGlobalReduccionAcustica",
}
#: tolerancia relativa al contrastar con la biblioteca del Ministerio
TOLERANCIA = 1e-3


# ----------------------------------------------------------------- lector STEP

class Ref(int):
    """Referencia ``#n`` a otra entidad."""


class Enum(str):
    """Valor enumerado ``.X.``."""


class Tipado:
    """Valor con tipo, p. ej. ``IFCREAL(0.5)``."""
    __slots__ = ("tipo", "valor")

    def __init__(self, tipo, valor):
        self.tipo, self.valor = tipo, valor


_NUMERO = re.compile(r"[+-]?(\d+\.?\d*([eE][+-]?\d+)?|\.\d+([eE][+-]?\d+)?)")
_ENTIDAD = re.compile(r"#(\d+)\s*=\s*([A-Za-z0-9_]+)\s*\(", re.S)


def _decodificar(texto: str) -> str:
    """Cadena STEP (ISO 10303-21) a texto: ``''``, ``\\S\\``, ``\\X\\``, ``\\X2\\``."""
    salida, i = [], 0
    while i < len(texto):
        if texto.startswith("\\S\\", i) and i + 3 < len(texto):
            salida.append(chr(ord(texto[i + 3]) + 128))
            i += 4
        elif texto.startswith("\\X2\\", i):
            fin = texto.find("\\X0\\", i + 4)
            if fin < 0:
                salida.append(texto[i:])
                break
            hexa = texto[i + 4:fin]
            salida.append("".join(chr(int(hexa[j:j + 4], 16)) for j in range(0, len(hexa), 4)))
            i = fin + 4
        elif texto.startswith("\\X\\", i) and i + 5 <= len(texto):
            salida.append(chr(int(texto[i + 3:i + 5], 16)))
            i += 5
        elif texto.startswith("\\\\", i):
            salida.append("\\")
            i += 2
        else:
            salida.append(texto[i])
            i += 1
    return "".join(salida)


def _sin_comentarios(texto: str, avisos: dict | None = None) -> str:
    """Quita los comentarios ``/* … */`` que no están dentro de una cadena.

    Un comentario sin cerrar descarta el resto del fichero y lo anota en ``avisos``."""
    salida, i, n = [], 0, len(texto)
    while i < n:
        c = texto[i]
        if c == "'":
            fin = i + 1
            while fin < n:
                if texto[fin] == "'":
                    if fin + 1 < n and texto[fin + 1] == "'":
                        fin += 2
                        continue
                    break
                fin += 1
            salida.append(texto[i:fin + 1])
            i = fin + 1
        elif texto.startswith("/*", i):
            fin = texto.find("*/", i + 2)
            if fin < 0 and avisos is not None:
                avisos["comentario_sin_cerrar"] = avisos.get("comentario_sin_cerrar", 0) + 1
            i = n if fin < 0 else fin + 2
        else:
            salida.append(c)
            i += 1
    return "".join(salida)


class _Lector:
    """Analizador de los argumentos de una entidad STEP."""

    def __init__(self, texto, avisos):
        self.t, self.i, self.avisos = texto, 0, avisos

    def _blancos(self):
        while self.i < len(self.t) and self.t[self.i] in " \t\r\n":
            self.i += 1

    def lista(self):
        """Lee ``( … )`` a partir de la posición actual (que es ``(``)."""
        if self.i >= len(self.t) or self.t[self.i] != "(":
            raise ValueError("se esperaba '(' en entidad STEP")
        self.i += 1
        valores, crudos = [], []
        while True:
            self._blancos()
            if self.i >= len(self.t):
                raise ValueError("entidad STEP sin cerrar")
            if self.t[self.i] == ")":
                self.i += 1
                return valores, crudos
            inicio = self.i
            valores.append(self.valor())
            crudos.append(self.t[inicio:self.i].strip())
            self._blancos()
            if self.i < len(self.t) and self.t[self.i] == ",":
                self.i += 1

    def valor(self):
        self._blancos()
        c = self.t[self.i]
        if c == "'":
            fin, partes = self.i + 1, []
            while True:
                j = self.t.index("'", fin)
                partes.append(self.t[fin:j])
                if j + 1 < len(self.t) and self.t[j + 1] == "'":
                    partes.append("'")
                    fin = j + 2
                    continue
                self.i = j + 1
                return _decodificar("".join(partes))
        if c == "#":
            m = re.compile(r"#(\d+)").match(self.t, self.i)
            if m is None:
                raise ValueError("referencia '#' malformada en entidad STEP")
            self.i = m.end()
            return Ref(int(m.group(1)))
        if c == "$":
            self.i += 1
            return None
        if c == "*":
            self.i += 1
            return "*"
        if c == ".":
            m = re.compile(r"\.([A-Za-z0-9_]+)\.").match(self.t, self.i)
            if m:
                self.i = m.end()
                v = m.group(1).upper()
                return True if v == "T" else False if v == "F" else Enum(v)
        if c == "(":
            return self.lista()[0]
        m = _NUMERO.match(self.t, self.i)
        if m:
            self.i = m.end()
            v = m.group(0)
            return float(v) if any(x in v for x in ".eE") else int(v)
        m = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*\(").match(self.t, self.i)
        if m:
            self.i = m.end() - 1
            valores, crudos = self.lista()
            return Tipado(m.group(1).upper(), self._reparar(m.group(1), valores, crudos))
        raise ValueError(f"valor STEP no reconocido cerca de «{self.t[self.i:self.i + 20]}»")

    def _reparar(self, tipo, valores, crudos):
        """``IFCREAL(15,00)``: la coma decimal partió el número en dos."""
        if len(valores) == 2 and all(re.fullmatch(r"[+-]?\d+", c or "") for c in crudos):
            self.avisos["coma_decimal"] = self.avisos.get("coma_decimal", 0) + 1
            return float(f"{crudos[0]}.{crudos[1].lstrip('+-')}")
        return valores[0] if len(valores) == 1 else valores


def leer_step(texto: str):
    """(entidades, cabecera, avisos) de un fichero IFC en STEP.

    ``entidades`` = {n: (TIPO, [argumentos])}; ``cabecera`` = textos de
    FILE_NAME y FILE_SCHEMA; ``avisos`` = recuento de reparaciones."""
    avisos: dict = {}
    texto = _sin_comentarios(texto, avisos)
    cabecera = {}
    m = re.search(r"FILE_NAME\s*\((.*?)\)\s*;", texto, re.S)
    if m:
        try:
            datos = _Lector("(" + m.group(1) + ")", avisos).lista()[0]
            cabecera["fichero"] = datos
        except (ValueError, IndexError):  # FILE_NAME es informativo; se sigue leyendo DATA
            pass
    m = re.search(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']*)'", texto)
    cabecera["esquema"] = m.group(1) if m else ""
    inicio = texto.find("DATA;")
    if inicio < 0:
        raise ValueError("no es un fichero IFC en STEP (falta DATA;)")
    cuerpo = texto[inicio + 5:]
    entidades = {}
    posicion = 0
    # Se avanza detrás de cada entidad leída: un «#2=…» dentro de un texto no es otra.
    while (m := _ENTIDAD.search(cuerpo, posicion)) is not None:
        posicion = m.end()
        lector = _Lector(cuerpo, avisos)
        lector.i = m.end() - 1
        try:
            args, _crudos = lector.lista()
        except (ValueError, IndexError):
            avisos["entidades_ilegibles"] = avisos.get("entidades_ilegibles", 0) + 1
            continue
        entidades[int(m.group(1))] = (m.group(2).upper(), args)
        posicion = max(posicion, lector.i)
    return entidades, cabecera, avisos


# ------------------------------------------------------------ interpretación

def _numero(valor):
    """Número de un valor IFC; acepta el texto con coma decimal («207,00»)."""
    if isinstance(valor, Tipado):
        valor = valor.valor
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor) if math.isfinite(float(valor)) else None
    texto = str(valor).strip().replace(" ", "")
    if re.fullmatch(r"[+-]?\d+(,\d+)?", texto):
        return float(texto.replace(",", "."))
    if re.fullmatch(r"[+-]?\d+(\.\d+)?", texto):
        return float(texto)
    return None


def _valor_propiedad(nombre, valor):
    """Valor limpio de una propiedad: número, booleano, texto o None."""
    if isinstance(valor, Tipado):
        valor = valor.valor
    if isinstance(valor, bool):
        return valor
    n = _numero(valor)
    if n is not None:
        return None if (n == 0 and nombre in SIN_CERO) else n
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto or None


def _propiedades(ent, ids):
    out = {}
    for i in ids or ():
        tipo, a = ent.get(i, ("", []))
        if tipo == "IFCPROPERTYSINGLEVALUE" and a:
            out[str(a[0])] = _valor_propiedad(str(a[0]), a[2] if len(a) > 2 else None)
    return out


def _psets(ent, ids):
    out = {}
    for i in ids or ():
        tipo, a = ent.get(i, ("", []))
        if tipo == "IFCPROPERTYSET" and len(a) > 4:
            out[str(a[2])] = _propiedades(ent, a[4])
    return out


def _codigo(nombre: str):
    """(familia, código, denominación) de «Fachada FC07b04M32050»."""
    palabras = nombre.split()
    codigo = palabras[-1] if palabras else ""
    familia = codigo[:2].upper()
    if familia not in FAMILIAS:
        familia = ""
    return familia, codigo, " ".join(palabras[:-1])


_REF_CTE = re.compile(r"(?:^|[_\s])P(\d+(?:\.\d+)?)(?:[_\s]|$)")
_REF_CTE_MATERIAL = re.compile(r"\bCEC\s+([A-Z]{1,2}\d+(?:\.\d+)*)")


def _referencias_cte(codigo, capas):
    refs = []
    m = _REF_CTE.search(codigo)
    if m:
        refs.append({"codigo": "P" + m.group(1), "origen": "declarada en el código de la solución"})
    for c in capas:
        for r in _REF_CTE_MATERIAL.findall(c["material"]):
            if all(x["codigo"] != r for x in refs):
                refs.append({"codigo": r, "origen": f"declarada en el material «{c['material']}»"})
    return refs


def _materiales(ent):
    """{id de IfcMaterial: {nombre de pset: propiedades}}."""
    out = {}
    for tipo, a in ent.values():
        if tipo == "IFCMATERIALPROPERTIES" and len(a) > 3 and isinstance(a[3], Ref):
            out.setdefault(int(a[3]), {})[str(a[0])] = _propiedades(ent, a[2])
    return out


def _conjunto_capas(ent, ref):
    tipo, a = ent.get(ref, ("", []))
    if tipo == "IFCMATERIALLAYERSETUSAGE" and a:
        tipo, a = ent.get(a[0], ("", []))
    return a if tipo == "IFCMATERIALLAYERSET" else None


_PREFIJOS_LONGITUD = {None: 1.0, "MILLI": 1e-3, "CENTI": 1e-2, "DECI": 1e-1, "KILO": 1e3}


def _factor_longitud(ent):
    """Factor a metros de la LENGTHUNIT del fichero IFC; metros si no se declara."""
    for tipo, a in ent.values():
        if tipo == "IFCSIUNIT" and len(a) > 3 and str(a[1]) == "LENGTHUNIT":
            prefijo = str(a[2]) if a[2] not in (None, "$") else None
            if prefijo not in _PREFIJOS_LONGITUD:
                raise ValueError(f"Unidad de longitud IFC no admitida: {prefijo}")
            return _PREFIJOS_LONGITUD[prefijo]
    return 1.0


def soluciones_de(entidades, origen, avisos):
    """Soluciones (por código) de las entidades de un fichero."""
    # LayerThickness está en la unidad de longitud del proyecto IFC (a menudo mm).
    factor = _factor_longitud(entidades)
    props_material = _materiales(entidades)
    material_de = {}
    for tipo, a in entidades.values():
        if tipo == "IFCRELASSOCIATESMATERIAL" and len(a) > 5:
            for obj in a[4] or ():
                material_de[int(obj)] = a[5]
    psets_rel = {}
    for tipo, a in entidades.values():
        if tipo == "IFCRELDEFINESBYPROPERTIES" and len(a) > 5:
            for obj in a[4] or ():
                psets_rel.setdefault(int(obj), []).append(a[5])
    out = {}
    for ident, (tipo, a) in entidades.items():
        if tipo not in TIPOS_IFC or len(a) < 3 or not a[2]:
            continue
        nombre = " ".join(str(a[2]).split())
        familia, codigo, denominacion = _codigo(nombre)
        if not codigo:
            continue
        ids_psets = list(a[5] or []) + [p for p in psets_rel.get(ident, []) if p not in (a[5] or [])]
        psets = _psets(entidades, ids_psets)
        capas = []
        conjunto = _conjunto_capas(entidades, material_de.get(ident))
        for capa_id in (conjunto[0] if conjunto else []) or []:
            t, c = entidades.get(capa_id, ("", []))
            if t != "IFCMATERIALLAYER" or len(c) < 2:
                continue
            _tm, mat = entidades.get(c[0], ("", []))
            nombre_mat = " ".join(str(mat[0]).split()) if mat else ""
            espesor = _numero(c[1])
            espesor = None if espesor is None else espesor * factor
            if espesor is None or espesor <= 0:
                avisos.append(f"{codigo}: capa «{nombre_mat}» sin espesor válido")
                continue
            propiedades = {}
            for valores in props_material.get(int(c[0]), {}).values():
                propiedades.update(valores)
            declarado = propiedades.get("Espesor")
            if declarado is not None and abs(declarado / 1000.0 - espesor) > 5e-4:
                avisos.append(f"{codigo}: «{nombre_mat}» declara {declarado:g} mm y la capa mide "
                              f"{espesor * 1000:g} mm; vale la capa")
            capas.append({
                "material": nombre_mat,
                "categoria": " ".join(str(mat[2]).split()) if len(mat) > 2 and mat[2] else "",
                "espesor": espesor,
                "hoja": str(c[4]) if len(c) > 4 and c[4] else "",
                "propiedades": propiedades,
            })
        if not capas:
            avisos.append(f"{codigo}: sin capas; no se importa")
            continue
        comunes = {k: v for n, p in psets.items() if n.startswith("Pset_") for k, v in p.items()}
        out[codigo] = {
            "codigo": codigo,
            "familia": familia,
            "denominacion": denominacion or (FAMILIAS.get(familia, ("",))[0]),
            "nombre": nombre,
            "clase_ifc": TIPOS_IFC[tipo],
            "tipo_predefinido": str(a[-1]) if isinstance(a[-1], Enum) else None,
            "capas": capas,
            "espesor": sum(c["espesor"] for c in capas),
            "prestaciones": psets.get("IVE_Prestaciones", {}),
            "documentacion": psets.get("IVE_Documentacion", {}),
            "comunes": comunes,
            "referencias_cte": _referencias_cte(codigo, capas),
            "origen": origen,
        }
    return out


# ---------------------------------------------------------------- importación

#: Topes de lectura del catálogo: cada fichero o miembro y la suma de lo leído.
MAXIMO_FICHERO = 256 * 1024 * 1024
MAXIMO_MIEMBRO = 64 * 1024 * 1024
MAXIMO_TOTAL = 512 * 1024 * 1024


def _rutas_de_carpeta(carpeta: Path):
    """Ficheros .ifc y .zip de la carpeta y sus subcarpetas, sin seguir enlaces simbólicos."""
    for raiz, carpetas, nombres in os.walk(carpeta, followlinks=False):
        carpetas.sort()
        for nombre in sorted(nombres):
            p = Path(raiz) / nombre
            if not p.is_symlink() and p.suffix.lower() in (".ifc", ".zip"):
                yield p


def _ficheros(ruta: Path, _leido=None):
    """(nombre, bytes) de cada IFC de un fichero, ZIP o carpeta, con topes de tamaño."""
    from .lectura_acotada import abrir_fichero, leer_fichero, leer_miembro

    leido = [0] if _leido is None else _leido

    def contar(n):
        leido[0] += n
        if leido[0] > MAXIMO_TOTAL:
            raise ValueError(f"el catálogo supera en total el tope de {MAXIMO_TOTAL // (1024 * 1024)} MiB")

    if ruta.is_dir():
        for p in _rutas_de_carpeta(ruta):
            yield from _ficheros(p, leido)
        return
    with abrir_fichero(ruta, MAXIMO_FICHERO) as fichero:
        cabecera = fichero.read(4)
        fichero.seek(0)
        if cabecera == b"PK\x03\x04" or ruta.suffix.lower() == '.zip':
            try:
                with zipfile.ZipFile(fichero) as archivo:
                    for nombre in sorted(archivo.namelist()):
                        if nombre.lower().endswith('.ifc'):
                            interior = leer_miembro(archivo, nombre, MAXIMO_MIEMBRO)
                            contar(len(interior))
                            yield f'{ruta.name}/{nombre}', interior
            except zipfile.BadZipFile as error:
                raise ValueError(f'{ruta.name}: ZIP dañado ({error})') from error
            return
    datos = leer_fichero(ruta, MAXIMO_FICHERO)
    contar(len(datos))
    yield ruta.name, datos


def _texto(datos: bytes) -> str:
    try:
        return datos.decode("utf-8")
    except UnicodeDecodeError:
        return datos.decode("iso-8859-1")


def vacia() -> dict:
    return {"formato": FORMATO, "version": VERSION, "fuente": FUENTE,
            "origenes": [], "soluciones": {}, "avisos": []}


def _comparable(sol):
    return {k: v for k, v in sol.items() if k != "origen"}


def importar(rutas, biblioteca=None) -> dict:
    """Añade a ``biblioteca`` (o a una vacía) las soluciones de los IFC dados.

    Una solución que ya estaba se sustituye si llega con datos distintos, y se
    avisa; si llega igual, solo se anota el nuevo origen."""
    bib = json.loads(json.dumps(biblioteca)) if biblioteca else vacia()
    if isinstance(rutas, (str, Path)):
        rutas = [rutas]
    leidos = 0
    for ruta in rutas:
        for nombre, datos in _ficheros(Path(ruta).expanduser()):
            avisos: list = []
            entidades, cabecera, recuento = leer_step(_texto(datos))
            fichero = cabecera.get("fichero") or []
            aplicacion = str(fichero[4]) if len(fichero) > 4 and fichero[4] else ""
            sha = hashlib.sha256(datos).hexdigest()
            nuevas = soluciones_de(entidades, nombre, avisos)
            if recuento.get("coma_decimal"):
                avisos.append(f"{nombre}: {recuento['coma_decimal']} valores con coma decimal "
                              "corregidos")
            if recuento.get("entidades_ilegibles"):
                avisos.append(f"{nombre}: {recuento['entidades_ilegibles']} entidades ilegibles")
            for codigo, sol in nuevas.items():
                previa = bib["soluciones"].get(codigo)
                if previa is not None and _comparable(previa) != _comparable(sol):
                    avisos.append(f"{codigo}: {nombre} trae datos distintos de {previa['origen']}; "
                                  "se conservan los nuevos")
                bib["soluciones"][codigo] = sol
            bib["origenes"] = [o for o in bib["origenes"] if o["sha256"] != sha]
            bib["origenes"].append({"fichero": nombre, "sha256": sha, "aplicacion": aplicacion,
                                    "esquema": cabecera.get("esquema", ""),
                                    "soluciones": sorted(nuevas)})
            bib["avisos"].extend(avisos)
            leidos += 1
    if not leidos:
        raise ValueError("no se ha encontrado ningún fichero IFC")
    if not bib["soluciones"]:
        raise ValueError("los ficheros no contienen soluciones del catálogo (tipos de muro, "
                         "forjado o cubierta con capas)")
    return bib


# -------------------------------------------------------------- persistencia

def ruta_usuario() -> Path:
    """JSON del catálogo: ``ARQ_CATALOGO_CONSTRUCTIVO`` o la carpeta de configuración."""
    propia = os.environ.get("ARQ_CATALOGO_CONSTRUCTIVO")
    if propia:
        return Path(propia).expanduser()
    return _carpeta_config() / "catalogo_constructivo.json"


def _carpeta_config() -> Path:
    from .carpetas_usuario import configuracion
    return configuracion()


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
    bib = leer_json(origen, MAXIMO_MIEMBRO)
    if not isinstance(bib, dict) or bib.get("formato") != FORMATO:
        raise ValueError(f"{origen}: no es un catálogo de elementos constructivos del plugin")
    return bib


# ------------------------------------------------------------------- consulta

def _plano(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", str(texto))
    return " ".join("".join(ch for ch in sin_tildes if not unicodedata.combining(ch)).casefold().split())


def buscar(bib: dict, texto: str) -> list[str]:
    """Códigos cuyo código, nombre o materiales contienen todas las palabras."""
    palabras = _plano(texto).split()
    out = []
    for codigo, sol in bib.get("soluciones", {}).items():
        todo = _plano(" ".join([codigo, sol["nombre"], *(c["material"] for c in sol["capas"])]))
        if all(p in todo for p in palabras):
            out.append(codigo)
    return sorted(out)


def solucion(bib: dict, texto: str):
    """La solución de código ``texto`` (sin distinguir mayúsculas), o None."""
    sols = bib.get("soluciones", {})
    if texto in sols:
        return sols[texto]
    hits = [s for c, s in sols.items() if c.casefold() == str(texto).casefold()]
    return hits[0] if len(hits) == 1 else None


def _difiere(a, b):
    return abs(a - b) > TOLERANCIA * max(abs(a), abs(b), 1e-12)


#: propiedad del catálogo autonómico → dato de la biblioteca del Ministerio
_CONTRASTE = (("ThermalConductivity", "conductividad", "λ"),
              ("MassDensity", "densidad", "ρ"),
              ("SpecificHeatCapacity", "calor_especifico", "c"),
              ("FactorResistenciaDifusionVaporAgua", "difusion_vapor", "μ"))

# ------------------------------------------------- equivalencias con HULC
#
# El catálogo autonómico no escribe los nombres como la biblioteca del
# Ministerio. Las equivalencias **están escritas aquí**, una a una, con su
# motivo: no se deducen. Se comprobaron con el catálogo de forjados del IVE
# (v04.00) y el BDCatalogo de la Herramienta Unificada; con ellas, las U que
# calcula la biblioteca del Ministerio coinciden con las que declara el IVE.

#: notación del catálogo → notación de la biblioteca (sobre el nombre plano)
_NOTACION = ((re.compile(r"\s+menor\s+que\s+"), " < "),
             (re.compile(r"\s+mayor\s+que\s+"), " > "),
             (re.compile(r"\s*kg/m3$"), ""),
             (re.compile(r"\s*-\s*canto\s+"), " -canto "))

#: entrevigado del catálogo → denominación de la biblioteca
_ENTREVIGADOS = {
    "ceramico": "entrevigado ceramico",
    "hormigon": "entrevigado de hormigon",
    "h. aligerado": "entrevigado de hormigon aligerado",
    "eps mecanizado enrasado": "entrevigado de eps mecanizado enrasado",
    "eps moldeado enrasado": "entrevigado de eps moldeado enrasado",
    "eps moldeado descolgado": "entrevigado de eps moldeado descolgado",
    "recuperable": "sin entrevigado",
}
_ENTREVIGADO = re.compile(r"^(fu|fr) entrevigado (" + "|".join(re.escape(k) for k in _ENTREVIGADOS)
                          + r") (\d+) mm$")

#: (patrón sobre el nombre plano, nombre plano en la biblioteca, motivo)
EQUIVALENCIAS = (
    (re.compile(r"^hormigon armado$"), "hormigon armado 2300 < d < 2500",
     "misma conductividad (2,3); el catálogo da ρ 2300, en el límite del intervalo"),
    # Losa maciza: con λ 2,5 del Ministerio la U coincide con la declarada
    # (el catálogo escribe ρ 2400 pero calcula con la losa de d = 2500).
    (re.compile(r"^losa ha (\d+) mm$"), r"losama\1",
     "losa maciza de hormigón del mismo canto (λ 2,5; reproduce la U declarada)"),
    (re.compile(r"^losa ha (\d+) mm$"), "hormigon armado d > 2500",
     "losa maciza sin ese canto en el Ministerio: hormigón armado de la misma λ 2,5"),
    # Losa alveolar: la densidad coincide con la «con capa de compresión». El
    # catálogo calcula la U con su propia resistencia tabulada («T»): difiere
    # entre un 0,2 % y un 3 %, y prevalece la del Ministerio.
    (re.compile(r"^losa alveolar (\d+) mm$"), r"losaalv\1cc",
     "losa alveolar con capa de compresión del mismo canto (misma densidad)"),
    (re.compile(r"^pavimento baldosa terrazo$"), "piedra artificial",
     "mismos λ, ρ y μ (terrazo = piedra artificial)"),
    (re.compile(r"^polietileno baja densidad$"), "polietileno baja densidad [ldpe]",
     "misma denominación sin la sigla"),
    # No está en el BDCatalogo: sí en la librería genérica de CALENER-GT
    # (BIBLIOTECAHE complementar LibreriaMatCALENERGT.bdc), con la misma λ.
    (re.compile(r"^lana mineral\. impacto 0,0(\d\d) w/mk$"), r"lana mineral mw\1",
     "lana mineral de la misma conductividad (librería de CALENER-GT)"),
)


#: canto de un forjado de la biblioteca: «fu entrevigado ceramico -canto 250 mm»
_CANTO = re.compile(r"^(.* -canto )(\d+)( mm)$")


def interpolacion(material: str, termica: dict | None):
    """(nombre, material, motivo) de un forjado de canto intermedio, o None.

    La biblioteca del Ministerio da los forjados unidireccionales y reticulares
    por cantos (250, 300, 350…). Para un canto que no tiene (p. ej. 270 mm) se
    interpola **linealmente la resistencia** entre los dos cantos vecinos del
    mismo forjado y entrevigado; no se extrapola. El material resultante se
    añade a la biblioteca del usuario, con el nombre del Ministerio, el canto y
    la marca «interpolado»."""
    if not termica:
        return None
    m = _ENTREVIGADO.match(_forma(material))
    if not m:
        return None
    serie = f"{m.group(1)} {_ENTREVIGADOS[m.group(2)]} -canto "
    canto = int(m.group(3))
    vecinos = {}
    for nombre, datos in termica.get("materiales", {}).items():
        c = _CANTO.match(_forma(nombre))
        lam = datos.get("conductividad")
        if c and c.group(1) == serie and isinstance(lam, (int, float)) and lam > 0:
            vecinos.setdefault(int(c.group(2)), []).append((nombre, datos))
    if any(len(v) > 1 for v in vecinos.values()) or canto in vecinos:
        return None
    abajo = [c for c in vecinos if c < canto]
    arriba = [c for c in vecinos if c > canto]
    if not abajo or not arriba:
        return None
    c1, c2 = max(abajo), min(arriba)
    (n1, d1), = vecinos[c1]
    (n2, d2), = vecinos[c2]
    r1, r2 = c1 / 1000.0 / d1["conductividad"], c2 / 1000.0 / d2["conductividad"]
    r = r1 + (r2 - r1) * (canto - c1) / (c2 - c1)
    nombre = re.sub(rf"{c1}(\s*mm)\s*$", rf"{canto}\1", n1) + " (interpolado)"
    datos = {"grupo": "Añadidos (catálogo IVE)", "tipo": "PROPERTIES",
             "conductividad": canto / 1000.0 / r, "origen": FUENTE,
             "interpolado": [n1, n2]}
    for clave in ("densidad", "calor_especifico", "difusion_vapor"):
        a, b = d1.get(clave), d2.get(clave)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            datos[clave] = a + (b - a) * (canto - c1) / (c2 - c1)
    return nombre, datos, (f"canto {canto} mm interpolado entre «{n1}» y «{n2}» "
                           "(resistencia lineal con el canto)")


def _forma(nombre: str) -> str:
    texto = _plano(nombre)
    for patron, sustituto in _NOTACION:
        texto = patron.sub(sustituto, texto)
    return " ".join(texto.split())


def _candidatos(nombre: str) -> list[tuple[str, str, str]]:
    """[(nombre plano en la biblioteca, vía, motivo)] por orden de preferencia."""
    plano = _plano(nombre)
    forma = _forma(nombre)
    out = [(plano, "nombre", "mismo nombre")]
    if forma != plano:
        out.append((forma, "notación", "misma denominación con otra notación (‹menor que›, kg/m3)"))
    m = _ENTREVIGADO.match(forma)
    if m:
        out.append((f"{m.group(1)} {_ENTREVIGADOS[m.group(2)]} -canto {m.group(3)} mm", "tabla",
                    "mismo forjado y canto con la denominación de la biblioteca"))
    for patron, destino, motivo in EQUIVALENCIAS:
        if patron.match(forma):
            out.append((patron.sub(destino, forma), "tabla", motivo))
    return out


def _indice_materiales(termica):
    """Índice local: evita repetirlo por capa y no sobrevive a cambios de biblioteca."""
    indice = {}
    for nombre in termica.get("materiales", {}):
        indice.setdefault(_forma(nombre), []).append(nombre)
    return indice


def equivalente(material: str, termica: dict | None, *, indice=None):
    """(nombre en la biblioteca del Ministerio, vía, motivo) o (None, None, motivo).

    La vía es «nombre» (idéntico salvo tildes y mayúsculas), «notación» (la
    misma denominación escrita de otro modo) o «tabla» (equivalencia escrita
    en ``EQUIVALENCIAS`` o en ``_ENTREVIGADOS``)."""
    if not termica:
        return None, None, "sin biblioteca del Ministerio"
    if indice is None:
        indice = _indice_materiales(termica)
    for clave, via, motivo in _candidatos(material):
        hallados = indice.get(clave, [])
        if len(hallados) == 1:
            return hallados[0], via, motivo
        if len(hallados) > 1:
            return None, None, "varios materiales del Ministerio con ese nombre; no se elige ninguno"
    return None, None, "sin equivalente en la biblioteca del Ministerio"


#: condición del forjado → (Rsi, Rse o Rsi del otro lado, propiedad del IVE)
CONDICIONES_FORJADO = {
    "exterior, flujo descendente": (0.17, 0.04, "TransmitanciaTermicaEspacioExteriorFlujoDescendente"),
    "no habitable, flujo ascendente": (0.10, 0.10,
                                       "TransmitanciaTermicaEspacioNoHabitableFlujoAscendente"),
    "no habitable, flujo descendente": (0.17, 0.17,
                                        "TransmitanciaTermicaEspacioNoHabitableFlujoDescendente"),
}


def _resistencia(capa, fila, termica):
    """(R de la capa, origen) con el Ministerio; si no hay equivalente, con la
    conductividad declarada por el catálogo (origen «catálogo»)."""
    if fila["ministerio"]:
        from .biblioteca_termica import resistencia_capa
        return resistencia_capa(termica, fila["ministerio"], capa["espesor"]), "Ministerio"
    if fila.get("interpolado"):
        return capa["espesor"] / fila["interpolado"]["material"]["conductividad"], "interpolación"
    lam = capa["propiedades"].get("ThermalConductivity")
    if isinstance(lam, (int, float)) and lam > 0:
        return capa["espesor"] / lam, "catálogo"
    raise ValueError(f"«{capa['material']}» sin equivalente en el Ministerio ni conductividad")


def contrastar(sol: dict, termica: dict | None) -> dict:
    """Contraste de una solución con la biblioteca térmica del Ministerio.

    Devuelve ``{"capas": [...], "u_catalogo", "u_ministerio", "u_forjado",
    "avisos"}``. Cada capa indica el material equivalente del Ministerio (o
    None), la vía de la equivalencia y las diferencias; prevalece siempre el
    del Ministerio. En los forjados, ``u_forjado`` da la U en las tres
    condiciones que declara el catálogo, calculada con el Ministerio."""
    out = {"capas": [], "u_catalogo": sol.get("comunes", {}).get("ThermalTransmitance"),
           "u_ministerio": None, "u_forjado": {}, "avisos": []}
    if not termica:
        out["avisos"].append("Sin biblioteca térmica del Ministerio (BIBLIOTECAHE importar): "
                             "no se puede contrastar")
        return out
    completas = True
    indice = _indice_materiales(termica)
    for capa in sol["capas"]:
        nombre, via, motivo = equivalente(capa["material"], termica, indice=indice)
        fila = {"material": capa["material"], "espesor": capa["espesor"], "ministerio": nombre,
                "via": via, "motivo": motivo, "diferencias": []}
        if nombre is None:
            interpolado = interpolacion(capa["material"], termica)
            if interpolado:
                fila.update(interpolado={"nombre": interpolado[0], "material": interpolado[1]},
                            via="interpolación", motivo=interpolado[2])
            completas = False
            if motivo.startswith("varios"):
                out["avisos"].append(f"«{capa['material']}»: {motivo}")
        else:
            m = termica["materiales"][nombre]
            for clave_ive, clave_he, simbolo in _CONTRASTE:
                a, b = capa["propiedades"].get(clave_ive), m.get(clave_he)
                if isinstance(a, (int, float)) and isinstance(b, (int, float)) and _difiere(a, b):
                    fila["diferencias"].append(f"{simbolo} {a:g} (catálogo) ≠ {b:g} (Ministerio)")
            if fila["diferencias"]:
                out["avisos"].append(f"«{capa['material']}»: " + "; ".join(fila["diferencias"])
                                     + "; prevalece el Ministerio")
        out["capas"].append(fila)
    if completas and sol.get("familia") in ("FC", "PT"):
        from .biblioteca_termica import u_opaco
        try:
            out["u_ministerio"] = u_opaco(termica, [(f["ministerio"], f["espesor"])
                                                    for f in out["capas"]])
        except (KeyError, ValueError) as exc:
            out["avisos"].append(f"U con el Ministerio no calculable: {exc}")
    if sol.get("familia") == "FJ":
        _u_forjado(sol, out, termica)
    uc, um = out["u_catalogo"], out["u_ministerio"]
    if isinstance(uc, (int, float)) and isinstance(um, (int, float)) and abs(uc - um) > 0.005:
        out["avisos"].append(f"U = {um:.2f} W/m²K con el Ministerio y {uc:.2f} declarada por el "
                             "catálogo; prevalece la del Ministerio")
    return out


def _u_forjado(sol, out, termica):
    try:
        partes = [_resistencia(c, f, termica) for c, f in zip(sol["capas"], out["capas"])]
    except (KeyError, ValueError) as exc:
        out["avisos"].append(f"U del forjado no calculable: {exc}")
        return
    r = math.fsum(rc for rc, _o in partes)
    del_catalogo = [c["material"] for c, (_r, o) in zip(sol["capas"], partes) if o == "catálogo"]
    for condicion, (r1, r2, clave) in CONDICIONES_FORJADO.items():
        calculada = 1.0 / (r1 + r2 + r)
        declarada = sol.get("prestaciones", {}).get(clave)
        out["u_forjado"][condicion] = {"calculada": calculada, "declarada": declarada}
        # el catálogo da dos decimales: se admite la mitad de la última cifra
        if isinstance(declarada, (int, float)) and abs(calculada - declarada) > 0.0051:
            out["avisos"].append(f"U {condicion}: {calculada:.2f} W/m²K con el Ministerio y "
                                 f"{declarada:.2f} declarada; prevalece la del Ministerio")
    if del_catalogo:
        out["avisos"].append("Sin equivalente en el Ministerio, se usa la conductividad del "
                             "catálogo para: " + "; ".join(del_catalogo))
    interpolados = [f["interpolado"]["nombre"] for f in out["capas"] if f.get("interpolado")]
    if interpolados:
        out["avisos"].append("Canto interpolado entre dos del Ministerio: "
                             + "; ".join(interpolados))


def tipo_de_muro(sol: dict, nombre: str | None = None) -> dict:
    """Tipo de muro del plugin (``parameters_arq``) desde una solución FC o PT.

    Solo lleva nombres de material y espesores: las propiedades térmicas se
    toman siempre de la biblioteca del Ministerio. Las capas van en el orden
    del catálogo (de la cara exterior a la interior en las fachadas); MURO
    puede invertirlas al dibujar."""
    familia = sol.get("familia")
    categoria = FAMILIAS.get(familia, (None, None))[1]
    if categoria is None:
        raise ValueError(f"{sol['codigo']}: solo las fachadas (FC) y particiones (PT) son tipos "
                         "de muro")
    from .parameters_arq import normalise_type
    p = sol.get("prestaciones", {})
    return normalise_type({
        "name": nombre or sol["codigo"],
        "layers": [[c["espesor"], c["material"]] for c in sol["capas"]],
        "wall_category": categoria,
        "catalogo": {"codigo": sol["codigo"], "fuente": FUENTE,
                     **{destino: p[origen] for origen, destino in _PRESTACIONES_MURO if origen in p}},
        "orden_capas": "cara-dibujada" if categoria == "particion" else "exterior-interior",
        **_clase_fuego(sol, "wall"),
    })


def _clase_fuego(sol, kind):
    """La del catálogo si es una sola clase; «EI60 Silíceo EI90 Calizo» la decide el técnico."""
    from .fuego import normalizar

    try:
        return {"resistencia_fuego": normalizar(sol.get("comunes", {}).get("FireRating"), kind)}
    except ValueError:
        return {}


#: prestaciones del catálogo que acompañan al tipo de muro (informativas)
_PRESTACIONES_MURO = (("MasaSuperficial", "masa_kg_m2"), ("IndiceGlobalReduccionAcustica", "RA_dBA"))
#: prestaciones del catálogo que acompañan a la tipología (informativas)
_PRESTACIONES_FORJADO = (
    ("MasaSuperficial", "masa_kg_m2"), ("IndiceGlobalReduccionAcusticaForjado", "RA_dBA"),
    ("NivelGlobalPresionRuidoImpactosNormalizado", "Lnw_dB"), ("TipoPavimento", "pavimento"),
    ("TipoEntrevigado", "entrevigado"), ("Canto", "canto_mm"),
)
#: categoría de capa del catálogo que es el forjado estructural
_ESTRUCTURAL = "forjados"


def tipo_de_forjado(sol: dict, termica: dict | None = None, nombre: str | None = None):
    """(tipología de forjado, materiales que faltan) desde una solución FJ.

    Cada capa lleva el nombre del material **del Ministerio** cuando hay
    equivalente (así la U del modelo se calcula con él); si es un canto
    intermedio, el interpolado (``interpolacion``); si no, el del catálogo.
    ``materiales que faltan`` es ``{nombre: material o None}``: lo que hay que
    añadir a la biblioteca térmica del usuario (None si el catálogo no da λ y
    la capa queda sin datos térmicos). Las capas van de arriba (pavimento)
    abajo (techo), como en el catálogo."""
    if sol.get("familia") != "FJ":
        raise ValueError(f"{sol['codigo']}: solo los forjados (FJ) son tipologías de forjado")
    contraste = contrastar(sol, termica)
    filas = contraste["capas"] or [{"ministerio": None} for _c in sol["capas"]]
    capas, faltan, estructural = [], {}, None
    for capa, fila in zip(sol["capas"], filas):
        material = fila["ministerio"]
        if material is None and fila.get("interpolado"):
            material = fila["interpolado"]["nombre"]
            faltan[material] = fila["interpolado"]["material"]
        elif material is None:
            material = capa["material"]
            faltan[material] = material_termico(capa)
        capas.append([capa["espesor"], material])
        if estructural is None and _plano(capa["categoria"]).startswith(_ESTRUCTURAL):
            estructural = material
    p = sol.get("prestaciones", {})
    catalogo = {"codigo": sol["codigo"], "fuente": FUENTE,
                **{destino: p[origen] for origen, destino in _PRESTACIONES_FORJADO if origen in p}}
    if sol.get("comunes", {}).get("FireRating"):
        catalogo["fuego"] = sol["comunes"]["FireRating"]
    for condicion, (_r1, _r2, clave) in CONDICIONES_FORJADO.items():
        if isinstance(p.get(clave), (int, float)):
            catalogo.setdefault("U_declarada", {})[condicion] = p[clave]
    url = sol.get("documentacion", {}).get("InstruccionesMantenimiento")
    if url:
        catalogo["mantenimiento"] = url
    from .tipologias import normalizar
    tipo = normalizar("forjado", {
        "name": nombre or sol["codigo"], "slab_kind": "forjado", "layers": capas,
        "material": estructural or max(capas)[1],
        "descripcion": f"{sol['nombre']} — {FUENTE}; capas de arriba abajo, pavimento incluido",
        "catalogo": catalogo, "orden_capas": "superior-inferior", **_clase_fuego(sol, "slab"),
    })
    return tipo, faltan


def material_termico(capa: dict) -> dict | None:
    """Material de la biblioteca térmica del usuario con los datos del catálogo,
    para una capa sin equivalente en el Ministerio; None si le falta λ."""
    p = capa["propiedades"]
    lam = p.get("ThermalConductivity")
    if not isinstance(lam, (int, float)) or lam <= 0:
        return None
    datos = {"grupo": "Añadidos (catálogo IVE)", "tipo": "PROPERTIES", "conductividad": lam,
             "origen": FUENTE}
    for clave_ive, clave_he, _s in _CONTRASTE[1:]:
        if isinstance(p.get(clave_ive), (int, float)):
            datos[clave_he] = p[clave_ive]
    return datos


# ------------------------------------------------------------------- orden

def _resumen(bib) -> str:
    cuenta = {}
    for s in bib["soluciones"].values():
        cuenta[s["familia"] or "otras"] = cuenta.get(s["familia"] or "otras", 0) + 1
    return ", ".join(f"{v} {k}" for k, v in sorted(cuenta.items())) or "ninguna solución"


def _num(v, d=2):
    return "—" if not isinstance(v, (int, float)) else f"{v:.{d}f}".replace(".", ",")


def _cargar_termica():
    try:
        from .biblioteca_termica import cargar as cargar_termica
        return cargar_termica()
    except (OSError, ValueError):
        return None


def _elegir_ficheros(ctx):
    try:
        from .bim_dialogs import available
        if not available(ctx):
            return None
        from PySide6.QtWidgets import QFileDialog
        from .compat import dialog_parent
        nombres, _f = QFileDialog.getOpenFileNames(
            dialog_parent(ctx), "Importar soluciones del catálogo de elementos constructivos", "",
            "IFC del catálogo (*.ifc *.zip);;Todos (*)")
        return [Path(n) for n in nombres] or None
    except (ImportError, RuntimeError, TypeError):
        return None


def catalogo_ec(ctx, *args):
    """CATALOGOEC, catálogo de elementos constructivos del usuario (fuera del dibujo):
      CATALOGOEC                        estado: fichero, orígenes y recuentos
      CATALOGOEC importar ruta [ruta…]  añade los IFC exportados (ficheros, ZIP o carpeta)
      CATALOGOEC buscar texto           soluciones por código, nombre o material
      CATALOGOEC ver CÓDIGO             capas, prestaciones y contraste con el Ministerio
      CATALOGOEC tipo CÓDIGO [nombre]   crea o actualiza un tipo de muro (FC o PT) o una
                                        tipología de forjado (FJ) del dibujo
      CATALOGOEC forjados [biblioteca]  todos los forjados FJ como tipologías del dibujo
                                        (un solo Deshacer) o de la biblioteca del usuario
      CATALOGOEC vaciar                 borra el catálogo del usuario"""
    palabras = " ".join(str(a) for a in args).strip()
    orden, _, resto = palabras.partition(" ")
    orden, resto = orden.casefold(), resto.strip()
    try:
        if orden == "importar":
            rutas = [Path(p) for p in _partes(resto)] if resto else _elegir_ficheros(ctx)
            if not rutas:
                ctx.echo("CATALOGOEC: indique los IFC exportados del catálogo, p. ej. "
                         "CATALOGOEC importar Fachadas.ifc Particiones.ifc")
                return None
            bib = importar(rutas, cargar())
            destino = guardar(bib)
            ctx.echo(f"CATALOGOEC: {_resumen(bib)} en {destino} (para todos los proyectos; "
                     "no se copia al dibujo).")
            for aviso in bib["avisos"][-5:]:
                ctx.echo("  Aviso: " + aviso)
            return bib
        if orden == "vaciar":
            ruta = ruta_usuario()
            if ruta.is_file():
                ruta.unlink()
            ctx.echo("CATALOGOEC: catálogo del usuario borrado.")
            return None
        bib = cargar()
        if bib is None:
            ctx.echo("CATALOGOEC: no hay catálogo. Exporte las soluciones en IFC desde la "
                     "aplicación del catálogo y use «CATALOGOEC importar» (el plugin no lo "
                     "distribuye).")
            return None
        if orden == "buscar":
            codigos = buscar(bib, resto)
            ctx.echo(f"CATALOGOEC: {len(codigos)} soluciones con «{resto}».")
            for c in codigos[:30]:
                s = bib["soluciones"][c]
                ctx.echo(f"  {c}  {s['denominacion']}, {_num(s['espesor'], 3)} m")
            return codigos
        if orden == "forjados":
            forjados = [s for _c, s in sorted(bib["soluciones"].items()) if s["familia"] == "FJ"]
            if not forjados:
                ctx.echo("CATALOGOEC: el catálogo no tiene forjados (FJ).")
                return None
            if resto.casefold() not in ("", "biblioteca"):
                ctx.echo("CATALOGOEC: use «CATALOGOEC forjados» o «CATALOGOEC forjados biblioteca».")
                return None
            return _crear_forjados(ctx, forjados, biblioteca=bool(resto))
        if orden in ("ver", "tipo"):
            codigo, _, nombre = resto.partition(" ")
            sol = solucion(bib, codigo)
            if sol is None:
                parecidas = buscar(bib, codigo)[:5]
                ctx.echo(f"CATALOGOEC: no existe la solución «{codigo}»."
                         + (" Parecidas: " + ", ".join(parecidas) if parecidas else ""))
                return None
            if orden == "ver":
                return _ver(ctx, sol)
            return _crear_tipo(ctx, sol, nombre.strip() or None)
        ctx.echo(f"CATALOGOEC: {ruta_usuario()}")
        ctx.echo(f"  {_resumen(bib)}; orígenes: "
                 + "; ".join(o["fichero"] for o in bib["origenes"]))
        return bib
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        ctx.echo(f"CATALOGOEC: {exc}")
        return None


def _partes(texto):
    import shlex
    try:
        return shlex.split(texto, posix=os.name != "nt")
    except ValueError:
        return texto.split()


def _ver(ctx, sol):
    ctx.echo(f"CATALOGOEC: {sol['nombre']} ({sol['clase_ifc']}), {_num(sol['espesor'], 3)} m")
    for c in sol["capas"]:
        ctx.echo(f"  {_num(c['espesor'], 3)} m  {c['material']}"
                 + (f"  [{c['hoja']}]" if c["hoja"] else ""))
    p, k = sol["prestaciones"], sol["comunes"]
    datos = [("U declarada", _num(k.get("ThermalTransmitance")) + " W/m²K"),
             ("Masa", _num(p.get("MasaSuperficial"), 0) + " kg/m²"),
             ("RA", _num(p.get("IndiceGlobalReduccionAcustica"), 1) + " dBA"),
             ("Fuego", k.get("FireRating") or "—")]
    ctx.echo("  Catálogo (informativo): " + " · ".join(f"{a} {b}" for a, b in datos))
    for r in sol["referencias_cte"]:
        ctx.echo(f"  Catálogo estatal: {r['codigo']} ({r['origen']})")
    contraste = contrastar(sol, _cargar_termica())
    for f in contraste["capas"]:
        if f["via"] not in (None, "nombre"):
            destino = f["ministerio"] or f.get("interpolado", {}).get("nombre")
            ctx.echo(f"  {f['material']} → {destino} ({f['via']}: {f['motivo']})")
    for condicion, u in contraste["u_forjado"].items():
        ctx.echo(f"  U {condicion}: {_num(u['calculada'])} W/m²K con el Ministerio "
                 f"(declarada {_num(u['declarada'])})")
    sin = [f["material"] for f in contraste["capas"]
           if f["ministerio"] is None and not f.get("interpolado")]
    if contraste["u_ministerio"] is not None:
        ctx.echo(f"  U con la biblioteca del Ministerio: {_num(contraste['u_ministerio'])} W/m²K "
                 "(prevalece)")
    if sin and contraste["capas"]:
        ctx.echo("  Sin material del mismo nombre en la biblioteca del Ministerio: " + "; ".join(sin))
    for aviso in contraste["avisos"]:
        ctx.echo("  Aviso: " + aviso)
    return {"solucion": sol, "contraste": contraste}


def _anadir_materiales(ctx, termica, faltan):
    """Añade a la biblioteca térmica del usuario los materiales que faltan
    (interpolados o con los datos del catálogo). No sustituye ninguno."""
    nuevos = {n: d for n, d in faltan.items() if d is not None
              and termica is not None and n not in termica["materiales"]}
    sin_datos = sorted(n for n, d in faltan.items() if d is None)
    if nuevos:
        from .biblioteca_termica import guardar as guardar_termica
        termica["materiales"].update(nuevos)
        guardar_termica(termica)
        ctx.echo("  Añadidos a la biblioteca térmica: " + "; ".join(sorted(nuevos)))
    elif termica is None and faltan:
        ctx.echo("  Sin biblioteca térmica (BIBLIOTECAHE importar): no se añaden materiales.")
    if sin_datos:
        ctx.echo("  Sin datos térmicos (ni en el Ministerio ni en el catálogo): "
                 + "; ".join(sin_datos))


def _crear_forjados(ctx, soluciones, nombre=None, biblioteca=False):
    """Tipologías de forjado desde soluciones FJ: al dibujo (una sola acción de
    Deshacer) o a la biblioteca de tipologías del usuario."""
    termica = _cargar_termica()
    tipos, faltan = [], {}
    for sol in soluciones:
        tipo, f = tipo_de_forjado(sol, termica, nombre if len(soluciones) == 1 else None)
        tipos.append(tipo)
        faltan.update(f)
    from . import tipologias
    if biblioteca:
        actual = tipologias.leer_biblioteca()
        nueva, informe = tipologias.combinar(actual, {"forjado": tipos}, sustituir=True)
        ruta = tipologias.escribir_biblioteca(nueva)
        ctx.echo(f"CATALOGOEC: {informe['añadidas']} forjados añadidos y "
                 f"{informe['sustituidas']} sustituidos en la biblioteca de tipologías ({ruta}).")
    else:
        from .parameters_arq import SetArchitecturalDefaults, load_defaults
        actual = load_defaults(ctx.document)
        nombres = {_plano(t["name"]) for t in tipos}
        actual["slab_types"] = [t for t in actual.get("slab_types") or []
                                if _plano(t.get("name", "")) not in nombres] + tipos
        ctx.execute(SetArchitecturalDefaults(actual))
        ctx.echo(f"CATALOGOEC: {len(tipos)} tipologías de forjado en el dibujo"
                 + (f" («{tipos[0]['name']}»)" if len(tipos) == 1 else "")
                 + "; las propiedades térmicas se toman de la biblioteca del Ministerio.")
    _anadir_materiales(ctx, termica, faltan)
    if len(soluciones) == 1:
        for aviso in contrastar(soluciones[0], termica)["avisos"]:
            ctx.echo("  Aviso: " + aviso)
    return tipos


def _crear_tipo(ctx, sol, nombre):
    if sol.get("familia") == "FJ":
        return _crear_forjados(ctx, [sol], nombre)[0]
    from .parameters_arq import SetArchitecturalDefaults, load_defaults, sort_types, layers_text
    tipo = tipo_de_muro(sol, nombre)
    actual = load_defaults(ctx.document)
    tipos = [t for t in actual["wall_types"] if t["name"].casefold() != tipo["name"].casefold()]
    actual["wall_types"] = sort_types(tipos + [tipo])
    ctx.execute(SetArchitecturalDefaults(actual))
    ctx.echo(f"CATALOGOEC: tipo «{tipo['name']}» ({tipo['wall_category']}): {layers_text(tipo)}. "
             "Las propiedades térmicas se toman de la biblioteca del Ministerio.")
    contraste = contrastar(sol, _cargar_termica())
    for aviso in contraste["avisos"]:
        ctx.echo("  Aviso: " + aviso)
    return tipo


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
crear_tipo_constructivo = _crear_tipo
