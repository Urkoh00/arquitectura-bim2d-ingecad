
from .tolerancias import (
    PRECISION_ESQUELETO,
)
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Pesi (pesi3d.de)
# Adaptación (C) 2026 colaboradores de Arquitectura para IngeCAD.
# Resumen: frente recto ponderado reutilizado de «Tejados y tejas», sin desplazar vértices.
# Procedencia: PESI3D/ingetrazo-roof-tiles, roof_tile_tool.py, árbol
# 324fd60ff00039b8069479dd5154e923fa63fb21, blob 8eba7e28983b8bd61f62bfbad0e596b4ffc65bd6.
# Se conserva GPL-3.0-or-later. El código adaptado son el frente y el recorrido
# de trazas; no se copian la interfaz, el generador de tejas ni las reparaciones.
# Los identificadores internos de eventos no se guardan como identidad BIM.
import math


class ErrorEsqueleto(Exception):
    """Estado interno del frente ponderado."""


class _Vertice:
    __slots__ = (
        "activo",
        "anterior",
        "frente",
        "lado_derecho",
        "lado_izquierdo",
        "punto_inicial",
        "siguiente",
        "tiempo_inicial",
        "velocidad",
    )

    def __init__(self, p0, t0, eL, eR):
        self.punto_inicial = p0
        self.tiempo_inicial = t0
        self.lado_izquierdo = eL
        self.lado_derecho = eR
        self.velocidad = (0.0, 0.0)
        self.anterior = self.siguiente = None
        self.frente = None
        self.activo = True

    def posicion(self, t):
        dt = t - self.tiempo_inicial
        return (
            self.punto_inicial[0] + self.velocidad[0] * dt,
            self.punto_inicial[1] + self.velocidad[1] * dt,
        )


def _extension(puntos):
    xs = [p[0] for p in puntos]
    ys = [p[1] for p in puntos]
    return max(max(xs) - min(xs), max(ys) - min(ys))


def _area(puntos):
    s = 0.0
    n = len(puntos)
    for i in range(n):
        x0, y0 = puntos[i]
        x1, y1 = puntos[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return 0.5 * s


class _Recta:
    """Estado interno del frente ponderado."""

    __slots__ = ("constante", "direccion", "normal", "rapidez", "tiempo_inicial")

    def __init__(self, a, b, s, t0):
        dx, dy = (b[0] - a[0], b[1] - a[1])
        largo = math.hypot(dx, dy)
        self.direccion = (dx / largo, dy / largo)
        self.normal = (-self.direccion[1], self.direccion[0])
        self.constante = self.normal[0] * a[0] + self.normal[1] * a[1]
        self.rapidez = s
        self.tiempo_inicial = t0

    def desfase(self, t):
        return self.constante + self.rapidez * (t - self.tiempo_inicial)


def _velocidad(recta_izquierda, recta_derecha):
    """Velocidad de la intersección de dos frentes móviles."""
    a, b = recta_izquierda.normal
    c, d = recta_derecha.normal
    determinante = a * d - b * c
    if abs(determinante) < PRECISION_ESQUELETO:
        if a * c + b * d > 0:
            s = 0.5 * (recta_izquierda.rapidez + recta_derecha.rapidez)
            return (recta_izquierda.normal[0] * s, recta_izquierda.normal[1] * s)
        return (0.0, 0.0)
    velocidad_izquierda, velocidad_derecha = (recta_izquierda.rapidez, recta_derecha.rapidez)
    return (
        (velocidad_izquierda * d - b * velocidad_derecha) / determinante,
        (a * velocidad_derecha - c * velocidad_izquierda) / determinante,
    )


def _interseccion_inicial(izquierda, derecha, tiempo):
    """Nodo de dos rectas con su propia cota de arranque, calculado analíticamente."""
    a, b = izquierda.normal
    c, d = derecha.normal
    determinante = a * d - b * c
    if abs(determinante) < 1e-12:
        raise ErrorEsqueleto("Arranques distintos con lados colineales incompatibles")
    valor_izquierdo = izquierda.desfase(tiempo)
    valor_derecho = derecha.desfase(tiempo)
    return (
        (valor_izquierdo * d - b * valor_derecho) / determinante,
        (a * valor_derecho - valor_izquierdo * c) / determinante,
    )


def esqueleto(
    poligonos,
    velocidades,
    tiempo_inicial=0.0,
    tiempo_final=None,
    margen_evento=1e-09,
    *,
    arranques=None,
):
    """Contrae el frente ponderado; no modifica los puntos para separar empates."""
    return _esqueleto(
        poligonos, velocidades, tiempo_inicial, tiempo_final, margen_evento, arranques=arranques
    )


# Los colaboradores reciben las capturas al llamar: los cambios de widgets y frentes siguen siendo actuales.
def _frente_etiqueta(e):
    return e[0]


def _frente_traza(v, p, t, *, segmentos, etiqueta):
    a = (v.punto_inicial[0], v.punto_inicial[1], v.tiempo_inicial)
    b = (p[0], p[1], t)
    if math.dist(a, b) > PRECISION_ESQUELETO:
        segmentos.append((a, b, {etiqueta(v.lado_izquierdo), etiqueta(v.lado_derecho)}))


def _frente_miembros(frente):
    resultado = []
    inicio = frente["inicio"]
    v = inicio
    while True:
        resultado.append(v)
        v = v.siguiente
        if v is inicio or len(resultado) > 100000:
            break
    return resultado


def _frente_degenerado(frente, t, *, miembros):
    cadena = miembros(frente)
    puntos = [m.posicion(t) for m in cadena]
    if len(cadena) < 3:
        return True
    return abs(_area(puntos)) < 1e-10 * max(1.0, _extension(puntos) ** 2)


def _frente_finalizar(frente, t, *, miembros, traza, segmentos, etiqueta):
    """Operación del frente ponderado adaptado."""
    cadena = miembros(frente)
    puntos = [m.posicion(t) for m in cadena]
    for m, p in zip(cadena, puntos):
        traza(m, p, t)
    for i, m in enumerate(cadena):
        a, b = (puntos[i], puntos[(i + 1) % len(cadena)])
        if math.dist(a, b) > PRECISION_ESQUELETO:
            segmentos.append(
                (
                    (a[0], a[1], t),
                    (b[0], b[1], t),
                    {
                        etiqueta(m.lado_derecho),
                        etiqueta(cadena[(i + 1) % len(cadena)].lado_izquierdo),
                    },
                )
            )


def _frente_entrante(v, *, rectas):
    d1 = rectas[v.lado_izquierdo].direccion
    d2 = rectas[v.lado_derecho].direccion
    return d1[0] * d2[1] - d1[1] * d2[0] < -1e-12


def _frente_encuentro_total(frente, otro, desde, *, miembros, margen_evento, rectas):
    """Detecta anillos opuestos que se extinguen juntos, sin separar sus empates."""
    cadena = miembros(frente)
    contraria = miembros(otro)
    if len(cadena) != len(contraria):
        return None
    primero = cadena[0]
    for inicio, segundo in enumerate(contraria):
        velocidades = [primero.velocidad[i] - segundo.velocidad[i] for i in range(2)]
        eje = max(range(2), key=lambda i: abs(velocidades[i]))
        if abs(velocidades[eje]) <= 1e-12:
            continue
        a = primero.punto_inicial[eje] - primero.velocidad[eje] * primero.tiempo_inicial
        b = segundo.punto_inicial[eje] - segundo.velocidad[eje] * segundo.tiempo_inicial
        tiempo = (b - a) / velocidades[eje]
        if tiempo < desde - margen_evento:
            continue
        tiempo = max(tiempo, desde)
        iguales = all(
            math.dist(v.posicion(tiempo), contraria[(inicio - i) % len(cadena)].posicion(tiempo))
            <= 1e-7
            for i, v in enumerate(cadena)
        )
        opuestos = all(
            sum(
                rectas[v.lado_derecho].normal[j]
                * rectas[contraria[(inicio - i - 1) % len(cadena)].lado_derecho].normal[j]
                for j in range(2)
            )
            < -1 + 1e-10
            for i, v in enumerate(cadena)
        )
        if iguales and opuestos:
            return tiempo
    return None


def _frente_vertices_simultaneos(activos, desde, *, miembros, entrante):
    """Dos vértices entrantes que llegan a la vez al mismo punto.

    Es la cubierta en T con los hombros alineados: ningún lado desaparece y
    ningún vértice cae en el interior de un lado, así que los otros eventos
    no lo ven."""
    entrantes = [v for frente in activos for v in miembros(frente) if entrante(v)]
    mejor = None
    for i, p in enumerate(entrantes):
        for q in entrantes[i + 1 :]:
            if p.siguiente is q or q.siguiente is p:
                continue
            relativa = [p.velocidad[k] - q.velocidad[k] for k in range(2)]
            eje = max(range(2), key=lambda k: abs(relativa[k]))
            if abs(relativa[eje]) <= 1e-12:
                continue
            a = p.punto_inicial[eje] - p.velocidad[eje] * p.tiempo_inicial
            b = q.punto_inicial[eje] - q.velocidad[eje] * q.tiempo_inicial
            tiempo = (b - a) / relativa[eje]
            if tiempo < desde - 1e-7:
                continue
            tiempo = max(tiempo, desde)
            if math.dist(p.posicion(tiempo), q.posicion(tiempo)) > 1e-7:
                continue
            if mejor is None or tiempo < mejor[0]:
                mejor = (tiempo, 3, (p, q))
    return mejor


def _frente_cruzar(p, q, t, *, traza, rectas, activos, miembros, degenerado, finalizar):
    """Cada lado de ``p`` pasa a encontrarse con el opuesto de ``q``: el frente
    se parte en dos, o se funden dos anillos distintos."""
    punto = p.posicion(t)
    traza(p, punto, t)
    traza(q, punto, t)
    p.activo = q.activo = False
    uno = _Vertice(punto, t, p.lado_izquierdo, q.lado_derecho)
    dos = _Vertice(punto, t, q.lado_izquierdo, p.lado_derecho)
    for nuevo, previo, siguiente in (
        (uno, p.anterior, q.siguiente),
        (dos, q.anterior, p.siguiente),
    ):
        nuevo.anterior, nuevo.siguiente = previo, siguiente
        previo.siguiente = nuevo
        siguiente.anterior = nuevo
        nuevo.velocidad = _velocidad(rectas[nuevo.lado_izquierdo], rectas[nuevo.lado_derecho])
    fusion = p.frente is not q.frente
    activos.remove(p.frente)
    if fusion:
        activos.remove(q.frente)
    for nuevo in (uno,) if fusion else (uno, dos):
        frente = {"inicio": nuevo}
        cadena = miembros(frente)
        for m in cadena:
            m.frente = frente
        if len(cadena) >= 3 and not degenerado(frente, t):
            activos.append(frente)
        else:
            finalizar(frente, t)


def _iniciar_frentes(
    *, arranques, frentes, poligonos, rectas, segmentos, tiempo_inicial, velocidades
):
    # El anillo se identifica por su posición: id() de una lista ya liberada puede repetirse.
    for anillo, (puntos, etiquetas) in enumerate(poligonos):
        puntos = [tuple(map(float, p)) for p in puntos]
        n = len(puntos)
        if n < 3:
            continue
        for i in range(n):
            etiqueta = etiquetas[i]
            recta = _Recta(
                puntos[i],
                puntos[(i + 1) % n],
                float(velocidades[etiqueta]),
                tiempo_inicial if arranques is None else arranques[etiqueta],
            )
            clave = (etiqueta, i, anillo)
            rectas[clave] = recta
        vertices = []
        for i in range(n):
            eL = (etiquetas[i - 1], (i - 1) % n, anillo)
            eR = (etiquetas[i], i, anillo)
            punto = puntos[i]
            if arranques is not None:
                punto = _interseccion_inicial(rectas[eL], rectas[eR], tiempo_inicial)
            vertices.append(_Vertice(punto, tiempo_inicial, eL, eR))
        for i, vertice in enumerate(vertices):
            a = vertice.punto_inicial
            b = vertices[(i + 1) % n].punto_inicial
            segmentos.append(
                ((a[0], a[1], tiempo_inicial), (b[0], b[1], tiempo_inicial), {etiquetas[i]})
            )
        frente = {"vertices": vertices}
        for i, v in enumerate(vertices):
            v.anterior = vertices[i - 1]
            v.siguiente = vertices[(i + 1) % n]
            v.frente = frente
            v.velocidad = _velocidad(rectas[v.lado_izquierdo], rectas[v.lado_derecho])
        frentes.append(frente)


def _buscar_evento(
    *,
    activos,
    ahora,
    encuentro_total,
    entrante,
    margen_evento,
    miembros,
    rectas,
    vertices_simultaneos,
):
    evento = None
    candidatos = [m for f in activos for m in miembros(f)]
    for indice, frente in enumerate(activos):
        for otro in activos[indice + 1 :]:
            instante = encuentro_total(frente, otro, ahora)
            if instante is not None and (evento is None or instante < evento[0]):
                evento = (instante, 2, (frente, otro))
    for frente in activos:
        cadena = miembros(frente)
        for primero in cadena:
            segundo = primero.siguiente
            recta = rectas[primero.lado_derecho]
            pa = (
                primero.punto_inicial[0] - primero.velocidad[0] * primero.tiempo_inicial,
                primero.punto_inicial[1] - primero.velocidad[1] * primero.tiempo_inicial,
            )
            pb = (
                segundo.punto_inicial[0] - segundo.velocidad[0] * segundo.tiempo_inicial,
                segundo.punto_inicial[1] - segundo.velocidad[1] * segundo.tiempo_inicial,
            )
            c = (pb[0] - pa[0]) * recta.direccion[0] + (pb[1] - pa[1]) * recta.direccion[1]
            k = (segundo.velocidad[0] - primero.velocidad[0]) * recta.direccion[0] + (
                segundo.velocidad[1] - primero.velocidad[1]
            ) * recta.direccion[1]
            if k < -1e-12:
                t = -c / k
                if t >= ahora - 1e-07:
                    t = max(t, ahora)
                    if (
                        evento is None
                        or t < evento[0] - margen_evento
                        or (abs(t - evento[0]) <= margen_evento and evento[1] == 1)
                    ):
                        evento = (t, 0, (primero, segundo))
        for vertice in cadena:
            if not entrante(vertice):
                continue
            for extremo_inicial in candidatos:
                extremo_final = extremo_inicial.siguiente
                if extremo_inicial is vertice or extremo_final is vertice:
                    continue
                recta = rectas[extremo_inicial.lado_derecho]
                q = (
                    vertice.punto_inicial[0] - vertice.velocidad[0] * vertice.tiempo_inicial,
                    vertice.punto_inicial[1] - vertice.velocidad[1] * vertice.tiempo_inicial,
                )
                den = (
                    recta.normal[0] * vertice.velocidad[0]
                    + recta.normal[1] * vertice.velocidad[1]
                    - recta.rapidez
                )
                if den > -1e-12:
                    continue
                num = (
                    recta.constante
                    - recta.rapidez * recta.tiempo_inicial
                    - (recta.normal[0] * q[0] + recta.normal[1] * q[1])
                )
                t = num / den
                if t < ahora - 1e-07:
                    continue
                t = max(t, ahora)
                if evento is not None and t > evento[0] + margen_evento:
                    continue
                punto_evento = vertice.posicion(t)
                xa, ya = extremo_inicial.posicion(t)
                xb, yb = extremo_final.posicion(t)
                u = (punto_evento[0] - xa) * recta.direccion[0] + (
                    punto_evento[1] - ya
                ) * recta.direccion[1]
                ub = (xb - xa) * recta.direccion[0] + (yb - ya) * recta.direccion[1]
                tol = 1e-07
                if ub < tol or u < tol or u > ub - tol:
                    continue
                if evento is None or t < evento[0] - margen_evento:
                    evento = (t, 1, (vertice, extremo_inicial, extremo_final))
    encuentro = vertices_simultaneos(activos, ahora)
    if encuentro is not None and (evento is None or encuentro[0] <= evento[0] + margen_evento):
        evento = encuentro
    return evento


def _iterar_frentes(
    *,
    activos,
    ahora,
    cruzar,
    degenerado,
    encuentro_total,
    entrante,
    etiqueta,
    finalizar,
    iteraciones,
    margen_evento,
    miembros,
    rectas,
    segmentos,
    tiempo_final,
    traza,
    vertices_simultaneos,
):
    while activos:
        iteraciones += 1
        if iteraciones > 20000:
            raise ErrorEsqueleto("El esqueleto no converge para este contorno")
        evento = _buscar_evento(
            activos=activos,
            ahora=ahora,
            encuentro_total=encuentro_total,
            entrante=entrante,
            margen_evento=margen_evento,
            miembros=miembros,
            rectas=rectas,
            vertices_simultaneos=vertices_simultaneos,
        )
        if evento is None:
            break
        t, tipo, datos = evento
        if tiempo_final is not None and t > tiempo_final + margen_evento:
            break
        ahora = t
        if tipo == 2:
            # El patio y el exterior coinciden por completo: ambos dejan sus
            # trazas sobre la misma cumbrera cerrada y no queda un frente activo.
            for frente in datos:
                finalizar(frente, t)
                activos.remove(frente)
            continue
        if tipo == 3:
            cruzar(*datos, t)
            continue
        if tipo == 0:
            primero, segundo = datos
            frente = primero.frente
            punto_evento = primero.posicion(t)
            punto_segundo = segundo.posicion(t)
            punto_evento = (
                (punto_evento[0] + punto_segundo[0]) / 2,
                (punto_evento[1] + punto_segundo[1]) / 2,
            )
            traza(primero, punto_evento, t)
            traza(segundo, punto_evento, t)
            primero.activo = segundo.activo = False
            if primero.anterior is segundo.siguiente:
                tercero = primero.anterior
                traza(tercero, punto_evento, t)
                tercero.activo = False
                activos.remove(frente)
                continue
            nuevo = _Vertice(punto_evento, t, primero.lado_izquierdo, segundo.lado_derecho)
            nuevo.anterior, nuevo.siguiente = (primero.anterior, segundo.siguiente)
            primero.anterior.siguiente = nuevo
            segundo.siguiente.anterior = nuevo
            nuevo.frente = frente
            nuevo.velocidad = _velocidad(rectas[nuevo.lado_izquierdo], rectas[nuevo.lado_derecho])
            frente["inicio"] = nuevo
            cadena = miembros(frente)
            if len(cadena) >= 3 and degenerado(frente, t):
                finalizar(frente, t)
                activos.remove(frente)
            elif len(cadena) == 2:
                o = nuevo.siguiente
                po = o.posicion(t)
                traza(o, po, t)
                if math.dist(punto_evento, po) > PRECISION_ESQUELETO:
                    segmentos.append(
                        (
                            (punto_evento[0], punto_evento[1], t),
                            (po[0], po[1], t),
                            {etiqueta(nuevo.lado_izquierdo), etiqueta(nuevo.lado_derecho)},
                        )
                    )
                activos.remove(frente)
        else:
            vertice, extremo_inicial, extremo_final = datos
            frente = vertice.frente
            punto_evento = vertice.posicion(t)
            traza(vertice, punto_evento, t)
            vertice.activo = False
            nuevo_izquierdo = _Vertice(
                punto_evento, t, vertice.lado_izquierdo, extremo_inicial.lado_derecho
            )
            nuevo_derecho = _Vertice(
                punto_evento, t, extremo_inicial.lado_derecho, vertice.lado_derecho
            )
            nuevo_izquierdo.anterior, nuevo_izquierdo.siguiente = (vertice.anterior, extremo_final)
            vertice.anterior.siguiente = nuevo_izquierdo
            extremo_final.anterior = nuevo_izquierdo
            nuevo_derecho.anterior, nuevo_derecho.siguiente = (extremo_inicial, vertice.siguiente)
            extremo_inicial.siguiente = nuevo_derecho
            vertice.siguiente.anterior = nuevo_derecho
            otro_frente = extremo_inicial.frente
            fusion = otro_frente is not frente
            activos.remove(frente)
            if fusion:
                activos.remove(otro_frente)
            for nuevo in (nuevo_izquierdo, nuevo_derecho):
                nuevo.velocidad = _velocidad(
                    rectas[nuevo.lado_izquierdo], rectas[nuevo.lado_derecho]
                )
            inicios = (nuevo_izquierdo,) if fusion else (nuevo_izquierdo, nuevo_derecho)
            for nuevo in inicios:
                nuevo_frente = {"inicio": nuevo}
                cadena = miembros(nuevo_frente)
                for m in cadena:
                    m.frente = nuevo_frente
                if len(cadena) >= 3 and degenerado(nuevo_frente, t):
                    finalizar(nuevo_frente, t)
                elif len(cadena) >= 3:
                    activos.append(nuevo_frente)
                elif len(cadena) == 2:
                    o = nuevo.siguiente
                    po = o.posicion(t)
                    traza(o, po, t)
                    if math.dist(punto_evento, po) > PRECISION_ESQUELETO:
                        segmentos.append(
                            (
                                (punto_evento[0], punto_evento[1], t),
                                (po[0], po[1], t),
                                {etiqueta(nuevo.lado_izquierdo), etiqueta(nuevo.lado_derecho)},
                            )
                        )
    frentes_finales = []
    return ahora, frentes_finales


def _esqueleto(
    poligonos,
    velocidades,
    tiempo_inicial=0.0,
    tiempo_final=None,
    margen_evento=1e-09,
    intento=0,
    arranques=None,
):
    """Eventos de colapso, separación y fusión de anillos exteriores e interiores."""
    rectas = {}
    segmentos = []
    frentes = []
    _iniciar_frentes(
        arranques=arranques,
        frentes=frentes,
        poligonos=poligonos,
        rectas=rectas,
        segmentos=segmentos,
        tiempo_inicial=tiempo_inicial,
        velocidades=velocidades,
    )

    def etiqueta(e):
        return _frente_etiqueta(
            e,
        )

    def traza(v, p, t):
        return _frente_traza(
            v,
            p,
            t,
            segmentos=segmentos,
            etiqueta=etiqueta,
        )

    def miembros(frente):
        return _frente_miembros(
            frente,
        )

    for frente in frentes:
        frente["inicio"] = frente["vertices"][0]

    def degenerado(frente, t):
        return _frente_degenerado(
            frente,
            t,
            miembros=miembros,
        )

    def finalizar(frente, t):
        return _frente_finalizar(
            frente,
            t,
            miembros=miembros,
            traza=traza,
            segmentos=segmentos,
            etiqueta=etiqueta,
        )

    def entrante(v):
        return _frente_entrante(
            v,
            rectas=rectas,
        )

    def encuentro_total(frente, otro, desde):
        return _frente_encuentro_total(
            frente,
            otro,
            desde,
            miembros=miembros,
            margen_evento=margen_evento,
            rectas=rectas,
        )

    def vertices_simultaneos(activos, desde):
        return _frente_vertices_simultaneos(
            activos,
            desde,
            miembros=miembros,
            entrante=entrante,
        )

    def cruzar(p, q, t):
        return _frente_cruzar(
            p,
            q,
            t,
            traza=traza,
            rectas=rectas,
            activos=activos,
            miembros=miembros,
            degenerado=degenerado,
            finalizar=finalizar,
        )

    ahora = tiempo_inicial
    activos = [l for l in frentes]
    iteraciones = 0
    ahora, frentes_finales = _iterar_frentes(
        activos=activos,
        ahora=ahora,
        cruzar=cruzar,
        degenerado=degenerado,
        encuentro_total=encuentro_total,
        entrante=entrante,
        etiqueta=etiqueta,
        finalizar=finalizar,
        iteraciones=iteraciones,
        margen_evento=margen_evento,
        miembros=miembros,
        rectas=rectas,
        segmentos=segmentos,
        tiempo_final=tiempo_final,
        traza=traza,
        vertices_simultaneos=vertices_simultaneos,
    )
    if activos and tiempo_final is not None:
        for frente in activos:
            cadena = miembros(frente)
            puntos, etiquetas = ([], [])
            for m in cadena:
                p = m.posicion(tiempo_final)
                traza(m, p, tiempo_final)
                puntos.append(p)
            for m in cadena:
                etiquetas.append(etiqueta(m.lado_derecho))
            for i, m in enumerate(cadena):
                a = puntos[i]
                b = puntos[(i + 1) % len(cadena)]
                if math.dist(a, b) > PRECISION_ESQUELETO:
                    segmentos.append(
                        (
                            (a[0], a[1], tiempo_final),
                            (b[0], b[1], tiempo_final),
                            {etiqueta(m.lado_derecho)},
                        )
                    )
            cp, cl = ([], [])
            for i in range(len(puntos)):
                if math.dist(puntos[i], puntos[(i + 1) % len(puntos)]) > 1e-07:
                    cp.append(puntos[i])
                    cl.append(etiquetas[i])
            if len(cp) >= 3 and _area(cp) > PRECISION_ESQUELETO:
                frentes_finales.append((cp, cl))
    elif activos:
        for frente in activos:
            if degenerado(frente, ahora):
                finalizar(frente, ahora)
            else:
                raise ErrorEsqueleto("El frente no se cierra: dominio automático no resuelto")
    return (segmentos, frentes_finales)


def _soldar(segmentos, tol):
    """Une puntos por distancia y combina las etiquetas incidentes."""
    representantes = []
    celdas = {}

    def representante(p):
        k = (math.floor(p[0] / tol), math.floor(p[1] / tol), math.floor(p[2] / tol))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in celdas.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        if math.dist(representantes[j], p) <= tol:
                            return j
        representantes.append(p)
        celdas.setdefault(k, []).append(len(representantes) - 1)
        return len(representantes) - 1

    resultado = []
    vistos = {}
    for a, b, f in segmentos:
        ia, ib = (representante(a), representante(b))
        if ia == ib:
            continue
        clave = (min(ia, ib), max(ia, ib))
        if clave in vistos:
            vistos[clave][2].update(f)
            continue
        item = (representantes[ia], representantes[ib], set(f))
        vistos[clave] = item
        resultado.append(item)
    return resultado


def panos_de_segmentos(segmentos, etiquetas, tol=0.0001):
    """Recorre las trazas cerradas de cada lado del contorno."""
    segmentos = _soldar(segmentos, tol)
    resultado = {}
    for f in etiquetas:
        propios = [s for s in segmentos if f in s[2]]
        if not propios:
            continue
        restantes = list(propios)
        while restantes:
            anillo, usados = _recorrer(restantes)
            if not usados:
                break
            if anillo and len(anillo) >= 3:
                resultado.setdefault(f, []).append(anillo)
            restantes = [s for i, s in enumerate(restantes) if i not in usados]
    return resultado


def _recorrer(segmentos):

    def clave(p):
        return (p[0], p[1], p[2])

    adyacencias = {}
    for i, (a, b, _f) in enumerate(segmentos):
        adyacencias.setdefault(clave(a), []).append((i, b, a))
        adyacencias.setdefault(clave(b), []).append((i, a, b))
    usados = set()
    a0, b0, _ = segmentos[0]
    anillo = [a0]
    usados.add(0)
    actual = b0
    for _ in range(len(segmentos) + 2):
        if clave(actual) == clave(a0):
            return (anillo, usados)
        anillo.append(actual)
        siguiente = None
        for i, otro, _me in adyacencias.get(clave(actual), []):
            if i not in usados:
                siguiente = (i, otro)
                break
        if siguiente is None:
            return (None, usados)
        usados.add(siguiente[0])
        actual = siguiente[1]
    return (None, usados)
