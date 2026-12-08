# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: proyección central de caras físicas con recorte previo y ocultación geométrica exacta.
"""La profundidad proyectada -f/t conserva orden y planos.

La transformación proyectiva mantiene rectas y caras planas. Así se reutiliza
el eliminador de líneas ocultas ortográfico, sin muestrear aristas ni crear
otra malla del edificio. Se recorta antes de dividir para evitar el polo t=0.
"""
import math

from . import vistas


def _numero(valor, nombre):
    if (isinstance(valor, bool) or not isinstance(valor, (int, float))
            or not math.isfinite(valor)):
        raise ValueError(f'{nombre}: se requiere un número finito')
    return float(valor)


def _punto(valor):
    if not isinstance(valor, (list, tuple)) or len(valor) != 3:
        raise ValueError('La cámara necesita puntos XYZ finitos')
    return tuple(_numero(v, 'Coordenada') for v in valor)


def _producto(a, b):
    return sum(x * y for x, y in zip(a, b))


def _recortar(anillo, normal, limite):
    salida = []
    for a, b in zip(anillo, anillo[1:] + anillo[:1]):
        da = _producto(a, normal) - limite
        db = _producto(b, normal) - limite
        if da >= 0:
            salida.append(a)
        if (da >= 0) != (db >= 0):
            fraccion = da / (da - db)
            salida.append(tuple(a[i] + fraccion * (b[i] - a[i]) for i in range(3)))
    return salida


class Camara:
    conica = True

    def __init__(self, ojo, objetivo, *, angulo=60, ancho=10, alto=7.5,
                 cercano=.05, alcance=100):
        self.ojo = _punto(ojo)
        self.objetivo = _punto(objetivo)
        self.angulo = _numero(angulo, 'Ángulo')
        self.ancho = _numero(ancho, 'Ancho de marco')
        self.alto = _numero(alto, 'Alto de marco')
        self.cercano = _numero(cercano, 'Recorte cercano')
        self.alcance = _numero(alcance, 'Alcance')
        if not 10 <= self.angulo <= 120:
            raise ValueError('El ángulo debe estar entre 10 y 120 grados')
        if min(self.ancho, self.alto, self.cercano) <= 0 or self.alcance <= self.cercano:
            raise ValueError('Marco y recortes positivos; alcance mayor que el recorte cercano')
        vector = tuple(b - a for a, b in zip(self.ojo, self.objetivo))
        distancia = math.hypot(*vector)
        horizontal = math.hypot(vector[0], vector[1])
        if (not math.isfinite(distancia) or not math.isfinite(horizontal)
                or horizontal <= 1e-6 or distancia <= 1e-6):
            raise ValueError('Observador y objetivo necesitan posiciones distintas en planta')
        self.frente = tuple(v / distancia for v in vector)
        self.derecha = (vector[1] / horizontal, -vector[0] / horizontal, 0.0)
        derecha = self.derecha
        frente = self.frente
        self.arriba = (derecha[1] * frente[2], -derecha[0] * frente[2],
                       derecha[0] * frente[1] - derecha[1] * frente[0])
        self.tangente = math.tan(math.radians(self.angulo / 2))
        self.focal = self.ancho / (2 * self.tangente)
        tangente_vertical = self.alto / (2 * self.focal)
        self.planos = (((0, 0, 1), self.cercano), ((0, 0, -1), -self.alcance),
                       ((1, 0, self.tangente), 0), ((-1, 0, self.tangente), 0),
                       ((0, 1, tangente_vertical), 0), ((0, -1, tangente_vertical), 0))

    def local(self, punto):
        vector = tuple(float(punto[i]) - self.ojo[i] for i in range(3))
        return tuple(_producto(vector, eje) for eje in (self.derecha, self.arriba, self.frente))

    def recortar(self, anillo):
        salida = [self.local(punto) for punto in anillo]
        for normal, limite in self.planos:
            salida = _recortar(salida, normal, limite)
            if len(salida) < 3:
                return []
        return salida

    def _imagen(self, local):
        x, y, profundidad = local
        return (self.ancho / 2 + self.focal * x / profundidad,
                self.alto / 2 + self.focal * y / profundidad, -self.focal / profundidad)

    def imagen(self, local):
        """Imagen (x, y, profundidad) de un punto ya en coordenadas de cámara;
        debe quedar delante del recorte cercano."""
        return self._imagen(local)

    def proyectar(self, punto):
        local = self.local(punto)
        if local[2] < self.cercano:
            raise ValueError('El punto queda detrás del recorte cercano de la cámara')
        return self._imagen(local)

    def contiene(self, elemento):
        if elemento.get('ifc_class') not in vistas.CLASES:
            return False
        return any(self.recortar(cara['outer'] if isinstance(cara, dict) else cara[0])
                   for cara in elemento.get('faces', []))

    def _elemento(self, elemento):
        caras = []
        for cara in elemento.get('faces', []):
            exterior = cara['outer'] if isinstance(cara, dict) else cara[0]
            huecos = cara.get('holes', []) if isinstance(cara, dict) else cara[1]
            exterior = self.recortar(exterior)
            if not exterior:
                continue
            anillos = [exterior] + [r for hueco in huecos if (r := self.recortar(hueco))]
            # (s, altura, profundidad) se lleva a (X, Y, Z) del proyector
            # ortográfico. Esta permutación conserva la orientación de las caras.
            proyectados = [[(x, t, y) for x, y, t in map(self._imagen, r)] for r in anillos]
            nueva = {'outer': proyectados[0], 'holes': proyectados[1:]}
            if isinstance(cara, dict) and 'part' in cara:
                nueva['part'] = cara['part']
            caras.append(nueva)
        return {**elemento, 'faces': caras}

    def vista(self, elementos):
        camara = vistas.Camara((0, 0), (self.ancho, 0), (0, 1), seccion=False,
                               cota_minima=0, cota_maxima=self.alto)
        proyectados = [self._elemento(e) for e in elementos if e.get('ifc_class') in vistas.CLASES]
        return vistas.vista(proyectados, camara)
