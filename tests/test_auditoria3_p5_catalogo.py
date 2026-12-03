# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el catálogo corrupto produce un diagnóstico de documento y exige reparación antes de exportar.
from copy import deepcopy
from types import SimpleNamespace

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r30_cubiertas_cad import crear_caso

plugin = integracion.plugin


def modelo(plugin):
    sesion, _cubierta = crear_caso(plugin, numero=1)
    muro = sesion.tool('MURO')
    for punto in ((0, 0), (8, 0), (8, 6), (0, 6), (0, 0)):
        muro.on_point(punto)
    muro.on_enter()
    puerta = sesion.tool('PUERTAARQ')
    puerta.on_point((1, 0.15))
    puerta.on_point((2, 0.15))
    sesion.tool('PILAR').on_point((4, 3))
    modulo(plugin, 'slabs').apply_new(muro.ctx, [(0, 0), (8, 0), (8, 6), (0, 6)])
    assert modulo(plugin, 'integrity').audit(sesion.document.doc) == []
    return sesion


def corromper(sesion, contenido='{'):
    niveles = modulo(sesion.plugin, 'levels')
    registro = sesion.document.doc.rootdict.get(niveles.KEY)
    if contenido == 'tipo_incorrecto':
        sesion.document.doc.rootdict.discard(niveles.KEY)
        sesion.document.doc.rootdict.add_new_dict(niveles.KEY)
    else:
        registro.reset([(1, contenido)])


@pytest.mark.parametrize('contenido', [
    '{', '{}', '[]', 'tipo_incorrecto',
    pytest.param(
        '{"schema":1,"active":"x","levels":[{"id":"x","name":"PB","elevation":'
        + '9' * 500 + '}]}', id='cota_desbordada',
    ),
])
def test_catalogo_da_una_incidencia_sin_cascada_y_sin_modificar_modelo(plugin, contenido):
    sesion = modelo(plugin)
    corromper(sesion, contenido)
    huella = modulo(plugin, 'conversion_plan').fingerprint
    antes = huella(sesion.document.doc)
    profundidad = sesion.history.depth
    integridad = modulo(plugin, 'integrity')
    problemas = integridad.audit(sesion.document.doc)
    assert [p['code'] for p in problemas] == ['catalogo']
    assert problemas[0]['scope'] == 'document'
    assert len(problemas[0]['handles']) >= 7
    informe = modulo(plugin, 'quality').audit_architecture(sesion.document)
    assert sum('Catálogo de niveles inválido' in texto for texto in informe['incidencias']) == 1
    assert not any('sin muro anfitrión' in texto or 'No se pudo comprobar' in texto
                   for texto in informe['incidencias'])
    assert huella(sesion.document.doc) == antes
    assert sesion.history.depth == profundidad


@pytest.mark.parametrize('ventana', [False, True])
def test_exportar_catalogo_roto_no_ofrece_omitir_ni_sustituye_destino(plugin, tmp_path, monkeypatch, ventana):
    sesion = modelo(plugin)
    corromper(sesion)
    dialogos = modulo(plugin, 'bim_dialogs')
    monkeypatch.setattr(dialogos, 'available', lambda _ctx: ventana)

    def no_omitir(*_args, **_kwargs):
        pytest.fail('Un catálogo corrupto se repara; no se ofrece omitir entidades')

    monkeypatch.setattr(dialogos, 'problems_dialog', no_omitir)
    ruta = tmp_path / 'modelo.arqbim'
    ruta.write_bytes(b'Contrato anterior')
    contexto = SimpleNamespace(document=sesion.document, echo=sesion.out.append, services=None)
    assert modulo(plugin, 'bim_export').exportar_bim(contexto, str(ruta)) is None
    assert ruta.read_bytes() == b'Contrato anterior'
    assert list(tmp_path.iterdir()) == [ruta]
    assert any('repar' in texto.casefold() for texto in sesion.out)


@pytest.mark.parametrize('api', ['build', 'read_model', 'bind'])
def test_api_estricta_exige_reparacion_aunque_se_oculten_los_problemas(plugin, api):
    sesion = modelo(plugin)
    muro = next(e for e in sesion.document.doc.modelspace() if (sesion.meta(e) or {}).get('kind') == 'wall')
    corromper(sesion)
    intercambio = modulo(plugin, 'exchange')
    with pytest.raises(ValueError, match='[Rr]epar'):
        if api == 'build':
            intercambio.build(sesion.document.doc, problems=[])
        elif api == 'read_model':
            intercambio.read_model(sesion.document.doc)
        else:
            modulo(plugin, 'levels').bind(sesion.document.doc, sesion.meta(muro))


def test_lectura_para_diagnostico_conserva_alturas_y_no_resuelve_niveles_inventados(plugin):
    sesion = modelo(plugin)
    antes = {sesion.meta(e)['id']: deepcopy(sesion.meta(e)) for e in sesion.document.doc.modelspace()
             if (sesion.meta(e) or {}).get('kind') == 'wall'}
    corromper(sesion)
    muros, _pilares, _huecos, avisos = modulo(plugin, 'exchange').read_model(sesion.document.doc, strict=False)
    assert len(muros) == len(antes)
    assert all(m['height'] == antes[i]['height'] and m['base'] == antes[i]['base'] for i, m in muros)
    assert sum('Catálogo de niveles inválido' in texto for texto in avisos) == 1


def test_catalogo_roto_no_oculta_una_carpinteria_realmente_invalida(plugin):
    sesion = modelo(plugin)
    puerta = next(e for e in sesion.document.doc.modelspace() if (sesion.meta(e) or {}).get('kind') == 'opening')
    datos = sesion.meta(puerta)
    datos['leaf'] = -1
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), puerta, datos)
    corromper(sesion)
    problemas = modulo(plugin, 'integrity').audit(sesion.document.doc)
    assert sum(p['code'] == 'catalogo' for p in problemas) == 1
    assert any(p['code'] == 'datos' and puerta.dxf.handle in p['handles'] for p in problemas)
    assert not any(p['code'] == 'huerfano' for p in problemas)


def test_omision_distingue_documento_de_carpinteria_y_anfitrion(plugin):
    integridad = modulo(plugin, 'integrity')
    problemas = [
        {'code': 'catalogo', 'scope': 'document', 'handles': ['A', 'B', 'C']},
        {'code': 'hueco', 'handles': ['D', 'E']},
    ]
    assert integridad.omitted_handles(problemas) == {'D'}


def test_exportacion_con_guion_cierra_antes_de_pedir_ruta_si_catalogo_invalido(plugin):
    sesion = modelo(plugin)
    corromper(sesion)
    profundidad = sesion.history.depth
    herramienta = sesion.tool('-EXPORTARBIM')
    assert herramienta._campos_texto is None
    assert sesion.out[-1] == '<fin>'
    assert any('Repare' in texto for texto in sesion.out)
    assert sesion.history.depth == profundidad


def test_documento_sin_entidades_tambien_requiere_reparacion_del_catalogo(plugin):
    from tests.test_wall_tools import Session

    sesion = Session(plugin)
    niveles = modulo(plugin, 'levels')
    sesion.document.doc.rootdict.add_xrecord(niveles.KEY).reset([(1, '{')])
    problemas = modulo(plugin, 'integrity').audit(sesion.document.doc)
    assert [p['code'] for p in problemas] == ['catalogo']
    assert problemas[0]['handles'] == []
    with pytest.raises(niveles.CatalogoNivelesInvalido, match='Repare'):
        modulo(plugin, 'exchange').build(sesion.document.doc)
