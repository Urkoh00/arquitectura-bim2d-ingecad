# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: coteja las tablas del CTE del código con los PDF oficiales: huella, página y cifras.
"""Uso: python scripts/comprobar_fuentes.py CARPETA_CON_LOS_PDF

Reconoce cada Documento Básico por su huella SHA-256. De cada tabla comprueba
que sus cifras están escritas en las páginas registradas: detecta erratas y
páginas cambiadas, no una cifra puesta en la fila de al lado, que es lo que
prueban los casos de ``tests``. Necesita ``pdftotext``.
"""
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(os.environ.get("INGECAD_SRC", RAIZ.parent / "ingecad"))), str(RAIZ)]


def formas(n):
    """Maneras en las que el CTE escribe un número: 2.000, 2 000, 2000; 0,5 y 0,50."""
    if float(n).is_integer():
        entero = int(n)
        miles = f"{entero:,}"
        return {str(entero), miles.replace(",", "."), miles.replace(",", " "), f"{entero},0", f"{entero},00"}
    return {f"{n:.{k}f}".replace(".", ",") for k in (1, 2, 3, 4) if abs(float(f"{n:.{k}f}") - n) < 1e-9}


def municipios_distintos(pdf, tabla):
    """Diferencias entre el apéndice B leído otra vez del PDF y la lista del código."""
    from scripts.generar_radon_municipios import celdas, por_provincia

    leida = {(p, z, n) for p, zonas in por_provincia(celdas(pdf)).items() for z, lista in enumerate(zonas) for n in lista}
    codigo = {(p, z, n) for p, zonas in tabla.items() for z, texto in enumerate(zonas) for n in texto.split("|") if n}
    return sorted(leida ^ codigo)


def main(carpeta):
    from arquitectura_ingecad import normativa_fuentes as F

    pdf = {hashlib.sha256(p.read_bytes()).hexdigest(): p for p in sorted(Path(carpeta).glob("*.pdf"))}
    fallos, textos = [], {}
    for sigla, documento in F.DOCUMENTOS.items():
        ruta = pdf.get(documento.sha256)
        print(f"{sigla}: {ruta.name if ruta else 'no está en la carpeta la edición registrada'}")
        if ruta is None:
            fallos.append(sigla)
            continue
        textos[sigla] = subprocess.run(["pdftotext", "-layout", str(ruta), "-"], capture_output=True, text=True, encoding="utf-8",
                                       check=True).stdout.split("\f")
    for tabla in F.TABLAS:
        if tabla.documento not in textos:
            continue
        if tabla.codigo == "radon_municipios:MUNICIPIOS":
            faltan = municipios_distintos(pdf[F.DOCUMENTOS[tabla.documento].sha256], F.valor(tabla))
            print(f"  {'FALTAN ' + str(faltan[:10]) if faltan else 'bien'}  {tabla.documento} {tabla.apartado} · {tabla.codigo}")
            fallos += faltan
            continue
        texto = " ".join(textos[tabla.documento][p - 1] for p in tabla.paginas)
        faltan = [n for n in sorted(F.numeros(F.valor(tabla)))
                  if not any(re.search(rf"(?<![\d,.]){re.escape(f)}(?![\d]|[,.]\d)", texto) for f in formas(n))]
        print(f"  {'FALTAN ' + str(faltan) if faltan else 'bien'}  {tabla.documento} {tabla.apartado} · {tabla.codigo}")
        if faltan:
            fallos.append(tabla.codigo)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
