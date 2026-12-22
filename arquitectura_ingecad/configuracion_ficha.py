# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: lee valores de los controles de configuración y valida una copia, sin importar Qt.
from copy import deepcopy
from .incidencias_ejecucion import primero

NUMERICOS = (
    "thickness",
    "height",
    "base",
    "width",
    "depth",
    "radius",
    "rotation",
    "sill",
    "top_offset",
    "base_offset",
    "slope",
    "overhang",
    "flat_thickness",
    "flat_overhang",
)
COMBINACIONES = (
    "slab_kind",
    "roof_mode",
    "zona_cte",
    "severidad_verano",
    "insulation_mode",
    "reference",
    "shape",
    "armarios_superficie_util",
    "escala",
    "precision_medidas",
    "vista_relleno",
    "vista_color",
    "grosor_corte",
    "grosor_tierra",
    "grosor_visto",
)


def leer(data, editores, numericos=NUMERICOS):
    from .parameters_arq import validate_defaults

    # Un error de validación no debe modificar los datos que la ficha recibió.
    valores = deepcopy(data)
    valores.setdefault("general", {})
    for (tipo, clave), editor in editores.items():
        if clave in ("zona_cte", "severidad_verano"):
            from .datos_partida import marcar_manual
            nuevo = editor.currentData()
            marcar_manual(valores[tipo], **{("zona" if clave == "zona_cte" else "severidad"): nuevo})
            valores[tipo][clave] = nuevo
        elif clave == "g_objetivo":
            from .he_fichas import campos_proyecto

            campo = primero((campo for campo in campos_proyecto() if campo.clave == clave), "no se encuentra el dato buscado")
            texto = editor.text()
            valores[tipo][clave] = campo.leer(texto) if texto.strip() else None
        elif tipo == "materiales":
            clases = valores["general"].setdefault("materiales_constructivos", {})
            valor = editor.currentData()
            if valor:
                clases[clave] = valor
            else:
                clases.pop(clave, None)
        elif clave == "usar_usos":
            valores[tipo][clave] = editor.isChecked()
        elif clave in ("cover", "insulation_thickness"):
            valores[tipo][clave] = editor.value()
        elif clave == "insulation_mode":
            valores[tipo][clave] = editor.currentData()
        elif clave in numericos or clave in ("cota_minima", "norte"):
            valores[tipo][clave] = editor.value()
        elif clave in COMBINACIONES:
            valores[tipo][clave] = editor.currentData()
        else:
            valores[tipo][clave] = editor.text().strip()
    return validate_defaults(valores)
