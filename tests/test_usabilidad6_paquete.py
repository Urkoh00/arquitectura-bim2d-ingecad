# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el usuario instala solo una carpeta por programa, sin extensiones duplicadas.
import subprocess
import sys
import zipfile
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]


def test_instalable_tiene_solo_las_dos_carpetas_con_sus_nombres():
    salida = subprocess.check_output([sys.executable, 'scripts/empaquetar.py'],
                                     cwd=RAIZ, text=True).strip().splitlines()[-1]
    with zipfile.ZipFile(salida) as archivo:
        nombres = archivo.namelist()
        assert len(nombres) == len(set(nombres))
        assert not any(n.startswith(('arquitectura/', 'ingetrazo_ext/')) for n in nombres)
        assert 'arquitectura_ingecad/__init__.py' in nombres
        assert 'arquitectura_ingetrazo/__init__.py' in nombres
        assert 'arquitectura_ingetrazo/arq_shared/__init__.py' in nombres
        for original, destino in (('arquitectura', 'arquitectura_ingecad'),
                                  ('ingetrazo_ext', 'arquitectura_ingetrazo')):
            for fuente in (RAIZ / original).rglob('*'):
                if (fuente.is_file() and '__pycache__' not in fuente.parts
                        and 'arq_shared' not in fuente.parts):
                    relativa = fuente.relative_to(RAIZ / original).as_posix()
                    if original == 'arquitectura' and relativa == '__init__.py':
                        relativa = '_plugin.py'
                    assert archivo.read(destino + '/' + relativa) == fuente.read_bytes()
        texto = archivo.read('INSTALAR.md').decode()
        assert 'arquitectura_ingecad/' in texto and 'arquitectura_ingetrazo/' in texto
        assert 'Retire las copias anteriores' in texto
