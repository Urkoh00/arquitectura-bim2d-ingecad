# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la copia de fuentes para el cargador conserva recursos y excluye bytecode mutable.
from pathlib import Path

import pytest

from tests import test_ingecad_integration as integracion


def test_la_copia_no_depende_de_la_cache_de_otro_proceso(tmp_path, tmp_path_factory, monkeypatch):
    origen = tmp_path / 'fuentes'
    origen.mkdir()
    fuentes = {'__init__.py': b'# fuente estable\n', 'iconos/ejemplo.svg': b'recurso estable'}
    for nombre, contenido in fuentes.items():
        ruta = origen / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(contenido)
    for nombre in ('__pycache__', 'geom/__pycache__'):
        cache = origen / nombre
        cache.mkdir(parents=True)
        (cache / 'modulo.cpython-312.pyc.123').write_bytes(b'escritura temporal')

    class CopiaRevisada(RuntimeError):
        pass

    def comprobar_antes_de_cargar(carpeta, *, bundled):
        assert not bundled
        carpeta = Path(carpeta)
        for nombre, contenido in fuentes.items():
            assert (carpeta / nombre).read_bytes() == contenido
        assert not list(carpeta.rglob('__pycache__'))
        # La regresión está en la copia previa: no hace falta ejecutar estas fuentes de ensayo.
        raise CopiaRevisada

    monkeypatch.setattr(integracion, 'PLUG', origen)
    monkeypatch.setattr(integracion, 'load_plugin', comprobar_antes_de_cargar)
    with pytest.raises(CopiaRevisada):
        integracion.plugin.__wrapped__(tmp_path_factory)
