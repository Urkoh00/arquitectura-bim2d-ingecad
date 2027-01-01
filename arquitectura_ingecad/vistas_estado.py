# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: huella de solo lectura del modelo que entra en cada sección o alzado.
"""La vista consume las caras del contrato; su estado no modifica esas caras.

No se persiste una bandera de obsolescencia: comparar las entradas permite que
Deshacer del modelo recupere también el estado, sin un segundo historial.
"""

from .architectural import metadata
from .geom import vistas as geometria


def contexto(dibujo, modelo=None):
    """Una lectura compartida por la auditoría o la actualización de varias vistas."""
    from .exchange import build
    from .levels import load

    fuentes = {}
    duplicadas = set()
    trazados = {}
    from .vistas_trazado import es_papel
    for entidad in dibujo.modelspace():
        registro = metadata(entidad) or {}
        if registro.get('kind') == 'arq_view':
            trazados.setdefault(registro['id'], {'anclas': [], 'piezas': []})['anclas'].append(entidad)
        elif es_papel(registro):
            trazados.setdefault(registro.get('view_id'), {'anclas': [], 'piezas': []})['piezas'].append((entidad, registro))
        if registro.get("kind") in ("wall", "opening", "column", "slab", "roof", "furniture", "space", "stair", "ramp", "elevator", "drain"):
            if registro['id'] in fuentes:
                duplicadas.add(registro['id'])
            fuentes[registro["id"]] = registro
    modelo = build(dibujo) if modelo is None else modelo
    return {"elementos": modelo["elements"], "fuentes": fuentes, "fuentes_duplicadas": duplicadas,
            "niveles": load(dibujo)["levels"], 'trazados': trazados}


def camara(datos):
    if datos['tipo'] == 'perspectiva':
        from .perspectiva_modelo import camara as conica
        return conica(datos)
    if datos.get("quiebros"):
        if datos["tipo"] != "seccion":
            raise ValueError("Solo una sección puede ser quebrada")
        return geometria.CamaraQuebrada(
            datos["p"], datos["q"], datos["lado"], datos["quiebros"], datos.get("profundidad"),
            cota_minima=datos.get("cota_minima"), cota_maxima=datos.get("cota_maxima"))
    cam = geometria.Camara(
        datos["p"],
        datos["q"],
        datos["lado"],
        seccion=datos["tipo"] == "seccion",
        profundidad=datos.get("profundidad"),
        cercano=datos.get("recorte_cercano"),
        cota_minima=datos.get("cota_minima"),
        cota_maxima=datos.get("cota_maxima"),
    )
    cam.recinto = datos.get('guia_recinto')
    return cam


def elementos_en_vista(lectura, datos, cam):
    elementos = lectura['elementos']
    if datos.get('guia_recinto'):
        from .vistas_recinto import seleccionar
        elementos = seleccionar(elementos, datos['guia_recinto'])
    return sorted((e for e in elementos if dentro_del_alcance(e, cam)
                   or (datos.get('guia_recinto') or {}).get('space_id') == e['id']),
                  key=lambda e: e['id'])


def dentro_del_alcance(elemento, cam):
    """Intersección conservadora del sólido con los semiespacios de la cámara.

    Se incluyen elementos ocultos por otros: retirarlos podría descubrirlos.
    La selección usa las caras reales, no las coordenadas de inserción de su
    entidad ni la proximidad a la marca dibujada de la vista.
    """
    if getattr(cam, 'conica', False):
        return cam.contiene(elemento)
    if elemento.get("ifc_class") not in geometria.CLASES:
        return False
    if getattr(cam, 'tramos', None):
        return any(dentro_del_alcance(elemento, tramo) for _s, tramo in cam.tramos)
    for cara in elemento.get("faces", []):
        exterior = cara["outer"] if isinstance(cara, dict) else cara[0]
        recortado = [cam.local(punto) for punto in exterior]
        for eje, valor, signo in cam.planos():
            recortado = geometria.recortar_anillo(recortado, eje, valor, signo)
            if not recortado:
                break
        if recortado:
            return True
    return False


def entrada(dibujo, datos, lectura=None, resultado=None):
    """Fuente canónica y dependencias actuales; un elemento nuevo también cuenta."""
    lectura = contexto(dibujo) if lectura is None else lectura
    if datos['tipo'] == 'perspectiva':
        from .perspectiva_modelo import resolver
    else:
        from .vistas_cara import resolver
    datos = resolver(dibujo, datos, lectura)
    cam = camara(datos)
    elementos = elementos_en_vista(lectura, datos, cam)
    identificadores = {elemento["id"] for elemento in elementos}
    fuentes = [
        registro
        for ident, registro in sorted(lectura["fuentes"].items())
        if ident in identificadores
    ]
    # Las cotas de nivel impresas son también entradas de la vista. Se usa
    # exactamente la misma visibilidad que al dibujarlas, incluidos los niveles
    # sin elementos propios cuya cota aparece entre los extremos del alzado.
    if resultado is None:
        resultado = proyectar(elementos, cam)
    minimo, maximo = resultado["cotas"]
    hay_geometria = bool(resultado["vistos"] or resultado["cortes"])
    nombres = {elemento.get("level") for elemento in elementos}
    niveles = sorted(
        (
            nivel
            for nivel in lectura["niveles"]
            if nivel["name"] in nombres
            or not hay_geometria
            or minimo - 1e-6 <= nivel["elevation"] <= maximo + 1e-6
        ),
        key=lambda nivel: nivel["id"],
    )
    from .vistas_huella import resumir

    if datos['tipo'] == 'perspectiva':
        niveles = [n for n in lectura['niveles'] if n['id'] == datos['perspectiva']['level_id']]
    return resumir(datos, elementos, fuentes, niveles)


def proyectar(elementos, cam):
    if getattr(cam, 'recinto', None):
        from .vistas_recinto import proyectar as proyectar_recinto
        return proyectar_recinto(elementos, cam)
    if getattr(cam, 'conica', False):
        return cam.vista(elementos)
    return geometria.vista(elementos, cam)


def estado(dibujo, datos, lectura=None):
    """Devuelve el diagnóstico sin escribir el registro ni tocar el documento."""
    try:
        lectura = contexto(dibujo) if lectura is None else lectura
        actual = entrada(dibujo, datos, lectura)
    except (ValueError, KeyError, TypeError, ArithmeticError) as error:
        return {"estado": "obsoleta", "motivo": f"No se puede comprobar el modelo: {error}"}
    from .vistas_arq import VERSION

    obsoleta = (actual["input_fingerprint"] != datos.get("input_fingerprint")
                or datos.get('version') != VERSION)
    motivo = ''
    if datos.get('version') == VERSION:
        from .vistas_trazado import comprobar
        try:
            motivo = comprobar(dibujo, datos, lectura)
        except (ValueError, KeyError, TypeError, ArithmeticError) as error:
            motivo = 'No se puede comprobar el trazado: ' + str(error)
        obsoleta = obsoleta or bool(motivo)
    return {"estado": "obsoleta" if obsoleta else "al día", "motivo": motivo, **actual}


def estados(dibujo):
    """Comparte el contrato entre vistas; no calcula nada si no hay ninguna."""
    from .vistas_arq import vistas

    existentes = vistas(dibujo)
    if not existentes:
        return []
    try:
        lectura = contexto(dibujo)
    except (ValueError, KeyError, TypeError, ArithmeticError) as error:
        return [
            (
                entidad,
                datos,
                {"estado": "obsoleta", "motivo": f"No se puede comprobar el modelo: {error}"},
            )
            for entidad, datos in existentes
        ]
    return [(entidad, datos, estado(dibujo, datos, lectura)) for entidad, datos in existentes]
