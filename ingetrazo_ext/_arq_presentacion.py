# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: exporta la escena a USDZ con el escritor nativo, sin modificar el modelo ni perder una salida anterior.
from pathlib import Path
from tempfile import TemporaryDirectory


def comprobar_visibilidad(scene):
    """El escritor 0.6.4.2 filtra raíces pero no todos sus descendientes.

    No se aplana ni se recorta una copia del modelo para ocultar ese límite.
    Se rechaza el caso ambiguo antes de generar un archivo con contenido oculto.
    """

    def recorrer(grupo):
        for cara in grupo.mesh.faces:
            if not scene.entity_visible(cara):
                raise ValueError(
                    "USDZ no exportado: hay elementos ocultos dentro de un grupo visible. "
                    "El escritor nativo puede incluirlos; revise esa jerarquía antes de exportar."
                )
        for hijo in grupo.children or ():
            if not scene.entity_visible(hijo):
                raise ValueError(
                    "USDZ no exportado: hay elementos ocultos dentro de un grupo visible. "
                    "El escritor nativo puede incluirlos; revise esa jerarquía antes de exportar."
                )
            recorrer(hijo)

    for grupo in scene.groups:
        if scene.entity_visible(grupo):
            recorrer(grupo)


def exportar_usdz(scene, ruta):
    """Solo visualización: unidades, jerarquías y materiales los escribe IngeTrazo."""
    from formats.usd import save_usdz

    destino = Path(ruta)
    if destino.suffix.casefold() != ".usdz":
        raise ValueError("La salida de presentación debe tener extensión .usdz")
    comprobar_visibilidad(scene)
    # Un fallo del escritor deja intacto el archivo elegido, también en Windows.
    with TemporaryDirectory(prefix="arq_usdz_", dir=destino.parent) as carpeta:
        temporal = Path(carpeta) / destino.name
        save_usdz(scene, temporal)
        temporal.replace(destino)
    return destino
