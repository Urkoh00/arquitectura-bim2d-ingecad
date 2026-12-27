# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: proyección central o isométrica de caras físicas con ocultación geométrica exacta.
"""La profundidad proyectada -f/t conserva orden y planos.

La transformación proyectiva mantiene rectas y caras planas. Así se reutiliza
el eliminador de líneas ocultas ortográfico, sin muestrear aristas ni crear
otra malla del edificio. Se recorta antes de dividir para evitar el polo t=0.
"""

from .tolerancias import (
    PRECISION_PROYECCION_PERSPECTIVA,
)
import math

from . import vistas


def numero_finito(valor, nombre):
    """Numero finito; comparte la implementación usada por las órdenes."""
    if (isinstance(valor, bool) or not isinstance(valor, (int, float))
            or not math.isfinite(valor)):
        raise ValueError(f'{nombre}: se requiere un número finito')
    return float(valor)

# Alias interno conservado para los módulos que aún usan este nombre.
_numero = numero_finito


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


#: Elevación de la mirada de una isometría: las tres direcciones del edificio
#: forman 120° en la imagen.
ISOMETRICA = math.degrees(math.atan(1 / math.sqrt(2)))
#: En la proyección isométrica las tres direcciones se reducen a sqrt(2/3); con
#: este factor se dibujan a su medida real (dibujo isométrico).
MEDIDA_REAL = math.sqrt(3 / 2)


class CamaraParalela(Camara):
    """Proyección paralela (isométrica por defecto) con el mismo eliminador de ocultas.

    Mira hacia el centro desde ``direccion`` (vector XY hacia el observador),
    elevada ``elevacion`` grados. La imagen se encaja sola alrededor de los
    elementos con un ``margen``; sus medidas a lo largo de los tres ejes del
    edificio son las reales (``escala``). Sigue el mismo camino que la cónica
    en las vistas (``conica``): selección propia y proyección propia."""

    conica = True
    paralela = True

    def __init__(self, centro, direccion, *, elevacion=ISOMETRICA, escala=MEDIDA_REAL, margen=1.0):
        self.centro = _punto(centro)
        dx, dy = (_numero(v, 'Dirección') for v in direccion)
        largo = math.hypot(dx, dy)
        if largo <= PRECISION_PROYECCION_PERSPECTIVA:
            raise ValueError('La isometría necesita una dirección de mirada')
        dx, dy = dx / largo, dy / largo
        b = math.radians(_numero(elevacion, 'Elevación'))
        if not 0 < b < math.pi / 2:
            raise ValueError('La elevación debe estar entre 0 y 90 grados')
        self.escala = _numero(escala, 'Escala')
        self.margen = _numero(margen, 'Margen')
        self.frente = (-dx * math.cos(b), -dy * math.cos(b), -math.sin(b))
        self.derecha = (-dy, dx, 0.0)
        f, d = self.frente, self.derecha
        self.arriba = (d[1] * f[2], -d[0] * f[2], d[0] * f[1] - d[1] * f[0])
        self.objetivo = self.centro
        self.ojo = tuple(c - 1000.0 * v for c, v in zip(self.centro, self.frente))
        self.cercano, self.alcance = 0.0, math.inf
        self.x0 = self.y0 = 0.0
        self.ancho = self.alto = 1.0

    def local(self, punto):
        vector = tuple(float(punto[i]) - self.centro[i] for i in range(3))
        return tuple(_producto(vector, eje) for eje in (self.derecha, self.arriba, self.frente))

    def recortar(self, anillo):
        return [self.local(punto) for punto in anillo] if len(anillo) >= 3 else []

    def _imagen(self, local):
        x, y, profundidad = local
        return ((x - self.x0) * self.escala + self.margen,
                (y - self.y0) * self.escala + self.margen, profundidad)

    def proyectar(self, punto):
        return self._imagen(self.local(punto))

    def contiene(self, elemento):
        return elemento.get('ifc_class') in vistas.CLASES and bool(elemento.get('faces'))

    def encajar(self, elementos):
        """Ajusta el marco a la imagen de los elementos; devuelve (ancho, alto)."""
        puntos = [self.local(p) for e in elementos if e.get('ifc_class') in vistas.CLASES
                  for cara in e.get('faces', [])
                  for p in (cara['outer'] if isinstance(cara, dict) else cara[0])]
        if not puntos:
            raise ValueError('No hay elementos que dibujar en la isometría')
        self.x0 = min(p[0] for p in puntos)
        self.y0 = min(p[1] for p in puntos)
        self.ancho = (max(p[0] for p in puntos) - self.x0) * self.escala + 2 * self.margen
        self.alto = (max(p[1] for p in puntos) - self.y0) * self.escala + 2 * self.margen
        return self.ancho, self.alto

    def vista(self, elementos):
        self.encajar(elementos)
        return super().vista(elementos)
