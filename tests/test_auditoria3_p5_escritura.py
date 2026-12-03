# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fallos reales de escritura y sustitución conservan el destino y limpian temporales.
import builtins
import io
import json
from types import SimpleNamespace

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def escritor(plugin, nombre, ruta):
    sesion = Session(plugin)
    if nombre in ('exchange', 'exportar'):
        muro = sesion.tool('MURO')
        muro.on_point((0, 0))
        muro.on_point((4, 0))
        muro.on_enter()
        if nombre == 'exchange':
            return lambda: modulo(plugin, 'exchange').write(sesion.document.doc, ruta), sesion
        contexto = SimpleNamespace(document=sesion.document, echo=sesion.out.append, services=None)
        return lambda: modulo(plugin, 'bim_export').exportar_bim(contexto, str(ruta)), sesion
    biblioteca = modulo(plugin, nombre)
    return lambda: biblioteca.guardar({'etiqueta': 'Partición ñ', 'datos': [1, 2]}, ruta), sesion


def forzar_fallo(monkeypatch, fallo):
    if fallo == 'sustituir':
        def sustituir(*_args, **_kwargs):
            raise OSError('Fallo de sustitución de ensayo')

        monkeypatch.setattr('os.replace', sustituir)
        return

    class EscrituraFallida:
        def __init__(self, fichero):
            self.fichero = fichero

        def __getattr__(self, nombre):
            return getattr(self.fichero, nombre)

        def __enter__(self):
            return self

        def __exit__(self, *argumentos):
            return self.fichero.__exit__(*argumentos)

        def write(self, texto):
            self.fichero.write(texto[:5])
            raise OSError('Fallo de escritura de ensayo')

    def envolver(original):
        def abrir(*argumentos, **opciones):
            fichero = original(*argumentos, **opciones)
            modo = opciones.get('mode', argumentos[1] if len(argumentos) > 1 else 'r')
            return EscrituraFallida(fichero) if 'w' in modo else fichero
        return abrir

    monkeypatch.setattr(builtins, 'open', envolver(builtins.open))
    monkeypatch.setattr(io, 'open', envolver(io.open))


@pytest.mark.parametrize('nombre', ['exchange', 'exportar', 'biblioteca_termica', 'catalogo_constructivo'])
@pytest.mark.parametrize('fallo', ['escribir', 'sustituir'])
@pytest.mark.parametrize('existe', [False, True])
def test_fallo_no_trunca_destino_ni_deja_temporales(plugin, tmp_path, monkeypatch, nombre, fallo, existe):
    ruta = tmp_path / ('modelo.arqbim' if nombre in ('exchange', 'exportar') else 'catalogo.json')
    ejecutar, sesion = escritor(plugin, nombre, ruta)
    anterior = b'Contenido anterior\n'
    if existe:
        ruta.write_bytes(anterior)
    profundidad = sesion.history.depth
    with monkeypatch.context() as contexto:
        forzar_fallo(contexto, fallo)
        if nombre == 'exportar':
            assert ejecutar() is None
            assert any('Fallo de ' in texto for texto in sesion.out)
        else:
            with pytest.raises(OSError, match='Fallo de '):
                ejecutar()
    assert ruta.exists() == existe
    if existe:
        assert ruta.read_bytes() == anterior
    assert sorted(p.name for p in tmp_path.iterdir()) == ([ruta.name] if existe else [])
    assert sesion.history.depth == profundidad


def test_modo_json_no_escribe_bom_y_conserva_unicode(plugin, tmp_path):
    modulo_escritura = modulo(plugin, 'escritura')
    ruta = tmp_path / 'datos.json'
    with modulo_escritura.abrir_atomico(ruta, modo_json=True) as fichero:
        json.dump({'texto': 'Partición ñ'}, fichero, ensure_ascii=False, indent=1)
    assert not ruta.read_bytes().startswith(b'\xef\xbb\xbf')
    assert b'\r\n' not in ruta.read_bytes()
    assert json.loads(ruta.read_text(encoding='utf-8')) == {'texto': 'Partición ñ'}


def test_escrituras_solapadas_no_comparten_temporal(plugin, tmp_path):
    abrir_atomico = modulo(plugin, 'escritura').abrir_atomico
    ruta = tmp_path / 'datos.csv'
    with abrir_atomico(ruta) as exterior:
        exterior.write('primero')
        with abrir_atomico(ruta) as interior:
            interior.write('segundo')
        assert ruta.read_text(encoding='utf-8-sig') == 'segundo'
    assert ruta.read_text(encoding='utf-8-sig') == 'primero'
    assert list(tmp_path.iterdir()) == [ruta]


@pytest.mark.parametrize('nombre', ['biblioteca_termica', 'catalogo_constructivo'])
def test_guardar_no_sustituye_un_tmp_ajeno(plugin, tmp_path, nombre):
    ruta = tmp_path / 'catalogo.json'
    ajeno = ruta.with_suffix('.tmp')
    ajeno.write_bytes(b'Temporal ajeno')
    ejecutar, _sesion = escritor(plugin, nombre, ruta)
    ejecutar()
    assert ajeno.read_bytes() == b'Temporal ajeno'
    assert json.loads(ruta.read_text(encoding='utf-8'))['etiqueta'] == 'Partición ñ'
