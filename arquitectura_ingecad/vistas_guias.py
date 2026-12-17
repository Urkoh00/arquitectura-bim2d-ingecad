# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: guía ortogonal en planta con agarres públicos y previsualización sin cambiar el modelo.
from core.commands import Command

from .architectural import metadata
from .vistas_edicion import comprobar_edicion, datos_actuales, fuente, mirada, normalizar, punto

CAPA = 'ARQ-VISTA-GUIAS'
PAPELES = ('arq_vista_inicio', 'arq_vista_fin', 'arq_vista_centro',
           'arq_vista_mirada', 'arq_vista_profundidad')


def geometria(datos, escala=50):
    """Devuelve la línea y el límite real; Todo no dibuja un límite ficticio."""
    if datos['tipo'] == 'perspectiva':
        from .perspectiva_edicion import geometria as geometria_camara
        return geometria_camara(datos, escala)
    from .vistas_estado import camara

    cam = camara(datos)
    inicial = tuple(cam.p)
    final = tuple(inicial[i] + cam.u[i] * cam.largo for i in (0, 1))
    medio = tuple((a + b) / 2 for a, b in zip(inicial, final))
    flecha = min(0.0035 * escala, cam.largo / 4)
    extremo = tuple(medio[i] + cam.d[i] * flecha for i in (0, 1))
    linea = [(inicial, final)]
    if datos.get('quiebros'):
        from .vistas_quebrada import en_planta
        linea = [tuple(en_planta(cam))]
    segmentos = [*linea, (medio, extremo)]
    for signo in (-1, 1):
        ala = tuple(extremo[i] - cam.d[i] * flecha * .3
                    + cam.u[i] * flecha * .2 * signo for i in (0, 1))
        segmentos.append((extremo, ala))
    limite = []
    if cam.profundidad is not None:
        posterior = [tuple(p[i] + cam.d[i] * cam.profundidad for i in (0, 1)) for p in linea[0]]
        limite = [(linea[0][0], posterior[0]), *zip(posterior, posterior[1:]), (posterior[-1], linea[0][-1])]
    return segmentos, limite


def cambio_agarre(ancla, papel, destino):
    from .vistas_estado import camara

    destino = punto(destino, 'Destino del agarre')
    datos = datos_actuales(ancla)
    if datos['tipo'] == 'perspectiva':
        ojo = datos['lado']
        objetivo = datos['perspectiva']['objetivo_xy']
        if papel in ('arq_camara_ojo', 'arq_camara_objetivo'):
            prefijo = 'ojo' if papel == 'arq_camara_ojo' else 'objetivo'
            return {prefijo + '_x': destino[0], prefijo + '_y': destino[1]}
        if papel == 'arq_camara_centro':
            desplazamiento = [destino[i] - (ojo[i] + objetivo[i]) / 2 for i in (0, 1)]
            return {prefijo + '_' + eje: origen[i] + desplazamiento[i]
                    for prefijo, origen in (('ojo', ojo), ('objetivo', objetivo))
                    for i, eje in enumerate(('x', 'y'))}
        raise ValueError('Agarre de cámara desconocido')
    cam = camara(datos)
    medio = tuple(cam.p[i] + cam.u[i] * cam.largo / 2 for i in (0, 1))
    valores = {'accion': 'editar'}
    from .vistas_quebrada import mover_agarre
    if (quiebros := mover_agarre(cam, papel, destino)) is not None:
        return {**valores, 'quiebros': quiebros}
    if 'guia_recinto' in datos:
        if papel != 'arq_vista_profundidad':
            raise ValueError('La guía sigue el recinto; pase expresamente a Por línea')
        cara = tuple(medio[i] + cam.d[i] * datos['guia_recinto']['distancia'] for i in (0, 1))
        valores['distancia'] = sum((a - b) * n for a, b, n in zip(cara, destino, cam.d))
    elif 'guia_cara' in datos:
        if papel == 'arq_vista_mirada':
            valores['accion'] = 'invertir'
        elif papel == 'arq_vista_profundidad':
            cara = tuple(medio[i] + cam.d[i] * datos['guia_cara']['distancia'] for i in (0, 1))
            valores['distancia'] = sum((a - b) * n for a, b, n in zip(cara, destino, cam.d))
        else:
            raise ValueError('La guía sigue la cara; cambie expresamente a Por línea')
    elif papel in PAPELES[:2]:
        if papel == PAPELES[1] and datos.get('quiebros'):
            # El final está en el último tramo: se lleva a la línea de referencia.
            t = datos['quiebros'][-1][1]
            destino = [destino[i] - cam.d[i] * t for i in (0, 1)]
        valores['p' if papel == PAPELES[0] else 'q'] = destino
    elif papel == PAPELES[2]:
        desplazamiento = tuple(a - b for a, b in zip(destino, medio))
        for clave in ('p', 'q'):
            valores[clave] = [a + b for a, b in zip(datos[clave], desplazamiento)]
    elif papel == PAPELES[3]:
        distancia = sum((a - b) * n for a, b, n in zip(destino, medio, cam.d))
        if abs(distancia) <= 1e-7:
            raise ValueError('La mirada necesita un lado de la línea')
        valores['mirada'] = mirada(datos) * (1 if distancia > 0 else -1)
    elif papel == PAPELES[4]:
        valores['profundidad'] = sum((a - b) * n for a, b, n in zip(destino, medio, cam.d))
    else:
        raise ValueError('Agarre de vista desconocido')
    return valores


class CambioAgarreVista(Command):
    name = 'ARQ agarre de vista'
    needs_regen = True

    def __init__(self, contexto, ancla, papel, destino):
        self.contexto = contexto
        self.ancla = ancla
        self.papel = papel
        self.destino = tuple(destino[:2])
        self.cambio = None

    def do(self, documento):
        from .vistas_edicion import preparar

        if self.cambio is None:
            try:
                valores = cambio_agarre(self.ancla, self.papel, self.destino)
                self.cambio = preparar(self.contexto, self.ancla, valores)
            except ValueError as error:
                self.contexto.echo('Vista sin modificar: ' + str(error))
                return
        self.cambio.do(documento)

    def undo(self, documento):
        if self.cambio is not None:
            self.cambio.undo(documento)


class AgarresVista:
    def _ancla(self, entidad):
        datos = metadata(entidad) or {}
        if (datos.get('kind') != 'arq_view_detail'
                or datos.get('role') not in ('guia', 'guia_camara')):
            return None
        return fuente(entidad.doc, entidad)

    def grips(self, entidad):
        datos = metadata(entidad) or {}
        if datos.get('kind') == 'arq_view_detail' and 'source_ids' in datos:
            # Deformar una arista 2D no define un cambio único en el modelo 3D.
            # Su edición se realiza desde la ficha o paleta del propietario.
            return []
        if (datos.get('kind') == 'arq_view_detail'
                and datos.get('role') in ('marca', 'guia_aux', 'guia_limite')):
            # El clic nativo selecciona el grupo entero; solo su portador debe
            # ofrecer agarres, sin sumar vértices de flechas, rótulos y recorte.
            return []
        try:
            ancla = self._ancla(entidad)
            if ancla is None:
                return None
            comprobar_edicion(entidad.doc, ancla)
            datos = datos_actuales(ancla)
            if datos['tipo'] == 'perspectiva':
                ojo = datos['lado']
                objetivo = datos['perspectiva']['objetivo_xy']
                medio = tuple((a + b) / 2 for a, b in zip(ojo, objetivo))
                return [(*ojo, 'arq_camara_ojo'), (*objetivo, 'arq_camara_objetivo'),
                        (*medio, 'arq_camara_centro')]
            from .vistas_estado import camara
            cam = camara(datos)
            medio = tuple(cam.p[i] + cam.u[i] * cam.largo / 2 for i in (0, 1))
            longitud = min(.35, cam.largo / 4)
            direccion = tuple(medio[i] + cam.d[i] * longitud for i in (0, 1))
            if 'guia_recinto' in datos:
                return [(*medio, PAPELES[4])]
            if 'guia_cara' in datos:
                return [(*direccion, PAPELES[3]), (*medio, PAPELES[4])]
            final = tuple(cam.p[i] + cam.u[i] * cam.largo for i in (0, 1))
            distancia = cam.profundidad if cam.profundidad is not None else max(1.0, longitud * 3)
            posterior = tuple(medio[i] + cam.d[i] * distancia for i in (0, 1))
            from .vistas_quebrada import agarres, en_planta
            if datos.get('quiebros'):
                final = en_planta(cam)[-1]
            return [(*cam.p, PAPELES[0]), (*final, PAPELES[1]), (*medio, PAPELES[2]),
                    (*direccion, PAPELES[3]), (*posterior, PAPELES[4]), *agarres(cam)]
        except ValueError:
            return []

    def move(self, entidad, indice, papel, destino):
        try:
            ancla = self._ancla(entidad)
            if ancla is None:
                return False
            comprobar_edicion(entidad.doc, ancla)
            valores = cambio_agarre(ancla, papel, destino)
            datos = normalizar(ancla, valores)
            if datos['tipo'] == 'perspectiva':
                entidad.set_points([datos['lado'], datos['perspectiva']['objetivo_xy']], format='xy')
                entidad.dxf.color = 2
                return True
            from .vistas_estado import camara
            cam = camara(datos)
            inicial = tuple(cam.p)
            final = tuple(cam.p[i] + cam.u[i] * cam.largo for i in (0, 1))
            profundidad = cam.profundidad if cam.profundidad is not None else .35
            posterior = [tuple(p[i] + cam.d[i] * profundidad for i in (0, 1))
                         for p in (inicial, final)]
            # Solo cambia la geometría del portador que el anfitrión ha capturado.
            puntos = [inicial, final, posterior[1], posterior[0], inicial]
            if datos.get('quiebros'):
                from .vistas_quebrada import en_planta
                puntos = en_planta(cam)
            entidad.set_points(puntos, format='xy')
            entidad.dxf.color = 2
            return True
        except ValueError:
            return True

    def drop(self, contexto, entidad, indice, papel, destino):
        try:
            ancla = self._ancla(entidad)
        except ValueError as error:
            contexto.echo('Vista sin modificar: ' + str(error))
            return CambioAgarreVista(contexto, entidad, papel, destino)
        if ancla is None:
            return None
        return CambioAgarreVista(contexto, ancla, papel, destino)
