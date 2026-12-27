# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera arquitectura_ingecad/radon_municipios.py desde el PDF oficial del DB-HS (apéndice B del HS 6).
"""Uso: python -I scripts/generar_radon_municipios.py DBHS.pdf [destino.py]

Cada palabra se asigna a su columna por la posición de la celda en la página y
no por el texto corrido, que mezcla las dos zonas. Necesita ``pdftotext``. Con
otra edición del DB revise ``PAGINAS`` y los nombres partidos en dos líneas.
"""
import hashlib
import html
import re
import subprocess
import sys
import textwrap
from pathlib import Path

PAGINAS = (156, 190)
#: límites de las columnas (puntos): comunidad, provincia, zona I, zona II
COLUMNAS = (189, 280, 395)
#: final de un municipio escrito en la línea siguiente de su celda: (comienzo, continuación, unión)
PARTIDOS = (("Cruïlles, Monells i Sant Sadurní de", "l'Heura", " "),
            ("Gargantilla del Lozoya y Pinilla de Bui-", "trago", ""))
#: provincia del apéndice → provincia del Anejo B del DB-HE, que es la que guarda PROYECTOARQ
PROVINCIAS = {"Las Palmas": "Palmas, Las", "Gerona / Girona": "Girona", "Lérida / Lleida": "Lleida",
              "Castellón / Castelló": "Castellón/Castelló", "Valencia / València": "Valencia/València",
              "La Coruña / A Coruña": "Coruña, A", "Orense / Ourense": "Ourense",
              "Islas Baleares / Illes Balears": "Balears, Illes", "La Rioja": "Rioja, La",
              "Álava / Araba": "Araba/Álava", "Guipúzcoa / Gipuzkoa": "Gipuzkoa", "Vizcaya / Bizkaia": "Bizkaia"}


def celdas(pdf):
    """[[comunidad, provincia, zona I, zona II]] de cada línea de la tabla."""
    texto = subprocess.run(["pdftotext", "-bbox-layout", "-f", str(PAGINAS[0]), "-l", str(PAGINAS[1]), str(pdf), "-"],
                           capture_output=True, text=True, encoding="utf-8", check=True).stdout
    salida = []
    patron = r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">(.*?)</word>'
    for pagina in re.findall(r"<page .*?</page>", texto, re.S):
        palabras = [(float(y), float(x), html.unescape(p)) for x, y, y1, p in re.findall(patron, pagina)
                    if 70 < float(y) < 790 and float(y1) - float(y) < 8.5]
        lineas = []
        for y, x, palabra in sorted(palabras):
            if not lineas or abs(lineas[-1][0] - y) >= 2.5:
                lineas.append((y, []))
            lineas[-1][1].append((x, palabra))
        for _y, linea in lineas:
            fila = ["", "", "", ""]
            for x, palabra in sorted(linea):
                i = sum(x >= limite for limite in COLUMNAS)
                fila[i] += (" " if fila[i] else "") + palabra
            salida.append(fila)
    return salida


def por_provincia(filas):
    salida, actual = {}, None
    for _comunidad, provincia, *zonas in filas:
        if provincia.startswith("Nombre"):
            continue
        if provincia:
            actual = salida.setdefault(PROVINCIAS.get(provincia, provincia), ([], []))
        for lista, nombre in zip(actual or (), zonas):
            if not nombre:
                continue
            union = next((u for a, b, u in PARTIDOS if lista and lista[-1] == a and nombre.casefold() == b.casefold()), None)
            if union is None:
                lista.append(nombre)
            else:
                lista[-1] = lista[-1].removesuffix("-") + union + nombre
    return salida


def main(pdf, destino):
    tabla = por_provincia(celdas(pdf))
    huella = hashlib.sha256(Path(pdf).read_bytes()).hexdigest()
    lineas = ["# SPDX-License-Identifier: GPL-3.0-or-later",
              "# Resumen: municipios de las zonas I y II de radón (DB-HS 6, apéndice B). Generado: no se edita a mano.",
              '"""Apéndice B del DB-HS 6: municipios por provincia y zona, tal como los escribe el documento.',
              "", "Lo escribe ``scripts/generar_radon_municipios.py`` desde el PDF oficial. Las provincias llevan el",
              'nombre del Anejo B del DB-HE. Un municipio que no está aquí no figura en el apéndice."""', "",
              f'PDF_SHA256 = "{huella}"', "#: {provincia: (zona I, zona II)}", "MUNICIPIOS = {"]
    for provincia in sorted(tabla):
        lineas.append(f'    "{provincia}": (')
        for lista in tabla[provincia]:
            # sin orden alfabético nuevo: se conserva el del documento
            trozos = textwrap.wrap("|".join(n.replace(" ", " ") for n in lista).replace("|", "| "), 104)
            trozos = [t.replace("| ", "|").replace(" ", " ") for t in trozos] or [""]
            lineas += [f"        {t!r}" for t in trozos[:-1]] + [f"        {trozos[-1]!r},"]
        lineas.append("    ),")
    lineas.append("}")
    Path(destino).write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"{len(tabla)} provincias; zona I {sum(len(v[0]) for v in tabla.values())}; "
          f"zona II {sum(len(v[1]) for v in tabla.values())}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else
         Path(__file__).resolve().parents[1] / "arquitectura_ingecad" / "radon_municipios.py")
