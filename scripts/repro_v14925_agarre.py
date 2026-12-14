# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: reproduce el rechazo de un agarre y su efecto en el historial público de IngeCAD.
import json
import os
import sys
from pathlib import Path


def main():
    raiz = Path(__file__).resolve().parents[1]
    sys.path[:0] = [os.environ['INGECAD_SRC'], str(raiz)]
    from core.actions import AddEntityCommand
    from core.plugins import load_plugin

    from tests.escenarios_r27 import modulo
    from tests.test_v14919_guias import escenario
    from tests.test_vistas_arq import _detalles

    cargado = load_plugin(raiz / 'arquitectura_ingecad', bundled=False)
    assert cargado.available, cargado.reason
    sesion, contexto, _ancla, datos = escenario(cargado.spec)
    # Una operación válida deshecha deja Rehacer disponible antes del gesto rechazado.
    sesion.history.execute(AddEntityCommand('POINT', lambda msp: msp.add_point((20, 20))))
    sesion.history.undo()
    rehacer_antes = sesion.history.can_redo
    assert rehacer_antes
    firma = modulo(cargado.spec, 'conversion_plan').fingerprint
    meta_antes = firma(sesion.document.doc)
    guia = _detalles(sesion, datos['id'], 'guia')[0]
    manejador = cargado.spec.grip_handlers['LWPOLYLINE']
    camara = modulo(cargado.spec, 'vistas_estado').camara(datos)
    medio = [camara.p[i] + camara.u[i] * camara.largo / 2 for i in (0, 1)]
    destino = [medio[i] - camara.d[i] for i in (0, 1)]
    profundidad = sesion.history.depth
    orden = manejador.drop(contexto, guia, 4, 'arq_vista_profundidad', destino)
    sesion.history.execute(orden)
    resultado = {
        'version': cargado.spec.version,
        'pasos_anadidos': sesion.history.depth - profundidad,
        'modelo_sin_cambios': firma(sesion.document.doc) == meta_antes,
        'rehacer_antes': rehacer_antes,
        'rehacer_despues': sesion.history.can_redo,
        'mensajes': sesion.out[-3:],
        'nota': 'La API 0.8 no distingue cancelación de drop=None, que solicita el agarre nativo.',
    }
    texto = json.dumps(resultado, ensure_ascii=False, indent=2)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(texto + '\n', encoding='utf-8')
    print(texto)


if __name__ == '__main__':
    main()
