# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera arquitectura_ingecad/zonas_municipios.py desde el documento reconocido CTE-DR-052/16 (Extremadura).
"""Uso: python -I scripts/generar_zonas_extremadura.py 03_Documento_CTE-DR-052_16.pdf [destino.py]

Lee el «Mapa y listado de zonas climáticas» (páginas 6 a 9 del PDF; 5 a 8 en su numeración): tres columnas de
«municipio zona» por línea, Badajoz y después Cáceres. Necesita ``pdftotext``.
Comprueba que salgan los 387 municipios que dice el documento.
"""
import hashlib
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

PAGINAS = (6, 9)
TOTAL = 387
PROVINCIAS = ("Badajoz", "Cáceres")


def municipios(pdf):
    """{provincia: [(municipio, zona)]} en el orden del documento."""
    texto = subprocess.run(["pdftotext", "-layout", "-f", str(PAGINAS[0]), "-l", str(PAGINAS[1]), str(pdf), "-"],
                           capture_output=True, text=True, encoding="utf-8", check=True).stdout
    texto = unicodedata.normalize("NFC", texto)
    salida, actual = {p: [] for p in PROVINCIAS}, None
    for linea in texto.splitlines():
        cabecera = linea.strip().casefold()
        for provincia in PROVINCIAS:
            if cabecera == provincia.casefold():
                actual = provincia
        if actual is None or "Página" in linea:
            continue
        for caso in re.finditer(r"(\S(?:.*?\S)?)\s+([A-E][1-4])(?=\s|$)", linea):
            salida[actual].append((caso[1].strip(), caso[2]))
    cuenta = sum(map(len, salida.values()))
    if cuenta != TOTAL:
        raise SystemExit(f"Salen {cuenta} municipios y el documento dice {TOTAL}: revise PAGINAS")
    return salida


def escribir(pdf, destino):
    datos = municipios(pdf)
    huella = hashlib.sha256(Path(pdf).read_bytes()).hexdigest()
    lineas = [
        "# SPDX-License-Identifier: GPL-3.0-or-later",
        "# Resumen: zona climática de cada municipio de Extremadura (documento reconocido CTE-DR-052/16). "
        "Generado: no se edita a mano.",
        '"""Zonificación climática de Extremadura por municipios, documento reconocido del CTE 052-16',
        "(resolución de 28-07-2021). DB-HE, apartado 4: una comunidad autónoma puede fijar la zona por",
        "municipio, y entonces prevalece sobre la tabla a del Anejo B.",
        "",
        'Lo escribe ``scripts/generar_zonas_extremadura.py`` desde el PDF oficial."""',
        "",
        f'PDF_SHA256 = "{huella}"',
        'FUENTE = "CTE-DR-052/16, Zonificación climática de Extremadura por municipios"',
        'REFERENCIA = "DR-052/16"',
        "#: {provincia del Anejo B: {municipio como lo escribe el documento: zona}}",
        "MUNICIPIOS = {",
    ]
    for provincia, lista in datos.items():
        lineas.append(f"    {provincia!r}: {{")
        lineas += [f"        {nombre!r}: {zona!r}," for nombre, zona in lista]
        lineas.append("    },")
    lineas.append("}")
    Path(destino).write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return sum(map(len, datos.values()))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    destino = sys.argv[2] if len(sys.argv) == 3 else Path(__file__).resolve().parents[1] / "arquitectura_ingecad" / "zonas_municipios.py"
    print(escribir(sys.argv[1], destino), "municipios en", destino)
