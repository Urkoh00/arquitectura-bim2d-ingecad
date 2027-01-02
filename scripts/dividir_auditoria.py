# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: divide la AUDITORIA en partes de hasta 1,4 MB cortando entre ficheros, con cabecera e índice SHA-256.
# Uso: python scripts/dividir_auditoria.py AUDITORIA_FUENTES_vX.md CARPETA_SALIDA X
import hashlib, sys
from pathlib import Path
origen, salida, version = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
MAX = 1_400_000
texto = origen.read_text(encoding='utf-8')
lineas = texto.splitlines(keepends=True)
inicio = next(i for i, l in enumerate(lineas) if l.startswith('## `'))
preambulo = ''.join(lineas[:inicio])
bloques, actual = [], []
for l in lineas[inicio:]:
    if l.startswith('## ') and actual:
        bloques.append(''.join(actual)); actual = []
    actual.append(l)
bloques.append(''.join(actual))
def nombre(b): return b.splitlines()[0][3:].strip()
partes, cuerpo, tam = [], [], 0
for b in bloques:
    n = len(b.encode('utf-8'))
    assert n < MAX - 20000, (nombre(b), n)
    if cuerpo and tam + n > MAX - 20000:
        partes.append(cuerpo); cuerpo, tam = [], 0
    cuerpo.append(b); tam += n
partes.append(cuerpo)
total = len(partes)
assert ''.join(''.join(p) for p in partes) == ''.join(bloques)
salida.mkdir(parents=True, exist_ok=True)
huellas = []
for i, p in enumerate(partes, 1):
    contenido = [nombre(b) for b in p]
    cab = (f"# ARQBIM-CTEX v{version} — Fuentes para auditoría · parte {i} de {total}\n\n"
           f"Esta parte es un trozo de `AUDITORIA_FUENTES_v{version}.md`, cortado siempre entre ficheros "
           f"(ningún fichero queda partido). Contiene {len(contenido)} ficheros, de {contenido[0]} a {contenido[-1]}. "
           f"El índice completo y la explicación del conjunto están en la parte 0. "
           f"Audite cada parte sabiendo que el resto del código existe en las demás partes.\n\n")
    ruta = salida / f"AUDITORIA_FUENTES_v{version}_parte_{i:02d}_de_{total:02d}.md"
    ruta.write_text(cab + ''.join(p), encoding='utf-8')
    huellas.append((ruta.name, hashlib.sha256(ruta.read_bytes()).hexdigest(), ruta.stat().st_size, contenido[0], contenido[-1]))
cero = salida / f"AUDITORIA_FUENTES_v{version}_parte_00_de_{total:02d}_indice.md"
tabla = "\n".join(f"| {n} | {a} … {z} | {t/1e6:.2f} MB | `{h}` |" for n, h, t, a, z in huellas)
cero.write_text(
    f"# ARQBIM-CTEX v{version} — Fuentes para auditoría · parte 0: guía e índice\n\n"
    f"El fichero completo (`AUDITORIA_FUENTES_v{version}.md`, {origen.stat().st_size/1e6:.2f} MB, SHA-256 "
    f"`{hashlib.sha256(origen.read_bytes()).hexdigest()}`) se ha dividido en {total} partes para poder cargarlo. "
    "Cargue primero esta parte y después las demás en orden. Unidas sin sus cabeceras, reproducen el original byte a byte.\n\n"
    "| Parte | Ficheros | Tamaño | SHA-256 |\n|---|---|---|---|\n" + tabla + "\n\n---\n\n" + preambulo,
    encoding='utf-8')
for n, h, t, a, z in [(cero.name, hashlib.sha256(cero.read_bytes()).hexdigest(), cero.stat().st_size, '', '')] + huellas:
    print(f"{h}  {n}  {t}")
