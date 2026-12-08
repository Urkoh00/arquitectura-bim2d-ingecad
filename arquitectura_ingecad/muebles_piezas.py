# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: piezas físicas del mismo diseño paramétrico de planta, sin extruir sus líneas auxiliares.
from .muebles_tipos import ANCLAJES


def _zona_asiento(puntos, x0, y0, x1, y1):
    """Recorta una zona en los ejes físicos del asiento, sin conservar cierres de bucle."""
    origen = puntos[0]
    lateral = tuple(puntos[1][i] - origen[i] for i in range(2))
    fondo = tuple(puntos[3][i] - origen[i] for i in range(2))
    return [
        tuple(origen[i] + x * lateral[i] + y * fondo[i] for i in range(2))
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    ]


def construir(datos, trazos):
    """Muebles esquemáticos de arquitectura, no modelos de fabricación.

    Los perfiles visibles se toman del trazador común. Las patas, carcasas y
    cuerpos ocultos se dimensionan aquí desde la misma definición. Una junta
    pequeña entre piezas evita caras duplicadas sin inflar sus cantidades.
    """
    if datos["solo_2d"]:
        return []
    from .geom import polygon

    alto = datos["height"]
    ancho = datos["width"]
    fondo = datos["depth"]
    ancla_x, ancla_y = ANCLAJES[datos["punto_insercion"]]
    junta = min(0.0005, min(alto, ancho, fondo) / 100)
    separacion_z = junta / alto
    separacion_x = junta / ancho
    separacion_y = junta / fondo
    piezas = []
    tipo = datos["furniture_type"]

    def rectangulo(x, y, largo, profundidad):
        return [
            ((a - ancla_x) * ancho, (b - ancla_y) * fondo)
            for a, b in (
                (x, y),
                (x + largo, y),
                (x + largo, y + profundidad),
                (x, y + profundidad),
            )
        ]

    def agregar(nombre, perfil, inferior, superior, material="Madera", huecos=()):
        if superior - inferior <= separacion_z:
            return
        piezas.append(
            {
                "nombre": nombre,
                "perfil": perfil,
                "huecos": list(huecos),
                "z0": inferior * alto,
                "z1": superior * alto,
                "material": material,
            }
        )

    def caja(nombre, x, y, largo, profundidad, inferior, superior, material="Madera"):
        agregar(
            nombre, rectangulo(x, y, largo, profundidad), inferior, superior, material
        )

    def patas(techo, huella=(0, 0, 1, 1), material="Madera"):
        x, y, largo, profundidad = huella
        for a in (x + largo * 0.08, x + largo * 0.84):
            for b in (y + profundidad * 0.08, y + profundidad * 0.84):
                caja(
                    "Pata",
                    a,
                    b,
                    largo * 0.08,
                    profundidad * 0.08,
                    0,
                    techo - separacion_z,
                    material,
                )

    def carcasa(abierta=False, material="Madera"):
        exterior = rectangulo(0, 0, 1, 1)
        interior = rectangulo(0.035, -0.02, 0.93, 0.985)
        agregar("Fondo inferior", exterior, 0, 0.035, material)
        agregar(
            "Carcasa",
            exterior,
            0.035 + separacion_z,
            0.965 - separacion_z,
            material=material,
            huecos=[interior],
        )
        agregar("Tapa", exterior, 0.965, 1, material)
        cantidad = datos.get("modules", 3)
        if abierta:
            for indice in range(1, cantidad):
                x = 0.035 + 0.93 * indice / cantidad
                caja(
                    "División vertical",
                    x,
                    0.035 + separacion_y,
                    min(0.018 / ancho, 0.1 / cantidad),
                    0.93 - 2 * separacion_y,
                    0.035 + separacion_z,
                    0.965 - separacion_z,
                )
            # Las baldas son piezas reales: también se ven en sección.
            for indice in range(1, min(cantidad, 8) + 1):
                cota = 0.1 + 0.8 * indice / (min(cantidad, 8) + 1)
                caja(
                    "Balda",
                    0.035 + separacion_x,
                    0.035 + separacion_y,
                    0.93 - 2 * separacion_x,
                    0.93 - 2 * separacion_y,
                    cota,
                    cota + 0.015,
                )

    if tipo.startswith("cama_") or tipo in ("canape", "litera", "cuna"):
        patas(0.16)
        niveles = (
            ((0.12, 0.24, 0.31), (0.70, 0.82, 0.88))
            if tipo == "litera"
            else ((0.16, 0.33, 0.45),)
            if tipo == "cuna"
            else ((0.16, 0.42, 0.55),)
        )
        for inferior, soporte, colchon in niveles:
            caja("Bastidor", 0, 0, 1, 0.91, inferior, soporte)
            caja(
                "Colchón",
                0.02,
                0.02,
                0.96,
                0.88,
                soporte + separacion_z,
                colchon,
                "Tapizado",
            )
            cantidad = 2 if tipo in ("cama_doble", "canape") else 0 if tipo == "cuna" else 1
            for indice in range(cantidad):
                perfil = trazos[2 + indice]["points"]
                agregar(
                    "Almohada",
                    perfil,
                    colchon + separacion_z,
                    min(0.99, colchon + 0.08),
                    "Tapizado",
                )
        agregar("Cabecero", trazos[1]["points"], 0, 1)
        if tipo == "cuna":
            agregar("Piecero", trazos[2]["points"], 0, 1)
        if tipo in ("litera", "cuna"):
            for x in (0, 0.965):
                caja("Montante", x, 0.02, 0.035, 0.035, 0, 1)
                caja("Baranda", x, 0.08, 0.035, 0.78, 0.94, 1)
    elif tipo == "puf":
        patas(0.08)
        agregar("Cuerpo tapizado", trazos[0]["points"], 0.08, 0.82, "Tapizado")
        agregar(
            "Cojín superior", trazos[1]["points"], 0.82 + separacion_z, 1, "Tapizado"
        )
    elif tipo in ("silla", "asiento_ducha"):
        patas(0.5)
        agregar("Asiento", trazos[0]["points"], 0.5, 0.6, "Tapizado")
        agregar("Respaldo", trazos[1]["points"], 0.6 + separacion_z, 1, "Madera")
    elif tipo in (
        "sofa_2",
        "sofa_3",
        "sofa_l",
        "sillon",
        "silla",
        "puf",
        "asiento_ducha",
    ):
        if tipo == "sofa_l":
            # Los apoyos siguen las dos alas: una pata en el rectángulo
            # envolvente podría quedar flotando en el entrante libre.
            for x, y in (
                (0.08, 0.08),
                (0.28, 0.08),
                (0.08, 0.84),
                (0.84, 0.84),
                (0.30, 0.60),
                (0.84, 0.60),
            ):
                caja("Pata", x, y, 0.08, 0.08, 0, 0.18 - separacion_z)
        else:
            patas(0.18)
        agregar("Bastidor", trazos[0]["points"], 0.18, 0.45)
        if tipo == "sofa_l":
            caja("Respaldo", 0.02, 0.91, 0.96, 0.09, 0.45 + separacion_z, 1, "Tapizado")
            cojines = trazos[2:5]
        else:
            agregar("Respaldo", trazos[1]["points"], 0.45 + separacion_z, 1, "Tapizado")
            plazas = {"sofa_2": 2, "sofa_3": 3}.get(tipo, 1)
            cojines = trazos[2 : 2 + plazas]
        for trazo in cojines:
            agregar("Cojín", trazo["points"], 0.45 + separacion_z, 0.65, "Tapizado")
        if tipo in ("sofa_2", "sofa_3", "sillon", "sofa_l"):
            caja(
                "Brazo izquierdo",
                0,
                0.03,
                0.08,
                0.77,
                0.45 + separacion_z,
                0.8,
                "Tapizado",
            )
            comienzo = 0.55 if tipo == "sofa_l" else 0.03
            caja(
                "Brazo derecho",
                0.92,
                comienzo,
                0.08,
                0.8 - comienzo,
                0.45 + separacion_z,
                0.8,
                "Tapizado",
            )
    elif tipo in (
        "mesa_comedor",
        "mesa_redonda",
        "mesa_ovalada",
        "mesa_centro",
        "mesa_jardin",
    ):
        perfil = trazos[0]["points"]
        agregar("Tablero", perfil, 0.93, 1)
        patas(
            0.93,
            (0.2, 0.28, 0.6, 0.44)
            if tipo == "mesa_comedor"
            else (0.25, 0.25, 0.5, 0.5),
        )
        if tipo in ("mesa_comedor", "mesa_redonda", "mesa_ovalada"):
            for trazo in trazos[1:]:
                if not trazo["closed"]:
                    continue
                agregar("Asiento", trazo["points"], 0.55, 0.62, "Tapizado")
                # El orden del perfil conserva frente, lateral y fondo después
                # de orientar la silla; la caja de ejes perdería ese marco.
                puntos = trazo['points']
                perfil_respaldo = _zona_asiento(puntos, 0, 0.9, 1, 1)
                agregar(
                    "Respaldo de silla",
                    perfil_respaldo,
                    0.62 + separacion_z,
                    1,
                    "Tapizado",
                )
                perfil_pata = _zona_asiento(puntos, 0, 0, 0.12, 0.12)
                agregar("Soporte de silla", perfil_pata, 0, 0.55 - separacion_z)
    elif tipo in ("inodoro", "inodoro_suspendido"):
        taza = trazos[1]["points"]
        # Se recorta bajo la cisterna para no sumar dos veces el material común.
        limite = (0.74 - ancla_y) * fondo
        taza = polygon.clip_halfplane(taza, (0, limite), (-1, 0))
        agregar("Pie", taza, 0, 0.2, "Cerámica")
        agregar(
            "Taza", taza, 0.2 + separacion_z, 0.68, "Cerámica", [trazos[2]["points"]]
        )
        caja(
            "Cisterna",
            0,
            0.74 + separacion_y,
            1,
            0.26 - separacion_y,
            0.2,
            1,
            "Cerámica",
        )
    elif tipo in (
        "lavabo",
        "bide",
        "banera",
        "banera_hidromasaje",
        "ducha",
        "fregadero",
        "fregadero_doble",
        "doble_lavabo",
        "mueble_lavabo",
        "lavadero",
    ):
        exterior = trazos[0]["points"]
        if tipo == "ducha":
            agregar("Plato", exterior, 0, 1, "Cerámica")
        else:
            doble = tipo in ("fregadero_doble", "doble_lavabo")
            huecos = (
                [trazos[1]["points"], trazos[3]["points"]]
                if doble
                else [trazos[1]["points"]]
            )
            comienzo_vaso = 0.18 if tipo in ("banera", "banera_hidromasaje") else 0.8
            if comienzo_vaso == 0.8:
                # El vaso poco profundo se apoya en su mueble: no es un pozo del alto total.
                interior = rectangulo(0.035, 0.035, 0.93, 0.93)
                agregar("Zócalo", exterior, 0, 0.035)
                agregar(
                    "Mueble de apoyo",
                    exterior,
                    0.035 + separacion_z,
                    comienzo_vaso - separacion_z,
                    huecos=[interior],
                )
            else:
                agregar("Base", exterior, 0, comienzo_vaso, "Cerámica")
            agregar(
                "Vaso y borde",
                exterior,
                comienzo_vaso + separacion_z,
                1,
                "Cerámica",
                huecos,
            )
    elif tipo in (
        "encimera_l",
        "isla_cocina",
        "encimera_recta",
        "modulo_bajo",
        "modulo_alto",
        "columna_cocina",
        "armario_exento",
        "mesita",
        "mesita_doble",
        "comoda",
        "aparador",
        "vitrina",
        "libreria",
        "estanteria",
        "mueble_tv",
        "consola",
        "tocador",
        "escritorio",
    ):
        if tipo == "encimera_l":
            from .muebles_frentes import franja

            banda = franja(datos)
            huecos = [
                rectangulo(0, -0.1, 1, 0.1 + banda / fondo),
                rectangulo(0.25 - banda / ancho, 0.3, banda / ancho, 0.7),
            ]
            agregar("Base en L", trazos[0]["points"], 0, 0.035)
            agregar(
                "Carcasa en L",
                trazos[0]["points"],
                0.035 + separacion_z,
                0.965 - separacion_z,
                huecos=huecos,
            )
            agregar("Tapa en L", trazos[0]["points"], 0.965, 1)
        elif tipo in ("escritorio", "tocador", "consola"):
            agregar("Tablero", trazos[0]["points"], 0.93, 1)
            patas(0.93)
        else:
            carcasa(tipo in ("libreria", "estanteria"))
    elif tipo == "barra_taburetes":
        agregar("Tablero de barra", trazos[0]["points"], 0.94, 1)
        patas(0.94, (0, 0.35, 1, 0.65))
        for trazo in trazos[1:4]:
            agregar("Taburete", trazo["points"], 0, 0.7, "Madera")
    elif tipo == "banco_jardin":
        agregar("Asiento", trazos[0]["points"], 0.48, 0.55)
        caja("Respaldo", 0.02, 0.85, 0.96, 0.15, 0.55 + separacion_z, 1)
        patas(0.48)
    elif tipo == "macetero":
        agregar("Base del macetero", trazos[0]["points"], 0, 0.08, "Cerámica")
        agregar(
            "Pared del macetero",
            trazos[0]["points"],
            0.08 + separacion_z,
            1,
            "Cerámica",
            [trazos[1]["points"]],
        )
    elif tipo in ("placa", "placa_gas", "placa_vitro"):
        agregar("Base de placa", trazos[0]["points"], 0, 0.6, "Metal")
        for trazo in trazos[1:]:
            if trazo["closed"] and len(trazo["points"]) >= 12:
                agregar(
                    "Foco de cocción", trazo["points"], 0.6 + separacion_z, 1, "Metal"
                )
    elif tipo == "campana":
        agregar("Cuerpo inferior", trazos[0]["points"], 0, 0.2, "Metal")
        agregar(
            "Cuerpo de extracción",
            trazos[1]["points"],
            0.2 + separacion_z,
            0.65,
            "Metal",
        )
        agregar("Chimenea", trazos[2]["points"], 0.65 + separacion_z, 1, "Metal")
    elif tipo in ("televisor", "ordenador"):
        caja("Peana", 0.3, 0, 0.4, 1, 0, 0.05, "Metal")
        caja(
            "Soporte de pantalla",
            0.46,
            0.7,
            0.08,
            0.12,
            0.05 + separacion_z,
            0.18,
            "Metal",
        )
        caja("Pantalla", 0, 0.85, 1, 0.15, 0.18 + separacion_z, 1, "Vidrio")
        if tipo == "ordenador":
            caja("Teclado", 0.1, 0.05, 0.8, 0.3, 0.05 + separacion_z, 0.1, "Metal")
    elif tipo == "mampara":
        agregar("Paño de vidrio", trazos[0]["points"], 0, 1, "Vidrio")
    elif tipo == "radiador":
        caja("Colector posterior", 0, 0.7, 1, 0.3, 0, 1, "Metal")
        for indice in range(8):
            caja(
                "Aleta del radiador",
                0.08 + indice * 0.105,
                0,
                0.06,
                0.7,
                0.05,
                0.95,
                "Metal",
            )
    elif tipo == "aparcabicis":
        # Una peana y aros rectos, ligeros y proporcionados a la huella elegida.
        agregar("Peana", trazos[0]["points"], 0, 0.08, "Metal")
        for trazo in trazos[1:]:
            agregar("Soporte", trazo["points"], 0.08 + separacion_z, 1, "Metal")
    elif tipo in (
        "frigorifico",
        "congelador",
        "lavavajillas",
        "lavadora",
        "secadora",
        "vinoteca",
        "horno",
        "microondas",
        "caldera",
    ):
        carcasa(material="Metal")
    else:
        # Aparatos y accesorios compactos: envolvente física esquemática, no una línea extruida.
        agregar("Carcasa del equipo", trazos[0]["points"], 0, 1, "Metal")
    from .muebles_frentes import piezas as frentes

    piezas.extend(frentes(datos))
    return piezas
