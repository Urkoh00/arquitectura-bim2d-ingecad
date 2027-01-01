# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: lectura de bases de precios y escritura de mediciones en formato BC3 (FIEBDC-3).
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Formato BC3 (FIEBDC-3), sin modelo ni interfaz.

Se leen los registros ~V, ~C, ~D, ~Y y ~T, que bastan para buscar partidas; los
demás se ignoran. Se escriben ~V, ~K, ~C, ~D, ~T y ~M. El plugin no escribe
precios: el campo queda vacío para que lo rellene el programa de presupuestos.
"""
from __future__ import annotations

import re
import zipfile
from collections import namedtuple
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

VERSION = "FIEBDC-3/2020"
MAXIMO = 400 * 1024 * 1024                           # bytes de una base, también descomprimida
MAX_CODIGO, MAX_RESUMEN = 20, 64
CODIFICACIONES = {"850": "cp850", "437": "cp437", "ANSI": "cp1252", "UTF-8": "utf-8", "UTF8": "utf-8"}
_CODIGO = re.compile(r"[A-Za-z0-9ñÑ.$%&_#-]{1,20}")
#: cómo escriben las bases cada unidad que sabe medir el plugin
UNIDADES = {"m2": ("m2", "m²"), "m3": ("m3", "m³"), "m": ("m", "ml", "m.", "ml."), "ud": ("ud", "u", "un", "ud.", "u.", "uds", "pza"),
            "kg": ("kg", "kg.")}
#: palabras con las que una base nombra lo que se quita
DERRIBO = ("demolic", "levantad", "retirada", "desmontaje", "desmontad", "apertura", "picado")
Concepto = namedtuple("Concepto", "codigo unidad resumen tipo")
Capitulo = namedtuple("Capitulo", "codigo resumen partidas")
Partida = namedtuple("Partida", "codigo unidad resumen texto lineas")
#: una línea de medición; las dimensiones que no cuentan son None
Linea = namedtuple("Linea", "comentario guid uds largo ancho alto")


def unidad(texto):
    """Unidad del plugin que corresponde a la escrita en la base, o None."""
    limpia = str(texto or "").strip().lower()
    return next((u for u, formas in UNIDADES.items() if limpia in formas), None)


def _clave(codigo):
    return codigo.rstrip("#")


class Base:
    """Conceptos, textos y capítulos de una base. Los códigos van sin las almohadillas finales."""

    def __init__(self, contenido):
        self.conceptos, self.textos, self.hijos, self.capitulos, raiz = {}, {}, {}, set(), None
        self.version, self._partidas, self._indice = "", None, None
        for tipo, campos in _registros(contenido):
            if tipo == "V":
                self.version = (campos[1] if len(campos) > 1 else "").split("\\")[0].strip()
            elif tipo == "C" and len(campos) >= 3:
                codigo = campos[0].split("\\")[0].strip()
                if not codigo:
                    continue
                clave = _clave(codigo)
                if codigo.endswith("##"):
                    raiz = clave
                elif codigo.endswith("#"):
                    self.capitulos.add(clave)
                self.conceptos[clave] = Concepto(clave, campos[1].strip(), " ".join(campos[2].split()),
                                                 campos[5].strip() if len(campos) > 5 else "")
            elif tipo in "DY" and len(campos) >= 2:
                partes = campos[1].split("\\")
                self.hijos.setdefault(_clave(campos[0].strip()), []).extend(_clave(p.strip()) for p in partes[::3] if p.strip())
            elif tipo == "T" and len(campos) >= 2:
                self.textos[_clave(campos[0].strip())] = campos[1].strip()
        if not self.conceptos:
            raise ValueError("El fichero no tiene conceptos BC3 (~C)")
        self.capitulo = self._arbol(raiz)

    def _arbol(self, raiz):
        """{partida: capítulo}. Una partida cuelga de un capítulo y no es capítulo.

        Hay bases cuyo primer nivel son letras que separan edificación, urbanización, precios simples…: en ellas el
        capítulo es el segundo nivel (E06, E07…)."""
        subordinados = {h for c in self.capitulos for h in self.hijos.get(c, ())}
        primeros = [h for h in self.hijos.get(raiz, ()) if h in self.capitulos] if raiz is not None else []
        primeros = primeros or sorted(self.capitulos - subordinados)
        primeros = [s for p in primeros for s in (
            [h for h in self.hijos.get(p, ()) if h in self.capitulos] if len(p) == 1 else []) or [p]]
        salida = {}
        for primero in primeros:
            pendientes, vistos = [primero], set()
            while pendientes:
                actual = pendientes.pop()
                if actual in vistos:
                    continue
                vistos.add(actual)
                for hijo in self.hijos.get(actual, ()):
                    if hijo in self.capitulos:
                        pendientes.append(hijo)
                    elif hijo in self.conceptos:
                        salida.setdefault(hijo, primero)
        return salida

    @property
    def partidas(self):
        """Lo que se puede medir: unidades de obra con su descomposición. Los precios simples no lo son.

        Si ninguna se descompone, la base es solo una lista de partidas y valen todas."""
        if self._partidas is None:
            todas = self.capitulo or {c: "" for c in self.conceptos if c not in self.capitulos}
            self._partidas = {c: p for c, p in todas.items() if c in self.hijos} or todas
        return self._partidas

    def buscar(self, texto, unidades=(), maximo=200, derribo=False):
        """Partidas con todas las palabras en su código, su resumen o su texto.

        Primero las de esas unidades, las de obra nueva (o las de ``derribo``) y las que lo dicen en el resumen."""
        from .planta_recintos import llano

        if self._indice is None:
            self._indice = [(c, llano(f"{c} {self.conceptos[c].resumen}"), llano(self.textos.get(c))) for c in self.partidas]
        palabras, hallados = llano(texto).split(), []
        for codigo, resumen, largo in self._indice:
            fuera = [p for p in palabras if p not in resumen]
            if all(p in largo for p in fuera):
                c = self.conceptos[codigo]
                retira = any(p in resumen for p in DERRIBO)
                hallados.append((bool(unidades) and unidad(c.unidad) not in unidades, retira is not derribo, len(fuera), codigo))
        return [self.conceptos[h[-1]] for h in sorted(hallados)[:maximo]]


def _registros(contenido):
    """(letra, [campos]) de cada registro. Los saltos de línea dentro de un registro no lo cortan."""
    for bloque in contenido.replace("\x1a", "").split("~")[1:]:
        if len(bloque) > 1 and bloque[1] == "|":
            yield bloque[0].upper(), bloque[2:].split("|")


def _decodificar(datos):
    """El juego de caracteres lo dice el quinto campo de ~V; vacío es 850."""
    cabecera = datos[:4096].decode("latin-1")
    inicio = cabecera.find("~V|")
    campos = cabecera[inicio + 3:].split("~")[0].split("|") if inicio >= 0 else []
    juego = campos[4].split("\\")[0].strip().upper() if len(campos) > 4 else ""
    if datos.startswith(b"\xef\xbb\xbf"):
        return datos.decode("utf-8-sig", errors="replace")
    return datos.decode(CODIFICACIONES.get(juego, "cp850"), errors="replace")


def leer(ruta):
    """Base de un .bc3, o del único .bc3 de un .zip."""
    from .lectura_acotada import abrir_fichero, leer_fichero, leer_miembro

    ruta = Path(ruta)
    if not ruta.is_file():
        raise ValueError(f"No existe la base «{ruta}»")
    if ruta.stat().st_size > MAXIMO:
        raise ValueError("La base BC3 es demasiado grande")
    if ruta.suffix.lower() == ".zip":
        with abrir_fichero(ruta, MAXIMO) as fichero, zipfile.ZipFile(fichero) as paquete:
            dentro = [i for i in paquete.infolist() if i.filename.lower().endswith(".bc3")]
            if len(dentro) != 1:
                raise ValueError(f"El ZIP debe tener un solo fichero .bc3 y tiene {len(dentro)}")
            if dentro[0].file_size > MAXIMO:
                raise ValueError("La base BC3 es demasiado grande")
            datos = leer_miembro(paquete, dentro[0], MAXIMO)
    else:
        datos = leer_fichero(ruta, MAXIMO)
    if b"~C|" not in datos:
        raise ValueError("El fichero no es una base BC3")
    return Base(_decodificar(datos))


# --- escritura -------------------------------------------------------------------------


def _decimal(valor, decimales):
    return Decimal(repr(float(valor))).quantize(Decimal(1).scaleb(-decimales), ROUND_HALF_UP)


def parcial(linea):
    """Cantidad de la línea con las dimensiones tal como se escriben, a dos decimales."""
    total = _decimal(linea.uds, 2)
    for medida in (linea.largo, linea.ancho, linea.alto):
        if medida is not None:
            total *= _decimal(medida, 3)
    return total.quantize(Decimal("0.01"), ROUND_HALF_UP)


def total(lineas):
    return sum((parcial(x) for x in lineas), Decimal("0.00"))


def _texto(valor, sin_almohadilla=False):
    salida = " ".join(str(valor or "").split()).replace("|", "-").replace("\\", "/").replace("~", "-")
    return salida.replace("#", "-") if sin_almohadilla else salida


def _parrafos(valor):
    return "\r\n".join(_texto(x) for x in str(valor or "").splitlines())


def _cifra(valor, decimales):
    return "" if valor is None else str(_decimal(valor, decimales))


def escribir(obra, capitulos, programa, fecha):
    """Bytes del BC3. ``obra``: título; ``fecha``: datetime.date. Los capítulos sin partidas no se escriben."""
    capitulos, dia = [c for c in capitulos if c.partidas], fecha.strftime("%d%m%y")
    codigos = [c.codigo for c in capitulos] + [p.codigo for c in capitulos for p in c.partidas]
    if len(set(codigos)) != len(codigos):
        raise ValueError("Mediciones: hay códigos repetidos")
    for codigo in codigos:
        if not _CODIGO.fullmatch(codigo) or codigo.endswith("#"):
            raise ValueError(f"Mediciones: código «{codigo}» no válido en BC3")
    filas = [f"~V|{programa}|{VERSION}\\{fecha:%d%m%Y}|{programa}||ANSI||2||||",
             # decimales: partes iguales 2, dimensiones 3, parciales 2, rendimientos 3; importes 2
             "~K|2\\3\\2\\3\\2\\2\\2\\2\\EUR\\|0\\0\\0\\0\\0|3\\2\\\\3\\3\\\\2\\2\\2\\2\\3\\2\\2\\2\\EUR\\|",
             f"~C|OBRA##||{_texto(obra)}||{dia}|0|"]
    filas.append("~D|OBRA##|" + "".join(f"{c.codigo}#\\1\\1\\" for c in capitulos) + "|")
    for i, capitulo in enumerate(capitulos, 1):
        filas.append(f"~C|{capitulo.codigo}#||{_texto(capitulo.resumen)}||{dia}|0|")
        filas.append(f"~D|{capitulo.codigo}#|" + "".join(
            f"{p.codigo}\\1\\{total(p.lineas)}\\" for p in capitulo.partidas) + "|")
        for j, partida in enumerate(capitulo.partidas, 1):
            filas.append(f"~C|{partida.codigo}|{_texto(partida.unidad)}|{_texto(partida.resumen)}||{dia}|0|")
            if partida.texto:
                filas.append(f"~T|{partida.codigo}|{_parrafos(partida.texto)}|")
            lineas = "".join("\\{}{}\\{}\\{}\\{}\\{}\\".format(
                _texto(x.comentario, True), f"#{x.guid}" if x.guid else "", _cifra(x.uds, 2), _cifra(x.largo, 3),
                _cifra(x.ancho, 3), _cifra(x.alto, 3)) for x in partida.lineas)
            filas.append(f"~M|{capitulo.codigo}#\\{partida.codigo}|{i}\\{j}\\|{total(partida.lineas)}|{lineas}||")
    return ("\r\n".join(filas) + "\r\n").encode("cp1252", errors="replace")


def leer_mediciones(contenido):
    """{partida: (capítulo, total, [(comentario, guid, uds, largo, ancho, alto)])} de los ~M; para comprobar lo escrito."""
    salida = {}
    for tipo, campos in _registros(contenido):
        if tipo != "M":
            continue
        padre, _barra, hijo = campos[0].partition("\\")
        partes, lineas = campos[3].split("\\"), []
        for k in range(0, len(partes) - 5, 6):
            comentario, _a, guid = partes[k + 1].partition("#")
            lineas.append((comentario, guid, *(Decimal(v) if v else None for v in partes[k + 2:k + 6])))
        salida[hijo] = (padre, Decimal(campos[2]), lineas)
    return salida
