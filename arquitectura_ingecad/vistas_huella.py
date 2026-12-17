# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: serializa la entrada de una vista y su huella, sin calcular geometría ni importar Qt.
import hashlib
import json


def resumir(datos, elementos, fuentes, niveles):
    """Mantiene el formato canónico; solo recibe datos ya seleccionados y ordenados."""
    instantanea = {
        "schema": "arq.vista.entrada/v1",
        "camara": {
            clave: datos.get(clave)
            for clave in ("tipo", "p", "q", "lado", "profundidad")
        },
        "fuentes": fuentes,
        "elementos": [
            {
                "id": elemento["id"],
                "ifc_class": elemento["ifc_class"],
                "faces": elemento["faces"],
            }
            for elemento in elementos
        ],
        "niveles": niveles,
    }
    # Las vistas libres conservan exactamente su huella anterior.
    campos = ('guia_cara', 'guia_recinto', 'guia_edificio', 'recorte_cercano', 'cota_minima', 'cota_maxima', 'perspectiva',
              'quiebros', 'cotas_alturas')
    instantanea['camara'].update({clave: datos[clave] for clave in campos if clave in datos})
    canonico = json.dumps(
        instantanea,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).encode("utf-8")
    identificadores = {elemento["id"] for elemento in elementos}
    niveles_ids = [nivel["id"] for nivel in niveles]
    return {
        "input_fingerprint": hashlib.sha256(canonico).hexdigest(),
        "dependency_ids": sorted(identificadores | set(niveles_ids)),
        "scope": {"element_ids": sorted(identificadores), "level_ids": niveles_ids},
    }
