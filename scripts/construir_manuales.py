# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: construye Word, PDF y Markdown del mismo manual, con figuras y recursos reproducibles.
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile


ESTILOS = '''
@page { size: A4; margin: 18mm 16mm; }
body { font: 10pt "DejaVu Sans", sans-serif; line-height: 1.4; color: #202b36; }
h1 { font-size: 23pt; color: #174e6b; }
h2 { font-size: 15pt; color: #174e6b; margin-top: 1.5em; break-after: avoid; }
h3 { font-size: 12pt; break-after: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 8pt; }
th, td { border: 0.3pt solid #bacbd4; padding: 4pt; vertical-align: top; }
th { background: #e9f1f5; }
tr, figure { break-inside: avoid; }
img { max-width: 100%; max-height: 170mm; object-fit: contain; }
figcaption { font-size: 8pt; color: #526977; }
pre, code { font: 8pt "DejaVu Sans Mono", monospace; overflow-wrap: anywhere; }
pre { white-space: pre-wrap; background: #f0f3f5; padding: 8pt; }
a { color: #075783; overflow-wrap: anywhere; }
#TOC { page-break-after: always; font-size: 9pt; }
'''


def imprimir_pdf(html, salida, titulo):
    # Este navegador construye solo el libro. Los planos siguen saliendo de
    # PRINT en IngeCAD; no hay otro exportador de la geometría del edificio.
    from playwright.sync_api import sync_playwright

    navegador = next(filter(None, map(shutil.which, (
        'chromium', 'chromium-browser', 'google-chrome'))), None)
    if not navegador:
        raise RuntimeError('El constructor de documentación requiere Chromium')
    with sync_playwright() as controlador:
        browser = controlador.chromium.launch(
            executable_path=navegador, headless=True,
            args=['--no-sandbox', '--disable-dev-shm-usage'])
        try:
            pagina = browser.new_page()
            # Pandoc ya ha incrustado las figuras y estilos. Renderizar ese
            # contenido no requiere acceso del navegador a rutas locales.
            pagina.set_content(html.read_text(), wait_until='load')
            pagina.evaluate('document.fonts.ready')
            pagina.evaluate('(titulo) => document.title = titulo', titulo)
            pagina.pdf(path=str(salida), format='A4', prefer_css_page_size=True,
                       print_background=True, display_header_footer=True,
                       header_template='<span></span>',
                       footer_template='<div style="font:8px sans-serif;width:100%;text-align:center">'
                                       '<span class="pageNumber"></span> / '
                                       '<span class="totalPages"></span></div>')
        finally:
            browser.close()


def construir(salida):
    raiz = Path(__file__).resolve().parents[1]
    version = re.search(r'_VERSION = "([^"]+)"',
                        (raiz / 'arquitectura_ingecad/__init__.py').read_text()).group(1)
    manual = raiz / 'docs/MANUAL.md'
    contenido = manual.read_text()
    if f'versión **{version}**' not in contenido:
        raise ValueError('El manual no corresponde a la versión que se va a entregar')
    pandoc = shutil.which('pandoc')
    if not pandoc:
        raise RuntimeError('La construcción del manual requiere Pandoc; no es una dependencia del plugin')
    salida = Path(salida).resolve()
    salida.mkdir(parents=True, exist_ok=True)
    nombre = 'Manual_Arquitectura_Ingecad_v' + version
    recursos = re.findall(r'!\[[^\]]*\]\((figuras/[^)]+)\)', contenido)
    for recurso in recursos:
        if not (raiz / 'docs' / recurso).is_file():
            raise ValueError('Figura ausente en el manual: ' + recurso)
    docx = salida / (nombre + '.docx')
    pdf = salida / (nombre + '.pdf')
    md = salida / (nombre + '.md')
    md.write_text(contenido)
    argumentos = [pandoc, str(manual), '--from', 'gfm', '--resource-path', str(raiz / 'docs'),
                  '--toc', '--metadata', 'title=Arquitectura para IngeCAD e IngeTrazo ' + version,
                  '--metadata', 'author=Urkoh00', '--metadata', 'lang=es-ES']
    subprocess.run([*argumentos, '--output', str(docx)], check=True)
    with tempfile.TemporaryDirectory(prefix='arq-manual-') as temporal:
        carpeta = Path(temporal)
        css = carpeta / 'manual.css'
        css.write_text(ESTILOS)
        html = carpeta / 'manual.html'
        subprocess.run([*argumentos, '--standalone', '--embed-resources', '--css', str(css),
                        '--output', str(html)], check=True)
        imprimir_pdf(html, pdf, 'Arquitectura ' + version)
    if not pdf.read_bytes().startswith(b'%PDF'):
        raise RuntimeError('El constructor no ha producido un PDF válido')
    paquete = salida / (nombre + '_recursos.zip')
    with zipfile.ZipFile(paquete, 'w', zipfile.ZIP_DEFLATED) as archivo:
        archivo.write(md, md.name)
        for recurso in sorted(set(recursos)):
            archivo.write(raiz / 'docs' / recurso, recurso)
    return {'version': version, 'figuras': len(recursos),
            'archivos': [str(p) for p in (docx, pdf, md, paquete)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', default='dist')
    argumentos = parser.parse_args()
    print(json.dumps(construir(argumentos.salida), ensure_ascii=False))


if __name__ == '__main__':
    main()
