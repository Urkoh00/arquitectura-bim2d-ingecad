# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: registro único de herramientas, menús, alias, perfiles y eventos del plugin.
from __future__ import annotations

from . import version_actual

import math
import os
from collections import defaultdict
from pathlib import Path


from core.plugins import SEPARATOR, MenuItem, PluginSpec, Submenu, ToolbarItem
from tools.base import Tool
from .compat import require_document


from .legacy_support import (
    nombre_capa as _layer_name, asegurar_capas as _ensure_layers, establecer_capa as _set_layer, ejecutar_entidad as _execute_entity, distancia as _dist, punto_medio as _mid, vector_unitario as _unit, vector_perpendicular as _perp, punto_desplazado as _offset_point, angulo as _angle, girar_punto as _rotate, centroide as _centroid, anadir_linea as _add_line, anadir_circulo as _add_circle, anadir_texto as _add_text, anadir_rectangulo as _add_rect, anadir_arco_aproximado as _add_arc_approx, LAYERS, LAYER_ALIASES,
)
from .legacy_tools import (
    ContextoPregunta as _ContextoPregunta, ArchitectureTool, CapasArqTool, CapasAutoTool, MuroTool, PilarTool, Curvas3DTool, VertPolyTool, VerticesTool, AyudaArqTool, BloqueTool, BloqueTextoTool, MemoriaCarpTool, MemoriaCarpTexto, SeccionArqTool, AlzadoArqTool,
)


TOOL_CLASSES = (
    CapasArqTool, CapasAutoTool, MuroTool, PilarTool,
    BloqueTool, BloqueTextoTool, MemoriaCarpTool, MemoriaCarpTexto, SeccionArqTool, AlzadoArqTool,
    Curvas3DTool, VertPolyTool, VerticesTool,
    AyudaArqTool,
)


from .tools_v10 import MuroTool as MuroV10Tool, CarpinteriaTool, VentanaArqTool, EditarArqTool
from .columns import PilarBimTool
from .levels import niveles,asignar as asignar_nivel
from .level_layers import install_toolbar as install_level_toolbar, before_command as level_before_command
from .slab_tools import SlabTool,SlabHoleTool
from .cabinet_tools import CabinetTool
from .arq_properties import ArqPropiedadesTool

def diagnostico_arq(ctx, *args):
    # Misma lectura que UNIONESARQ y EXPORTARBIM (exchange.read_model): una sola
    # definición del modelo; la cadena heredada collect/junction_report queda retirada.
    from .exchange import read_model
    try:
        muros, pilares, huecos, avisos = read_model(require_document(ctx).doc, strict=False)
        ctx.echo(f"ARQ: {len(muros)} muros, {len(pilares)} pilares y {len(huecos)} huecos")
        for aviso in avisos:
            ctx.echo('  Aviso: '+str(aviso))
    except (ValueError,KeyError,TypeError) as err:
        ctx.echo('DIAGNOSTICOARQ: '+str(err))

from .wall_tools import DefensaTool, ParticionVirtualTool
from .wall_tools import MuroCarasTool, MuroParaleloTool, EstiraMuroTool, PivotaMuroTool, RecintoTool, DivideMuroTool, BorraTramoTool, ParteMuroTool, UnirMuroTool
from .column_tools import PilarTool as PilarPerfilesTool
from .convert_tools import LineasAMuroTool
from .superficies import SuperficiesTool
from .leyenda_cad import LeyendaTool
from .cotas import CotaMurosTool
from .curve_tools import CurvaMuroTool, MuroCurvoTool
from .opening_tools import (CarpinteriaTool as CarpinteriaArqTool, PuertaTool as PuertaArqTool,
                            VentanaTool as VentanaArqTool2, HuecoTool as HuecoArqTool, MoverCarpinteriaTool)
TOOL_CLASSES = tuple(MuroCarasTool if t.name == "MURO" else PilarPerfilesTool if t.name == "PILAR" else t for t in TOOL_CLASSES) + (SuperficiesTool, CotaMurosTool, LineasAMuroTool, MuroCurvoTool, CurvaMuroTool, CarpinteriaArqTool, PuertaArqTool, VentanaArqTool2, HuecoArqTool, EditarArqTool, ArqPropiedadesTool, MuroParaleloTool, EstiraMuroTool, PivotaMuroTool, RecintoTool, DivideMuroTool, BorraTramoTool, ParteMuroTool, UnirMuroTool, MoverCarpinteriaTool, DefensaTool, ParticionVirtualTool, LeyendaTool)

from .crear_similar import CrearSimilarTool
from .perspectiva_tools import PerspectivaTool
TOOL_CLASSES += (CrearSimilarTool, PerspectivaTool,)
from .vistas_recinto_tools import AlzadosRecintoTool, AlzadosRecintoTexto, VistasTexto
TOOL_CLASSES += (AlzadosRecintoTool, AlzadosRecintoTexto, VistasTexto)
from .cara_exterior import CaraExteriorTool
from .he_global_tools import HeGlobalTexto, HeGlobalTool
TOOL_CLASSES += (CaraExteriorTool, HeGlobalTool, HeGlobalTexto)
from .tipologias_tools import TipologiasTexto, TipologiasTool
TOOL_CLASSES += (TipologiasTool, TipologiasTexto)
from .cumplimiento_tools import CumplimientoTexto, CumplimientoTool
TOOL_CLASSES += (CumplimientoTool, CumplimientoTexto)
from .escalera_tools import EscaleraTool, EscaleraTexto
TOOL_CLASSES += (EscaleraTool, EscaleraTexto)
from .fases_tools import FaseTool, VistaFasesTool
TOOL_CLASSES += (FaseTool, VistaFasesTool)
from .ascensor_tools import AscensorTexto, AscensorTool
from .fuego_tools import FuegoTool
from .cota_vecino_tools import CotaVecinoTool
from .cota_cadena_tools import CotaCadenaTexto, CotaCadenaTool
from .cota_pendiente_tools import CotaPendienteTexto, CotaPendienteTool
TOOL_CLASSES += (CotaCadenaTool, CotaCadenaTexto, CotaPendienteTool, CotaPendienteTexto)
from .ficha_tools import FichaTexto, FichaTool
from .escalera_puntos_tools import PuntoEscaleraTool
TOOL_CLASSES += (AscensorTool, AscensorTexto, FuegoTool, CotaVecinoTool, FichaTool, FichaTexto, PuntoEscaleraTool)
from .guias_tools import GuiaTool, GuiasTool
TOOL_CLASSES += (GuiaTool, GuiasTool)
from .esquina_muros import EsquinaMuroTool
TOOL_CLASSES += (EsquinaMuroTool,)
from .isometrias import IsometriaTool
TOOL_CLASSES += (IsometriaTool,)
from .slab_tools import BordeForjadoTool
TOOL_CLASSES += (BordeForjadoTool,)
from .cubiertas_formacion_tools import CazoletaTool
TOOL_CLASSES += (CazoletaTool,)
from .rampa_tools import RampaTexto, RampaTool
TOOL_CLASSES += (RampaTool, RampaTexto)
from .bajante_tools import BajanteTexto, BajanteTool
TOOL_CLASSES += (BajanteTool, BajanteTexto)
from .datos_cte_tools import DatosCteTexto, DatosCteTool
from .seguridad_sua_tools import ClasesSuaTool
from .iluminacion_tools import IluminacionTexto, IluminacionTool
from .mediciones_tools import MedicionesTexto, MedicionesTool
TOOL_CLASSES += (MedicionesTool, MedicionesTexto)
TOOL_CLASSES += (DatosCteTool, DatosCteTexto, ClasesSuaTool, IluminacionTool, IluminacionTexto)
from .unidades_tools import UnidadUsoTool, VentilacionTool
TOOL_CLASSES += (UnidadUsoTool, VentilacionTool)
from .parcelario_tools import ParcelaTool, VerticesParcelaTool
from .curvas_tools import CurvasNivelTool
TOOL_CLASSES += (ParcelaTool, VerticesParcelaTool, CurvasNivelTool)
from .utilidades_tools import FormatoTool, SolarTool, entrada_solar
TOOL_CLASSES += (FormatoTool, SolarTool)

from .roundtrip import sincronizar_arq
from .biblioteca_termica import biblioteca_he
from .catalogo_constructivo import catalogo_ec
from .incidencias_ejecucion import ERRORES_ORDEN

def arqdiag(ctx, *args):
    """El informe se calcula una vez para el texto y la ficha de diagnóstico."""
    from .diagnostico import ejecutar
    return ejecutar(ctx, version_actual(), args, con_cuadro=True)


def arqdiag_texto(ctx, *args):
    from .diagnostico import ejecutar
    return ejecutar(ctx, version_actual(), args)

def unionesarq(ctx,*args):
    try:
        from .wall_network import RegenerateContoursCommand, sync_report
        from .compat import require_document
        from core.layers import NewLayerCommand
        doc = require_document(ctx)
        from .transactions import SafeArchitecturalCommand
        pasos = []
        if 'ARQ-MUROS' not in doc.doc.layers:
            pasos.append(NewLayerCommand('ARQ-MUROS', color=8))
        cmd = RegenerateContoursCommand()
        pasos.append(cmd)
        ctx.execute(SafeArchitecturalCommand('ARQ regenerar encuentros', pasos))
        copies, moved, groups = sync_report(cmd)
        if copies:
            ctx.echo(f'UNIONESARQ: {copies} copia(s) con identidad BIM nueva (el original conserva la suya).')
        if moved:
            ctx.echo(f'UNIONESARQ: {moved} elemento(s) con datos BIM actualizados desde la geometría CAD.')
        ctx.echo(f'UNIONESARQ: {cmd.new_count} segmentos de contorno regenerados; {groups} muro(s) seleccionables como objeto completo.')
        from .recubrimientos_pilar import avisos_ocultos_por_perfil
        ocultos = avisos_ocultos_por_perfil(cmd.avisos_recubrimiento)
        for issue in cmd.issues:
            if 'duplicado' not in issue and issue not in ocultos:
                ctx.echo('  Aviso: ' + issue)
    except ERRORES_ORDEN as exc:
        import logging
        logging.getLogger(__name__).exception('UNIONESARQ')
        ctx.echo(f'UNIONESARQ: {type(exc).__name__}: {exc}')

def configuracion_plugin() -> dict:
    """Datos del PluginSpec salvo ``id`` y ``name``, que van literales en
    ``PLUGIN = PluginSpec(...)``: el catálogo de complementos de IngeCAD los
    lee del código sin ejecutarlo."""
    from .parameters_arq import parametros_arq, tipos_muro
    from pathlib import Path
    glyph = Path(__file__).parent / "icons"
    from .quality import validar_arq
    from .parameters_arq import usos_arq
    from .bim_export import exportar_bim
    import dataclasses
    extra = {}
    # IngeCAD 0.8 hooks (asked for by this plugin), used when present; on
    # an older IngeCAD the plugin works as before (UNIONESARQ, MURO G).
    fields = {f.name for f in dataclasses.fields(PluginSpec)}
    if "reactors" in fields:
        from .reactor import ArquitecturaReactor
        from .grids import GridReactor
        from .vistas_reactor import GuiasReactor
        from .cotas_asociadas import CotasReactor
        from .cotas_exteriores import CotasExterioresReactor
        from .etiquetas import EtiquetasReactor
        from .escaleras_hueco import HuecosEscaleraReactor
        extra["reactors"] = (ArquitecturaReactor(), GridReactor(), GuiasReactor(), CotasReactor(),
                             CotasExterioresReactor(), EtiquetasReactor(), HuecosEscaleraReactor())
    if "bar_controls" in fields:
        # IngeCAD con el nivel 3 del contrato: el selector de nivel va junto a la capa
        # actual y el anfitrión lo refresca; no hacen falta barra ni temporizador.
        from core.plugins import BarControl
        from .level_layers import selector_de_nivel, refrescar_selector
        extra["api_version"] = 3
        extra["bar_controls"] = (BarControl("nivel", selector_de_nivel, refrescar_selector),)
    if "on_deactivate" in fields:
        extra["on_deactivate"] = al_desactivar
    if "on_double_click" in fields:
        from .double_click import on_double_click
        extra["on_double_click"] = on_double_click
    from .grid_tools import GridTool,RejillaTool,GridEditTool,GridColumnsTool,GridSpacingSideTool,GridDeleteTool
    from .grids import update
    from .muros_agarres import AgarresArquitectura
    agarres = AgarresArquitectura()
    extra['grip_handlers'] = {
        tipo: agarres for tipo in ('LWPOLYLINE', 'LINE', 'ARC', 'TEXT', 'HATCH', 'INSERT')
    }
    from .paleta_arq import secciones
    extra['properties_sections'] = secciones
    from .cotas_seleccion import instalar as instalar_cotas, antes as cancelar_cota
    extra['on_selection_changed'] = instalar_cotas
    from .menu_contextual import instalar as instalar_menu

    def al_seleccionar(ctx, *args):
        instalar_menu(ctx)
        return instalar_cotas(ctx, *args)
    extra['on_selection_changed'] = al_seleccionar

    def al_abrir(ctx, *args):
        install_level_toolbar(ctx, *args)
        instalar_cotas(ctx)
        instalar_menu(ctx)
        from .impresion_arq import instalar as instalar_revision_impresion
        instalar_revision_impresion(ctx)
    if "on_regen_done" in fields:
        def al_regenerar(ctx, *args):
            from .escaleras_agarres import retirar_previa
            from .compat import document_of

            documento = document_of(ctx)
            if documento is not None:
                retirar_previa(documento.doc)
            install_level_toolbar(ctx, *args)
            from .cubiertas_cad import notificar_pendientes
            notificar_pendientes(ctx)
            from .vistas_reactor import notificar
            notificar(ctx)
            instalar_cotas(ctx)
        extra["on_regen_done"] = al_regenerar
    def antes_de_orden(ctx, evento):
        cancelar_cota(ctx, evento)
        if evento in ('save', 'undo', 'close'):
            from .escaleras_agarres import retirar_previa
            from .compat import document_of
            from .incidencias_ejecucion import ERRORES_ORDEN, registrar

            try:
                documento = document_of(ctx)
                if documento is not None:
                    retirar_previa(documento.doc, restaurar=True)
            except ERRORES_ORDEN as error:
                registrar('Retirar vista previa de escalera', error)
                return 'No se pudo retirar la vista previa de escalera: ' + str(error)
        return level_before_command(ctx, evento)
    extra["on_before"] = antes_de_orden
    extra["input_filters"] = (entrada_solar,)
    from .cubiertas_tools import CubiertaTool, CubiertaTexto
    herramientas = {tool.name: tool for tool in (*TOOL_CLASSES, SlabTool,SlabHoleTool,CabinetTool,GridTool,RejillaTool,GridEditTool,GridColumnsTool,GridSpacingSideTool,GridDeleteTool,CubiertaTool,CubiertaTexto)}
    from .cubiertas_tools import CubEditarTool, CubEditarTexto, CubCsvTool, CubCsvTexto
    herramientas.update({t.name: t for t in (CubEditarTool, CubEditarTexto, CubCsvTool, CubCsvTexto)})
    from .cubiertas_estructura_tools import EstructuraCubiertaTool, EstructuraCubiertaTexto
    herramientas.update({tool.name: tool for tool in (EstructuraCubiertaTool, EstructuraCubiertaTexto)})
    from .cubiertas_huecos_tools import BuhardillaTexto, BuhardillaTool, VentanaTejadoTexto, VentanaTejadoTool
    herramientas.update({t.name: t for t in (VentanaTejadoTool, VentanaTejadoTexto, BuhardillaTool, BuhardillaTexto)})
    from .balcon_tools import BalconTexto, BalconTool
    herramientas.update({t.name: t for t in (BalconTool, BalconTexto)})
    from .obstaculo_tools import ObstaculoTexto, ObstaculoTool
    herramientas.update({t.name: t for t in (ObstaculoTool, ObstaculoTexto)})
    from .copia_plantas_tools import CopiarPlantaTool, CopiarPlantaTexto
    from .vistas_cotas_tools import CotasVistaTool
    herramientas[CotasVistaTool.name] = CotasVistaTool
    from .cotas_exteriores_tools import CotaExteriorTool
    from .etiquetas_tools import EtiquetaTool
    herramientas.update({tool.name: tool for tool in (CopiarPlantaTool, CopiarPlantaTexto, CotaExteriorTool, EtiquetaTool)})
    from .estructura_tools import EstructuraVerificarTool, EstructuraVerificarTexto
    herramientas.update({tool.name: tool for tool in (EstructuraVerificarTool, EstructuraVerificarTexto)})
    from .cubiertas_pluviales_tools import PluvialCubiertaTool, PluvialCubiertaTexto
    herramientas.update({tool.name: tool for tool in (PluvialCubiertaTool, PluvialCubiertaTexto)})
    comandos = {"SINCRONIZARARQ":sincronizar_arq,"NIVELES":niveles,"NIVELASIGNAR":asignar_nivel,"ACTUALIZAEJES":update,"EXPORTARBIM": exportar_bim, "DIAGNOSTICOARQ": diagnostico_arq, "ARQDIAG": arqdiag, "UNIONESARQ": unionesarq, "ARQVALIDAR": validar_arq, "PARAMETROSARQ": parametros_arq, "TIPOSMURO": tipos_muro, "USOSARQ": usos_arq, "BIBLIOTECAHE": biblioteca_he, "CATALOGOEC": catalogo_ec}
    from .importar_plantagen import orden as importar_planta
    comandos['ARQIMPORTAPLANTAGEN'] = importar_planta
    from .proyecto_arq import proyecto_arq
    comandos['PROYECTOARQ'] = proyecto_arq
    from .vistas_gestor import mostrar as gestor_vistas
    comandos['VISTASARQ'] = gestor_vistas
    comandos['-ARQDIAG'] = arqdiag_texto
    from .preseleccion_tools import preseleccion_he, texto as preseleccion_texto
    comandos['PRESELECCIONHE'] = preseleccion_he
    comandos['-PRESELECCIONHE'] = lambda ctx, *args: preseleccion_texto(ctx, " ".join(map(str, args)))
    from .expediente_tools import orden as expediente_arq, orden_texto as expediente_texto
    comandos['EXPEDIENTEARQ'] = expediente_arq
    comandos['-EXPEDIENTEARQ'] = expediente_texto
    from .ficha_procedimiento_simplificado import orden as ficha_energia, orden_texto as ficha_energia_texto
    comandos['FICHAENERGIA'] = ficha_energia
    comandos['-FICHAENERGIA'] = ficha_energia_texto
    from .proyecciones_tools import orden as proyecciones_arq, texto as proyecciones_texto
    comandos['PROYECCIONESARQ'] = proyecciones_arq
    comandos['-PROYECCIONESARQ'] = proyecciones_texto
    from .ayuda import textual as ayuda_texto
    comandos['-AYUDAARQ'] = ayuda_texto
    from .seleccionar_arq import orden as seleccionar_arq, texto as seleccionar_texto
    comandos['SELECCIONARQ'] = seleccionar_arq
    comandos['-SELECCIONARQ'] = seleccionar_texto
    from .linea_ordenes import crear_variantes
    herramientas.update(crear_variantes(herramientas, comandos))
    from . import perfiles
    perfil = perfiles.perfil_activo()
    herramientas, comandos = perfiles.filtrar_ordenes(herramientas, comandos, perfil)
    from .mensajes_cursor import con_mensaje_corto
    for clase in herramientas.values():
        con_mensaje_corto(clase)          # rótulo breve junto al cursor; abajo, el mensaje entero
    # Alias cortos de dos letras para las órdenes más usadas (agilidad de
    # dibujo: escribir «MP» por MUROPARALELO). add_alias del anfitrión ignora
    # el que ya use IngeCAD, así que no pisan sus alias. Solo se ofrecen los
    # de una orden disponible en el perfil.
    # Abreviaturas por defecto para las órdenes más usadas, en la mesa del PGP
    # de IngeCAD (misma sintaxis de AutoCAD). Elegidas para NO chocar con los
    # alias de IngeCAD (si chocaran, el anfitrión las ignora): lo comprueba
    # tests/test_abreviaturas.py. El usuario puede añadir o cambiar las suyas en
    # su ~/.config/IngeCAD/acad.pgp (p. ej. «MU, *MURO»), que manda sobre estas.
    _alias_cortos = {
        "MU": "MURO", "MP": "MUROPARALELO", "MC": "MUROCURVO", "CM": "CURVAMURO",
        "EM": "ESTIRAMURO", "PM": "PARTEMURO", "DM": "DIVIDEMURO",
        "UA": "UNIONESARQ", "PI": "PILAR", "CA": "CARPINTERIA", "PT": "PUERTAARQ",
        "HU": "HUECOARQ", "RC": "RECINTO", "FO": "FORJADO", "NI": "NIVELES",
        "CU": "CUBIERTAARQ", "CT": "COTAMUROS", "CX": "COTAEXTERIOR", "CN": "COPIARPLANTA", "ET": "ETIQUETAARQ", "TM": "TIPOSMURO",
        "LM": "LINEASAMURO", "EB": "EXPORTARBIM", "AV": "ARQVALIDAR",
        "EA": "EDITARARQ", "PV": "PARTICIONVIRTUAL",
        "AZ": "ALZADOARQ", "SX": "SECCIONARQ", "SU": "SUPERFICIES",
        "LY": "LEYENDAARQ", "VJ": "VENTANATEJADO", "BH": "BUHARDILLA", "BL": "BALCON", "OB": "OBSTACULOARQ", "CV": "COTASVISTA", "VC": "COTAVECINO", "FA": "FICHAARQ",
        # Los nombres de las rutinas LISP del usuario que traducen.
        "FP": "FORMATO", "SL": "SOLAR",
    }
    _disponibles = set(herramientas) | set(comandos)
    # Solo se ofrece la abreviatura si su orden está **disponible en el perfil
    # activo**: en «planos» no se ofrecen las de BIM/térmico (p. ej. EXPORTARBIM).
    alias = {a: c for a, c in _alias_cortos.items()
             if c in _disponibles and perfiles.disponible(c, perfil)}
    return dict(
        **extra,
        on_document_open=al_abrir,
        version=version_actual(),
        description="Dibujo arquitectónico 2D con objetos BIM: muros, pilares, carpinterías, recintos, secciones y alzados",
        tools=herramientas,
        commands=comandos,
        aliases=alias,
        menu=perfiles.filtrar_menu((
            MenuItem("Opciones generales y parámetros iniciales...", "PARAMETROSARQ", icon=glyph / "parametros.svg"),
            MenuItem("Tipos de muro (espesor total y capas)...", "TIPOSMURO", icon=glyph / "tiposmuro.svg"),
            MenuItem("Tipologías de muros, huecos, pilares, forjados y cubiertas...", "TIPOLOGIAS", icon=glyph / "tiposmuro.svg"),
            MenuItem("Datos de partida del proyecto (emplazamiento, zona, norte, usos)...", "PROYECTOARQ", icon=glyph / "usos.svg"),
            MenuItem("Usos del edificio (certificado energético, DB-HE, DB-SI)...", "USOSARQ", icon=glyph / "usos.svg"),
            MenuItem("Cara exterior de los muros de envolvente...", "CARAEXTERIOR", icon=glyph / "validar.svg"),
            MenuItem("Biblioteca térmica (importar el catálogo de la Herramienta Unificada)...", "BIBLIOTECAHE", icon=glyph / "bibliotecahe.svg"),
            MenuItem("K y qsol,jul del edificio, con puentes térmicos...", "HEGLOBAL", icon=glyph / "bibliotecahe.svg"),
            MenuItem("Ficha de datos energéticos (HTML y CSV)...", "FICHAENERGIA", icon=glyph / "bibliotecahe.svg"),
            MenuItem("Caudales de ventilación de las viviendas (DB-HS 3)", "VENTILACIONARQ", icon=glyph / "recinto.svg"),
            MenuItem("Datos del CTE: radón, incendio, aparcamiento, rayo, saneamiento y renovables...", "DATOSCTE", icon=glyph / "fuego.svg"),
            MenuItem("Cumplimiento CTE (semáforo por exigencia)...", "CUMPLIMIENTOCTE", icon=glyph / "validar.svg"),
            MenuItem("Exportar el expediente para la memoria (.arqexp)", "EXPEDIENTEARQ", icon=glyph / "validar.svg"),
            MenuItem("Catálogo de elementos constructivos (importar IFC, tipos de muro)...", "CATALOGOEC", icon=glyph / "catalogoec.svg"),
            MenuItem("Preselección de soluciones constructivas por clima (DB-HE)...", "PRESELECCIONHE",
                     icon=glyph / "catalogoec.svg"),
            MenuItem("Importar planta por contrato JSON...", "ARQIMPORTAPLANTAGEN", icon=glyph / "lineasamuro.svg"),
            MenuItem("Niveles y planta activa...", "NIVELES", icon=glyph / "niveles.svg"),
            MenuItem("Asignar selección a nivel...", "NIVELASIGNAR", icon=glyph / "nivelasignar.svg"),
            MenuItem("Copiar a otras plantas...", "COPIARPLANTA", icon=glyph / "copiarplanta.svg"),
            Submenu("Forjados y cubiertas", (
                MenuItem("Forjado horizontal con huecos...", "FORJADO", icon=glyph / "forjado.svg"),
                MenuItem("Añadir hueco a forjado", "HUECOFORJADO", icon=glyph / "huecoforjado.svg"),
                MenuItem("Borde de un lado del forjado", "BORDEFORJADO", icon=glyph / "bordeforjado.svg"),
                MenuItem("Balcón o voladizo con su barandilla", "BALCON", icon=glyph / "balcon.svg"),
                MenuItem("Obstáculo de sombra (edificio vecino, tapia)", "OBSTACULOARQ", icon=glyph / "obstaculo.svg"),
                SEPARATOR,
                MenuItem("Cubierta", "CUBIERTAARQ", icon=glyph / "cubierta.svg"),
                MenuItem("Ventana de tejado", "VENTANATEJADO", icon=glyph / "ventanatejado.svg"),
                MenuItem("Buhardilla", "BUHARDILLA", icon=glyph / "buhardilla.svg"),
                MenuItem("Editar y regenerar cubierta", "CUBEDIT", icon=glyph / "cubierta.svg"),
                MenuItem("Cuadro de superficies de cubierta a CSV", "CUBCSV",
                         icon=glyph / "cubierta.svg"),
                MenuItem("Subestructura de cubierta", "ESTRUCTURACUBIERTA", icon=glyph / "estructura_cubierta.svg"),
                MenuItem("Verificar subestructura", "ESTRUCTURAVERIFICAR", icon=glyph / "estructura_cubierta.svg"),
                MenuItem("Pluviales de cubierta", "PLUVIALCUBIERTA", icon=glyph / "pluvial_cubierta.svg"),
                MenuItem("Cazoletas y formación de pendientes de la cubierta plana", "CAZOLETA",
                         icon=glyph / "cazoleta.svg"),
            )),
            MenuItem("Crear capas ARQ", "CAPASARQ", icon=glyph / "capasarq.svg"),
            MenuItem("Biblioteca de amueblado 2D...", "BLOQUE", icon=glyph / "mobiliario.svg"),
            MenuItem("Distribuir en capas", "CAPASAUTO", icon=glyph / "capasauto.svg"),
            SEPARATOR,
            # Una sola orden de carpintería: puerta, ventana, hueco o armario se
            # eligen en su ficha. PUERTAARQ, VENTANAARQ y HUECOARQ siguen
            # registradas (atajos y guiones), pero no se repiten en el menú.
            Submenu("Carpinterías y armarios", (
                MenuItem("Carpintería (puerta, ventana, hueco o armario)...", "CARPINTERIA",
                         icon=glyph / "carpinteria.svg"),
                MenuItem("Armario (frente en partición, adosado o nicho)...", "ARMARIOBIM",
                         icon=glyph / "armariobim.svg"),
                MenuItem("Mover carpintería con cotas temporales", "MOVERCARP", icon=glyph / "movercarp.svg"),
            )),
            Submenu("Construcción", (
                MenuItem("Guías de construcción (dos puntos, paralelas, pendiente, dividir…)", "GUIA", icon=glyph / "guia.svg"),
                MenuItem("Mostrar, ocultar o borrar guías por grupos", "GUIAS", icon=glyph / "guias.svg"),
                MenuItem("Muro 2D arquitectónico", "MURO", icon=glyph / "muro.svg"),
                MenuItem("Muro curvo (inicio, fin y punto de paso)", "MUROCURVO", icon=glyph / "murocurvo.svg"),
                MenuItem("Curvar o enderezar un muro", "CURVAMURO", icon=glyph / "curvamuro.svg"),
                MenuItem("Muro paralelo a una cara", "MUROPARALELO", icon=glyph / "muroparalelo.svg"),
                MenuItem("Defensa (barandilla, balaustrada o antepecho)", "DEFENSA", icon=glyph / "defensa.svg"),
                MenuItem("Partición virtual (límite de recinto sin muro)", "PARTICIONVIRTUAL", icon=glyph / "particionvirtual.svg"),
                MenuItem("Alargar o acortar muro hasta una línea", "ESTIRAMURO", icon=glyph / "estiramuro.svg"),
                MenuItem("Cerrar dos muros en esquina", "ESQUINAMURO", icon=glyph / "esquinamuro.svg"),
                MenuItem("Mover un extremo de muro", "PIVOTAMURO", icon=glyph / "pivotamuro.svg"),
                MenuItem("Dividir un tramo en partes iguales con muros", "DIVIDEMURO", icon=glyph / "dividemuro.svg"),
                MenuItem("Borrar un tramo de muro (entre cruces)", "BORRATRAMO", icon=glyph / "borratramo.svg"),
                MenuItem("Abrir un vano en un muro (partirlo)", "PARTEMURO", icon=glyph / "partemuro.svg"),
                MenuItem("Unir dos muros alineados", "UNIRMURO", icon=glyph / "unirmuro.svg"),
                MenuItem("Pilar BIM", "PILAR", icon=glyph / "pilar.svg"),
                MenuItem("Escalera BIM (recta, en L, en U, por su recorrido o de caracol)", "ESCALERAARQ", icon=glyph / "escalera.svg"),
                MenuItem("Añadir o quitar puntos del recorrido de una escalera", "PUNTOESCALERA", icon=glyph / "escalera.svg"),
                MenuItem("Rampa BIM recta (tramos, mesetas y DB-SUA 1, 4.3)", "RAMPAARQ", icon=glyph / "rampa.svg"),
                MenuItem("Ascensor BIM (hueco, cabina y paradas)", "ASCENSORARQ", icon=glyph / "ascensor.svg"),
                MenuItem("Bajante de aguas residuales", "BAJANTEARQ", icon=glyph / "bajante.svg"),
                MenuItem("Recinto (espacio BIM) por clic", "RECINTO", icon=glyph / "recinto.svg"),
                MenuItem("Unidad de uso de los recintos (vivienda, zona común)", "UNIDADUSO", icon=glyph / "usos.svg"),
                MenuItem("Editar entidad arquitectónica", "EDITARARQ", icon=glyph / "editar.svg"),
                MenuItem("Propiedades BIM del elemento", "PROPIEDADESARQ", icon=glyph / "propiedades.svg"),
                MenuItem("Ficha de la selección: uno, varios o una mezcla", "FICHAARQ", icon=glyph / "propiedades.svg"),
                MenuItem("Resistencia al fuego (EI, REI, R)", "FUEGOARQ", icon=glyph / "fuego.svg"),
                MenuItem("Clase de vidrios y suelos (DB-SUA)", "CLASESSUA", icon=glyph / "clasessua.svg"),
                MenuItem("Iluminación de los recintos (DB-HE 3)", "ILUMINACIONARQ", icon=glyph / "iluminacion.svg"),
                MenuItem("Mediciones y partidas (BC3)...", "MEDICIONESARQ", icon=glyph / "mediciones.svg"),
                MenuItem("Fase de reforma (existente, a demoler, nuevo)", "FASEARQ", icon=glyph / "fasearq.svg"),
                MenuItem("Vista de fases (comparativa, actual, reformado)", "VISTAFASESARQ", icon=glyph / "vistafases.svg"),
                MenuItem("Crear similar al elemento", "CREARSIMILARARQ",
                         icon=glyph / "propiedades.svg"),
                MenuItem("Regenerar uniones de muros y pilares", "UNIONESARQ", icon=glyph / "uniones.svg"),
                MenuItem("Diagnosticar encuentros", "DIAGNOSTICOARQ", icon=glyph / "diagnostico.svg"),
                MenuItem("Validar integridad CAD y BIM", "ARQVALIDAR", icon=glyph / "validar.svg"),
            )),
            Submenu("Documentación", (
                MenuItem("Plano de carpintería (fichas, cotas y tabla)", "MEMORIACARP", icon=glyph / "carpinteria.svg"),
                MenuItem("Sección desde el modelo", "SECCIONARQ", icon=glyph / "seccionarq.svg"),
                MenuItem("Alzado desde el modelo", "ALZADOARQ", icon=glyph / "alzadoarq.svg"),
                MenuItem("Cotas de alturas de un alzado o una sección", "COTASVISTA", icon=glyph / "cotasvista.svg"),
                MenuItem("Alzados interiores de un recinto", "ALZADOSRECINTO", icon=glyph / "alzadoarq.svg"),
                MenuItem("Gestionar vistas del proyecto", "VISTASARQ", icon=glyph / "propiedades.svg"),
                MenuItem("Proyecciones de plantas vecinas", "PROYECCIONESARQ", icon=glyph / "alzadoarq.svg"),
                MenuItem("Seleccionar elementos por atributos", "SELECCIONARQ", icon=glyph / "propiedades.svg"),
                MenuItem("Perspectiva geométrica", "PERSPECTIVAARQ",
                         icon=glyph / "perspectivaarq.svg"),
                MenuItem("Isometrías del edificio (NE, NO, SE, SO)", "ISOMETRIAARQ",
                         icon=glyph / "isometriaarq.svg"),
                MenuItem("Rejilla estructural", "EJES", icon=glyph / "ejes.svg"),
                MenuItem("Editar o renumerar eje", "EDITAREJE", icon=glyph / "editareje.svg"),
                MenuItem("Editar una cota de la rejilla (elegir lado)", "EDITARCOTA", icon=glyph / "editareje.svg"),
                MenuItem("Borrar la rejilla completa", "BORRARREJILLA", icon=glyph / "editareje.svg"),
                MenuItem("Pilares en intersecciones", "PILARESENEJES", icon=glyph / "pilaresenejes.svg"),
                MenuItem("Actualizar rejillas", "ACTUALIZAEJES", icon=glyph / "actualizaejes.svg"),
                MenuItem("Cotas automáticas a través de los muros", "COTAMUROS", icon=glyph / "cotamuros.svg"),
                MenuItem("Continuar una cadena de cotas", "COTACADENA", icon=glyph / "cotamuros.svg"),
                MenuItem("Cota de pendiente de cubierta o rampa", "COTAPENDIENTE", icon=glyph / "cotamuros.svg"),
                MenuItem("Cota de un muro a su vecino, con candado", "COTAVECINO", icon=glyph / "cotamuros.svg"),
                MenuItem("Acotar todo el exterior de la planta", "COTAEXTERIOR", icon=glyph / "cotaexterior.svg"),
                MenuItem("Etiquetas de carpinterías, muros y pilares", "ETIQUETAARQ", icon=glyph / "etiqueta.svg"),
                MenuItem("Cuadro de superficies útiles", "SUPERFICIES", icon=glyph / "superficies.svg"),
                MenuItem("Leyenda de capas y materiales", "LEYENDAARQ", icon=glyph / "leyenda.svg"),
            )),
            MenuItem("Convertir líneas de un plano en muros y huecos", "LINEASAMURO", icon=glyph / "lineasamuro.svg"),
            Submenu("Intercambio BIM", (
                MenuItem("Sincronizar cambios de IngeTrazo", "SINCRONIZARARQ", icon=glyph / "exportarbim.svg"),
                MenuItem("Exportar modelo BIM (.arqbim, IFC)...", "EXPORTARBIM", icon=glyph / "exportarbim.svg"),
            )),
            # Utilidades: parcela y terreno con su ficha (VERTPOLY y CURVAS3D) y
            # las rutinas del usuario FORMATO (hoja a escala) y SOLAR. -VERTPOLY y
            # -CURVAS3D quedan registradas fuera del menú.
            Submenu("Utilidades", (
                MenuItem("Parcela: vértices, coordenadas y validación gráfica...", "VERTPOLY",
                         icon=glyph / "parcela.svg"),
                MenuItem("Curvas de nivel y perspectiva del terreno...", "CURVAS3D",
                         icon=glyph / "curvas.svg"),
                SEPARATOR,
                MenuItem("Hoja DIN a escala (formato de papel)...", "FORMATO",
                         icon=glyph / "formato.svg"),
                MenuItem("Solar: triangulación con cinta métrica", "SOLAR",
                         icon=glyph / "solar.svg"),
            )),
            SEPARATOR,
            MenuItem("Diagnóstico del plugin", "ARQDIAG", icon=glyph / "arqdiag.svg"),
            MenuItem("Ayuda de ARQBIM-CTEX", "AYUDAARQ", icon=glyph / "ayudaarq.svg"),
        ), perfil),
        toolbar=perfiles.filtrar_barra((
            ToolbarItem("Muro", "MURO", icon=glyph / "muro.svg"),
            ToolbarItem("Muro curvo", "MUROCURVO", icon=glyph / "murocurvo.svg"),
            ToolbarItem("Muro paralelo", "MUROPARALELO", icon=glyph / "muroparalelo.svg"),
            ToolbarItem("Alargar o acortar muro", "ESTIRAMURO", icon=glyph / "estiramuro.svg"),
            ToolbarItem("Convertir líneas en muros", "LINEASAMURO", icon=glyph / "lineasamuro.svg"),
            ToolbarItem("Pilar", "PILAR", icon=glyph / "pilar.svg"),
            ToolbarItem("Carpintería", "CARPINTERIA", icon=glyph / "carpinteria.svg"),
            ToolbarItem("Armario", "ARMARIOBIM", icon=glyph / "armariobim.svg"),
            ToolbarItem("Forjado", "FORJADO", icon=glyph / "forjado.svg"),
            ToolbarItem("Cubierta", "CUBIERTAARQ", icon=glyph / "cubierta.svg"),
            ToolbarItem("Recinto", "RECINTO", icon=glyph / "recinto.svg"),
            ToolbarItem("Cotas de muros", "COTAMUROS", icon=glyph / "cotamuros.svg"),
            ToolbarItem("Cotas del exterior", "COTAEXTERIOR", icon=glyph / "cotaexterior.svg"),
            ToolbarItem("Etiquetas", "ETIQUETAARQ", icon=glyph / "etiqueta.svg"),
            ToolbarItem("Copiar a otras plantas", "COPIARPLANTA", icon=glyph / "copiarplanta.svg"),
            ToolbarItem("Cuadro de superficies", "SUPERFICIES", icon=glyph / "superficies.svg"),
            ToolbarItem("Leyenda", "LEYENDAARQ", icon=glyph / "leyenda.svg"),
            ToolbarItem("Propiedades BIM", "PROPIEDADESARQ", icon=glyph / "propiedades.svg"),
            ToolbarItem("Crear similar", "CREARSIMILARARQ", icon=glyph / "propiedades.svg"),
            ToolbarItem("Regenerar uniones", "UNIONESARQ", icon=glyph / "uniones.svg"),
            ToolbarItem("Validar CAD y BIM", "ARQVALIDAR", icon=glyph / "validar.svg"),
            ToolbarItem("Exportar BIM", "EXPORTARBIM", icon=glyph / "exportarbim.svg"),
        ), perfil),
    )

# Alias interno conservado para los módulos que aún usan este nombre.
_spec_kwargs = configuracion_plugin




def al_desactivar(_ctx=None):
    """``on_deactivate`` (nivel 3): retira lo que el plugin instaló en las ventanas
    (filtros del menú contextual, de Tab y de cotas) para que nada quede vivo."""
    from . import cotas_seleccion, menu_contextual, tabulador
    menu_contextual.retirar()
    cotas_seleccion.retirar()
    tabulador.retirar()
    from .impresion_arq import retirar as retirar_revision_impresion
    retirar_revision_impresion()



# Reexportaciones deliberadas: conservan las referencias de las órdenes existentes.

__all__ = ['LAYERS', 'LAYER_ALIASES', 'SEPARATOR', 'TOOL_CLASSES', 'AlzadoArqTool', 'PerspectivaTool', 'ArchitectureTool', 'ArqPropiedadesTool', 'AyudaArqTool', 'BloqueTextoTool', 'BloqueTool', 'BorraTramoTool', 'CabinetTool', 'CapasArqTool', 'CapasAutoTool', 'CarpinteriaArqTool', 'CarpinteriaTool', 'CotaMurosTool', 'CurvaMuroTool', 'Curvas3DTool', 'DefensaTool', 'DivideMuroTool', 'EditarArqTool', 'EstiraMuroTool', 'HuecoArqTool', 'LeyendaTool', 'LineasAMuroTool', 'MemoriaCarpTexto', 'MemoriaCarpTool', 'MenuItem', 'MoverCarpinteriaTool', 'MuroCarasTool', 'MuroCurvoTool', 'MuroParaleloTool', 'MuroTool', 'MuroV10Tool', 'ParteMuroTool', 'ParticionVirtualTool', 'Path', 'PilarBimTool', 'PilarPerfilesTool', 'PilarTool', 'PivotaMuroTool', 'PluginSpec', 'PuertaArqTool', 'RecintoTool', 'SeccionArqTool', 'SlabHoleTool', 'SlabTool', 'Submenu', 'SuperficiesTool', 'Tool', 'ToolbarItem', 'UnirMuroTool', 'EsquinaMuroTool', 'IsometriaTool', 'BordeForjadoTool', 'CazoletaTool', 'VentanaArqTool', 'VentanaArqTool2', 'VertPolyTool', 'VerticesTool', '_ContextoPregunta', '_add_arc_approx', '_add_circle', '_add_line', '_add_rect', '_add_text', '_angle', '_centroid', '_dist', '_ensure_layers', '_execute_entity', '_layer_name', '_mid', '_offset_point', '_perp', '_rotate', '_set_layer', '_spec_kwargs', '_unit', 'arqdiag', 'arqdiag_texto', 'asignar_nivel', 'biblioteca_he', 'catalogo_ec', 'defaultdict', 'diagnostico_arq', 'install_level_toolbar', 'level_before_command', 'math', 'niveles', 'os', 'require_document', 'sincronizar_arq', 'unionesarq']

nombre_capa = _layer_name

asegurar_capas = _ensure_layers

establecer_capa = _set_layer

ejecutar_entidad = _execute_entity

distancia = _dist

punto_medio = _mid

vector_unitario = _unit

vector_perpendicular = _perp

punto_desplazado = _offset_point

angulo = _angle

girar_punto = _rotate

centroide = _centroid

anadir_linea = _add_line

anadir_circulo = _add_circle

anadir_texto = _add_text

anadir_rectangulo = _add_rect

anadir_arco_aproximado = _add_arc_approx

ContextoPregunta = _ContextoPregunta
