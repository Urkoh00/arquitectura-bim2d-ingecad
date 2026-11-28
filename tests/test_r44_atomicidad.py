# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cada creación debe revertir incluso la entidad que su fábrica no devuelve.
import pytest

from tests import recorridos_planos2d as recorridos
from tests.aceptacion_planos2d import (
    Sesion,
    cargar_perfil,
    comprobar_deshacer,
    estado,
    modulo,
)

SPEC = cargar_perfil()
CREADORES = (
    'MURO', 'MUROCURVO', 'MUROPARALELO', 'PILAR', 'CARPINTERIA', 'PUERTAARQ',
    'VENTANAARQ', 'HUECOARQ', 'ARMARIOBIM', 'FORJADO', 'CUBIERTAARQ', 'RECINTO',
    'PARTICIONVIRTUAL', 'DEFENSA', 'LINEASAMURO', 'EJES', 'REJILLA',
    'PILARESENEJES', 'MEMORIACARP', 'SUPERFICIES', 'SECCIONARQ', 'ALZADOARQ',
    'COTAMUROS', 'HUECOFORJADO', 'ESCALERA', 'PUERTA', 'VENTANA', 'ARMARIO',
    'CAMARA', 'SUPERFICIE', 'BLOQUE', 'TRAMA', 'VERTPOLY', 'VERTICES', 'CURVAS3D',
)

CREADORES = tuple(sorted(set(CREADORES) | {
    'HIPERVINCULO', 'URL', 'LISTATEXTOS', 'CURVAMURO', 'DIVIDEMURO', 'PARTEMURO',
    'UNIRMURO', 'BORRATRAMO', 'ESTIRAMURO', 'PIVOTAMURO', 'EDITARARQ',
    'PROPIEDADESARQ', 'MOVERCARP', 'EDITAREJE',
}))
ORDENES_CREADORAS = tuple(sorted(nombre for nombre in SPEC.tools
                                if nombre.lstrip('-') in CREADORES))


class FalloInyectado(RuntimeError):
    pass


def inyectar(monkeypatch, sesion, posicion):
    espacio = sesion.document.doc.modelspace()
    contador = [0]

    def envolver(original):
        def crear(*argumentos, **opciones):
            entidad = original(*argumentos, **opciones)
            contador[0] += 1
            if contador[0] == posicion:
                # La excepción ocurre después de mutar el dibujo, antes del return.
                raise FalloInyectado('Fallo durante la creación')
            return entidad
        return crear

    for nombre in ('add_line', 'add_lwpolyline', 'add_circle', 'add_arc', 'add_hatch',
                   'add_text', 'add_mtext', 'add_point', 'add_blockref', 'add_polyline3d',
                   'add_aligned_dim', 'add_linear_dim'):
        monkeypatch.setattr(espacio, nombre, envolver(getattr(espacio, nombre)))
    return contador


@pytest.mark.parametrize('nombre', ORDENES_CREADORAS)
@pytest.mark.parametrize('posicion', (1, 3))
def test_creador_revierte_fallo_parcial(nombre, posicion, monkeypatch):
    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    sesion = recorridos.preparar(SPEC, nombre)
    antes = estado(sesion)
    profundidad = sesion.history.depth
    # BLOQUE añade un solo INSERT al espacio modelo; los fallos dentro de su
    # definición se inyectan aparte en test_r46_modelo, también tras el tercer trazo.
    objetivo = 1 if nombre.lstrip('-') in {'SUPERFICIE', 'CURVAS3D', 'CAMARA', 'TRAMA', 'LISTATEXTOS', 'BLOQUE'} else posicion
    contador = inyectar(monkeypatch, sesion, objetivo)
    try:
        recorridos.ejecutar(sesion, nombre, monkeypatch)
    except FalloInyectado:
        pass
    assert contador[0] >= objetivo, (nombre, contador, sesion.salida)
    assert sesion.history.depth in (profundidad, profundidad + 1)
    if sesion.history.depth == profundidad + 1:
        sesion.history.undo()
    assert estado(sesion) == antes


def test_error_despues_de_dibujar_revierte_toda_la_orden_heredada(monkeypatch):
    import sys

    monkeypatch.setenv('ARQ_PERFIL', 'planos')
    sesion = recorridos.preparar(SPEC, 'ESCALERA')
    paquete = sys.modules[SPEC.tools['ESCALERA'].__module__]
    dibujar = paquete._add_line
    antes = estado(sesion)
    profundidad = sesion.history.depth

    def fallar_despues(*argumentos, **opciones):
        dibujar(*argumentos, **opciones)
        raise FalloInyectado('Fallo después de registrar una pieza')

    monkeypatch.setattr(paquete, '_add_line', fallar_despues)
    with pytest.raises(FalloInyectado):
        recorridos.ejecutar(sesion, 'ESCALERA', monkeypatch)
    assert sesion.history.depth == profundidad
    assert not sesion.history.can_redo
    assert estado(sesion) == antes


@pytest.mark.parametrize('posicion', (1, 3))
def test_unionesarq_no_deja_su_capa_si_falla_la_regeneracion(monkeypatch, posicion):
    sesion = Sesion(SPEC)
    eje = modulo('architectural_v10').create_wall((0, 0), (4, 0))
    eje.do(sesion.document)
    antes = estado(sesion)
    profundidad = sesion.history.depth
    contador = inyectar(monkeypatch, sesion, posicion)
    SPEC.commands['UNIONESARQ'](sesion.ctx)
    assert contador[0] >= posicion
    assert sesion.history.depth == profundidad
    assert estado(sesion) == antes


def test_fallo_de_xdata_no_deja_fragmentos_ni_entidades_en_la_base(monkeypatch):
    sesion = Sesion(SPEC)
    fabrica = modulo('architectural_v10')
    antes = estado(sesion)
    manejadores = set(sesion.document.doc.entitydb)
    profundidad = sesion.history.depth

    def escribir_fragmento(espacio, entidad, _datos):
        entidad.set_xdata(modulo('architectural').APPID, [(1000, '{"kind":')])
        raise FalloInyectado('Fallo después del primer fragmento')

    monkeypatch.setattr(fabrica, '_xdata', escribir_fragmento)
    with pytest.raises(FalloInyectado):
        sesion.muro()
    assert sesion.history.depth == profundidad
    assert estado(sesion) == antes
    assert set(sesion.document.doc.entitydb) == manejadores


@pytest.mark.parametrize('nombre', ('CAPASARQ', 'CAPASAUTO'))
def test_fallo_al_crear_capas_no_deja_recursos_ni_pasos(nombre, monkeypatch):
    from core.layers import NewLayerCommand

    sesion = Sesion(SPEC)
    antes = estado(sesion)
    profundidad = sesion.history.depth
    crear_capa = NewLayerCommand.do
    contador = [0]

    def crear_y_fallar(orden, documento):
        crear_capa(orden, documento)
        contador[0] += 1
        if contador[0] == 2:
            raise FalloInyectado('Fallo tras crear la segunda capa')

    monkeypatch.setattr(NewLayerCommand, 'do', crear_y_fallar)
    with pytest.raises(FalloInyectado):
        sesion.herramienta(nombre)
    assert contador[0] == 2
    assert sesion.history.depth == profundidad
    assert not sesion.history.can_redo
    assert estado(sesion) == antes


def test_muro_circular_revierte_tambien_el_primer_semicirculo(monkeypatch):
    sesion = Sesion(SPEC)
    antes = estado(sesion)
    profundidad = sesion.history.depth
    contador = inyectar(monkeypatch, sesion, 2)
    herramienta = sesion.herramienta('MUROCURVO')
    assert herramienta.on_option('circular')
    herramienta.on_point((20, 20))
    with pytest.raises(FalloInyectado):
        herramienta.on_point((22, 20))
    assert contador[0] == 2
    assert sesion.history.depth == profundidad
    assert estado(sesion) == antes


@pytest.mark.parametrize('orden', ('ACTUALIZAEJES', 'ARQMIGRAR'))
def test_regeneradores_con_modelo_actual_revierten_su_creacion(orden, monkeypatch):
    sesion = recorridos.preparar(SPEC, 'EJES')
    antes = estado(sesion)
    profundidad = sesion.history.depth
    contador = inyectar(monkeypatch, sesion, 3)
    try:
        SPEC.commands[orden](sesion.ctx)
    except FalloInyectado:
        pass
    assert contador[0] >= 3
    assert sesion.history.depth == profundidad
    assert estado(sesion) == antes


@pytest.mark.parametrize('nombre', ('HIPERVINCULO', 'URL', 'LISTATEXTOS'))
def test_anotaciones_crean_y_rehacen_en_un_solo_paso(nombre, monkeypatch):
    sesion = recorridos.preparar(SPEC, nombre)
    comprobar_deshacer(sesion, lambda: recorridos.ejecutar(sesion, nombre, monkeypatch))
