# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las notas de publicación corresponden a los bytes entregados y no omiten ficheros.
import hashlib
from pathlib import Path

import pytest

from scripts.preparar_publicacion import preparar


def test_sumas_y_notas_se_obtienen_de_los_tres_ficheros(tmp_path):
    nombres = ('ARQBIM-CTEX_IngeCAD_v1.49.74-dev.zip',
               'ARQBIM-CTEX_IngeCAD_fuentes_v1.49.74-dev.zip',
               'AUDITORIA_FUENTES_v1.49.74-dev.md')
    for nombre in nombres:
        (tmp_path / nombre).write_bytes(('Datos de ' + nombre).encode())
    assert {archivo.name for archivo in preparar(tmp_path)} == set(nombres)
    esperado = ''.join(hashlib.sha256((tmp_path / n).read_bytes()).hexdigest() + '  ' + n + '\n'
                       for n in nombres)
    assert (tmp_path / 'SHA256SUMS').read_text(encoding='utf-8') == esperado
    assert esperado in (tmp_path / 'NOTAS_PUBLICACION.md').read_text(encoding='utf-8')
    (tmp_path / nombres[-1]).unlink()
    with pytest.raises(ValueError, match='Falta el fichero'):
        preparar(tmp_path)


def test_ci_no_duplica_push_y_pr_y_limita_la_retencion():
    flujo = (Path(__file__).resolve().parents[1] / '.github/workflows/pruebas.yml').read_text()
    assert 'branches: [main]' in flujo and "tags: ['v*']" in flujo
    assert 'retention-days: 3' in flujo and 'retention-days: 7' in flujo
    assert 'gh release create' in flujo and 'contents: write' in flujo
    assert "if: github.event_name == 'push'" in flujo
    assert 'secrets.' not in flujo
