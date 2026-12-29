# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: relee el IGZ con el modelador real y exporta una propuesta por la extensión.
import copy
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGETRAZO_SRC'], str(RAIZ / 'arquitectura_ingetrazo')]

import _arq_edit as edicion
import _arqbim_sync as sincronizador
import arquitectura_bim as extension
from core.history import History
from core.ifc_identity import stable_guid
from core.scene import Scene
from formats.igz import load_into, save_scene


def recorrer(ruta):
    ruta = Path(ruta)
    contrato = extension.read_contract(str(ruta))
    entrante = extension.build_scene(contrato)
    escena = Scene()
    comando = sincronizador.prepare(
        escena, entrante, contrato, 'modelo', extension.definition(contrato),
    )
    comando.do(escena)
    archivo = ruta.with_suffix('.igz')
    save_scene(escena, archivo)
    releida = Scene()
    load_into(releida, archivo)
    datos = releida.plugin_data[extension.DATA_KEY]
    assert datos == escena.plugin_data[extension.DATA_KEY]
    assert datos['models']['modelo']['elements'] == extension.definition(contrato)['elements']
    grupos = {g.ext['arquitectura_ingecad']['source_id']: g
              for g in edicion.walk(releida.groups)
              if (g.ext or {}).get('arquitectura_ingecad', {}).get('source_id')}
    for elemento in contrato['elements']:
        grupo = grupos[elemento['id']]
        assert grupo.ifc['psets'] == elemento['psets']
        assert grupo.ifc['guid'] == elemento['guid']
        assert grupo.ext['arquitectura_ingecad']['params'] == elemento['params']
        # El escritor nativo obtiene su identidad del espacio de nombres del IGZ.
        assert stable_guid(releida.ifc_namespace, 'element', 'group', grupo.uid) != elemento['guid']
    historial = History(releida)
    app = SimpleNamespace(
        scene=releida, key=extension.DATA_KEY,
        document_data=lambda _defecto: copy.deepcopy(releida.plugin_data[extension.DATA_KEY]),
        viewport=SimpleNamespace(history=historial, update=lambda: None),
    )
    origen = datos['models']['modelo']['editing']['origin']
    ident = next(i for i, registro in origen['records'].items() if registro['kind'] == 'wall')
    anterior = copy.deepcopy(datos)
    edicion.edit(app, 'modelo', ident, {'material': 'Material de prueba de intercambio'}, extension)
    cambios = edicion.export_changes(app, 'modelo', ruta.with_suffix('.arqcambios'))
    assert len(cambios['changes']) == 1 and cambios['changes'][0]['id'] == ident
    assert cambios['changes'][0]['fields']['material']['new'] == 'Material de prueba de intercambio'
    despues = copy.deepcopy(releida.plugin_data[extension.DATA_KEY])
    historial.undo()
    assert releida.plugin_data[extension.DATA_KEY] == anterior
    historial.redo()
    assert releida.plugin_data[extension.DATA_KEY] == despues
    save_scene(releida, archivo)
    segunda = Scene()
    load_into(segunda, archivo)
    assert segunda.plugin_data == releida.plugin_data
    resultado = {'elementos': len(contrato['elements']), 'identidad_y_propiedades': True,
                 'igz_reabierto': True, 'cambios': 1, 'deshacer_rehacer': True}
    ruta.with_suffix('.recorrido.json').write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + '\n', encoding='utf-8',
    )


if __name__ == '__main__':
    recorrer(sys.argv[1])
