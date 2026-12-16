# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: PROYECTOARQ, asistente de datos de partida (emplazamiento, zona, norte, usos y cara exterior).
"""Orden PROYECTOARQ: reúne los datos de partida de las comprobaciones del CTE.

La ficha (``bim_dialogs.proyecto_dialog``) y la variante textual
(``-PROYECTOARQ``, en ``linea_configuracion``) escriben lo mismo con
``parameters_arq.guardar_parametros``: un solo Deshacer. Al terminar se
informa de lo que sigue pendiente, incluidos los muros de envolvente cuya
cara exterior no se ha podido resolver (CARAEXTERIOR los fija).
"""
from .compat import require_document


def resumen(ctx, valores=None):
    """Escribe en la línea de órdenes el estado de los datos de partida."""
    from . import datos_partida as DP
    from .parameters_arq import load_defaults

    documento = require_document(ctx)
    valores = valores or load_defaults(documento)
    general = valores['general']
    sitio = DP.emplazamiento(general)
    lugar = ', '.join(x for x in (sitio['municipio'], sitio['provincia']) if x) or 'sin indicar'
    ctx.echo(f"PROYECTOARQ: emplazamiento {lugar}"
             + (f", {sitio['altitud']:g} m" if sitio['altitud'] is not None else ''))
    ctx.echo(f"  Zona climática: {DP.zona_texto(general)}; norte {general.get('norte', 0.0):g}°")
    ctx.echo(f"  Radón (DB-HS 6): {DP.radon_texto(sitio['provincia'], sitio['municipio'])}")
    u = valores['usos']
    ctx.echo(f"  Usos: certificado {u['tipo_edificio_cee']}; DB-HE {u['uso_dbhe']}; DB-SI {u['uso_dbsi']}")
    for texto in DP.pendientes(valores):
        ctx.echo('  Pendiente: ' + texto)
    try:
        from .cara_exterior import diagnosticar, recuento
        filas = diagnosticar(documento.doc)
    except (ValueError, KeyError, TypeError) as error:
        ctx.echo(f'  Cara exterior de los muros: no se pudo comprobar ({error})')
        return
    if filas:
        ctx.echo('  Cara exterior de los muros de envolvente: ' + recuento(filas))
        if any(f['lado'] is None for f in filas):
            ctx.echo('  Use CARAEXTERIOR para resolver los muros pendientes.')


def proyecto_arq(ctx, *args):
    from .bim_dialogs import available
    from .parameters_arq import guardar_parametros, load_defaults

    try:
        actual = load_defaults(require_document(ctx))
        if not available(ctx):
            resumen(ctx, actual)
            ctx.echo('PROYECTOARQ: la ficha requiere una ventana; use -PROYECTOARQ por texto.')
            return
        from .bim_dialogs import proyecto_dialog
        nuevo = proyecto_dialog(ctx, actual)
        if nuevo is None:
            ctx.echo('PROYECTOARQ: sin cambios.')
            return
        guardar_parametros(ctx, nuevo)
        resumen(ctx, nuevo)
    except ValueError as error:
        ctx.echo(f'PROYECTOARQ: {error}')
