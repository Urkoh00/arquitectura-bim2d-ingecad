# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: informe exportable de justificación del CTE (HTML o CSV) a partir de las filas del panel.
"""Informe de justificación del CTE.

Convierte las filas de ``cumplimiento.evaluar`` en un documento para la
memoria del proyecto: HTML (se imprime a PDF desde el navegador y se abre en
Word o LibreOffice) o CSV (una línea por elemento, para hojas de cálculo).
No calcula nada: transcribe valores, límites, estados y alcances tal como
los da el panel, con el mismo orden. Las exigencias «NO COMPROBADO» se
listan aparte, y el informe dice que no certifica el proyecto.

Sin dependencias de Qt.
"""
import csv
import datetime
import html
import io
from pathlib import Path

from . import cumplimiento as C
from .escritura import abrir_atomico

#: Formatos por extensión del fichero de destino.
FORMATOS = {".html": "html", ".htm": "html", ".csv": "csv"}
#: Orden de los documentos del CTE en el informe.
DOCUMENTOS = ("CTE", "DB-HE", "DB-HS", "DB-SUA", "DB-SI", "DB-HR", "DB-SE", "Habitabilidad")
AVISO = ("Este informe transcribe las comprobaciones que hace el plugin Arquitectura para IngeCAD. "
         "Las exigencias sin comprobar no se dan por cumplidas y el informe no certifica el proyecto: "
         "la justificación es responsabilidad del técnico redactor.")
COLUMNAS_CSV = ("Documento", "Exigencia", "Apartado", "Estado", "Valor", "Límite", "Alcance",
                "Detalle", "Estado del detalle", "Ayuda")
COLORES = {"rojo": "#c62828", "ambar": "#b26a00", "verde": "#2e7d32", "gris": "#616161"}


def formato(ruta):
    """'html' o 'csv' según la extensión; ValueError con otra."""
    extension = Path(ruta).suffix.casefold()
    if extension not in FORMATOS:
        raise ValueError("El informe se guarda como .html o .csv")
    return FORMATOS[extension]


def cabecera(valores, *, dibujo="", version="", fecha=None):
    """Datos de identificación: [(etiqueta, texto)] del proyecto y del informe."""
    from .datos_partida import emplazamiento, zona_texto

    sitio = emplazamiento(valores["general"])
    lugar = ", ".join(p for p in (sitio["municipio"], sitio["provincia"]) if p)
    if sitio["altitud"] is not None:
        lugar += (" · " if lugar else "") + f"{sitio['altitud']:g} m de altitud".replace(".", ",")
    usos = valores.get("usos", {})
    filas = [
        ("Dibujo", Path(dibujo).name if dibujo else "Sin guardar"),
        ("Emplazamiento", lugar or "Sin indicar (PROYECTOARQ)"),
        ("Zona climática", zona_texto(valores["general"])),
        ("Uso DB-HE", str(usos.get("uso_dbhe", "")) or "Sin indicar"),
    ]
    if usos.get("uso_dbsi"):
        filas.append(("Uso DB-SI", str(usos["uso_dbsi"])))
    filas.append(("Fecha del informe", (fecha or datetime.date.today()).strftime("%d-%m-%Y")))
    if version:
        filas.append(("Plugin", f"Arquitectura para IngeCAD {version}"))
    return filas


def _por_documento(filas_panel):
    """[(documento, filas)] en el orden de DOCUMENTOS; los desconocidos, al final."""
    grupos = {}
    for f in filas_panel:
        grupos.setdefault(f["documento"], []).append(f)
    orden = [d for d in DOCUMENTOS if d in grupos] + [d for d in grupos if d not in DOCUMENTOS]
    return [(d, grupos[d]) for d in orden]


def _resumen_texto(filas_panel):
    total = C.resumen(filas_panel)
    cuenta = total["cuenta"]
    return (f"Estado global: {total['estado']} — {cuenta.get('rojo', 0)} en rojo, "
            f"{cuenta.get('ambar', 0)} en ámbar, {cuenta.get('verde', 0)} en verde, "
            f"{cuenta.get('gris', 0)} sin comprobar o sin aplicar.")


def texto_html(filas_panel, datos_cabecera):
    """Documento HTML completo, autocontenido (estilos incluidos, sin recursos externos)."""
    e = html.escape
    partes = [
        "<!DOCTYPE html>",
        '<html lang="es"><head><meta charset="utf-8">',
        "<title>Justificación del cumplimiento del CTE</title>",
        "<style>",
        "body{font-family:Arial,Helvetica,sans-serif;font-size:10.5pt;color:#212121;margin:2em}",
        "h1{font-size:16pt;margin-bottom:.2em}h2{font-size:13pt;border-bottom:1px solid #9e9e9e;"
        "margin-top:1.6em}",
        "table{border-collapse:collapse;width:100%;margin:.6em 0}",
        "th,td{border:1px solid #bdbdbd;padding:.3em .5em;text-align:left;vertical-align:top}",
        "th{background:#eeeeee}table.cabecera th{width:28%}",
        ".estado{font-weight:bold;white-space:nowrap}",
        "ul{margin:.2em 0 .2em 1.2em;padding:0}.alcance{color:#555;font-size:9.5pt}",
        ".aviso{border:1px solid #9e9e9e;padding:.6em;background:#fafafa}",
        "@media print{body{margin:1cm}h2{page-break-after:avoid}tr{page-break-inside:avoid}}",
        "</style></head><body>",
        "<h1>Justificación del cumplimiento del Código Técnico de la Edificación</h1>",
        '<table class="cabecera">',
    ]
    partes += [f"<tr><th>{e(etiqueta)}</th><td>{e(texto)}</td></tr>" for etiqueta, texto in datos_cabecera]
    partes += ["</table>", f"<p><strong>{e(_resumen_texto(filas_panel))}</strong></p>",
               f'<p class="aviso">{e(AVISO)}</p>']
    comprobadas = [f for f in filas_panel if f["estado"] != "NO COMPROBADO"]
    for documento, filas in _por_documento(comprobadas):
        partes += [f"<h2>{e(documento)}</h2>", "<table>",
                   "<tr><th>Exigencia</th><th>Apartado</th><th>Estado</th><th>Valor</th>"
                   "<th>Límite</th></tr>"]
        for f in filas:
            nombre = f["exigencia"] + (" (ayuda: no decide el estado global)" if f["ayuda"] else "")
            partes.append(
                f"<tr><td>{e(nombre)}"
                + (f'<div class="alcance">{e(f["alcance"])}</div>' if f["alcance"] else "")
                + _lista_html(f["detalle"])
                + f'</td><td>{e(f["articulo"])}</td>'
                f'<td class="estado" style="color:{COLORES[f["semaforo"]]}">{e(f["estado"])}</td>'
                f'<td>{e(f["valor"])}</td><td>{e(f["limite"])}</td></tr>')
        partes.append("</table>")
    pendientes = [f for f in filas_panel if f["estado"] == "NO COMPROBADO"]
    if pendientes:
        partes += ["<h2>Exigencias que el plugin no comprueba</h2>",
                   "<p>Deben justificarse por otros medios.</p>", "<table>",
                   "<tr><th>Documento</th><th>Exigencia</th><th>Apartado</th><th>Motivo</th></tr>"]
        partes += [f"<tr><td>{e(f['documento'])}</td><td>{e(f['exigencia'])}</td>"
                   f"<td>{e(f['articulo'])}</td><td>{e(f['alcance'])}</td></tr>" for f in pendientes]
        partes.append("</table>")
    from .normativa_fuentes import EN_TRAMITE, REVISADO, edicion

    ediciones = [x for x in (edicion(d) for d, _f in _por_documento(comprobadas)) if x]
    if ediciones:
        partes += ["<h2>Ediciones del CTE utilizadas</h2>", "<ul>", *(f"<li>{e(x)}</li>" for x in ediciones), "</ul>",
                   f'<p class="alcance">{e(EN_TRAMITE)}. Ediciones revisadas el {e(REVISADO)}.</p>']
    partes.append("</body></html>")
    return "\n".join(partes) + "\n"


def _lista_html(detalles):
    if not detalles:
        return ""
    e = html.escape
    elementos = "".join(
        f'<li>{e(d["texto"])} — <span style="color:{COLORES[C.SEMAFORO[d["estado"]]]}">'
        f'{e(d["estado"])}</span></li>' for d in detalles)
    return f"<ul>{elementos}</ul>"


def filas_csv(filas_panel):
    """Filas de la tabla CSV: una por detalle (o una por exigencia sin detalle)."""
    salida = []
    for f in filas_panel:
        base = [f["documento"], f["exigencia"], f["articulo"], f["estado"], f["valor"], f["limite"],
                f["alcance"]]
        ayuda = "sí" if f["ayuda"] else "no"
        if not f["detalle"]:
            salida.append(base + ["", "", ayuda])
        for d in f["detalle"]:
            salida.append(base + [d["texto"], d["estado"], ayuda])
    return salida


def texto_csv(filas_panel):
    """CSV con separador «;» (el de las hojas de cálculo en español)."""
    memoria = io.StringIO(newline="")
    escritor = csv.writer(memoria, delimiter=";")
    escritor.writerow(COLUMNAS_CSV)
    escritor.writerows(filas_csv(filas_panel))
    return memoria.getvalue()


def guardar(ruta, filas_panel, datos_cabecera):
    """Escribe el informe en ``ruta`` (.html o .csv) de forma atómica; devuelve el formato."""
    tipo = formato(ruta)
    if tipo == "html":
        with abrir_atomico(ruta, encoding="utf-8", newline="\n") as fichero:
            fichero.write(texto_html(filas_panel, datos_cabecera))
    else:
        with abrir_atomico(ruta) as fichero:
            fichero.write(texto_csv(filas_panel))
    return tipo


def exportar(documento, ruta, *, version=""):
    """Evalúa el documento y guarda su informe en ``ruta``: (formato, filas)."""
    from .parameters_arq import load_defaults

    filas_panel = C.evaluar(documento)
    datos = cabecera(load_defaults(documento), dibujo=str(getattr(documento, "path", "") or ""),
                     version=version)
    return guardar(ruta, filas_panel, datos), filas_panel
