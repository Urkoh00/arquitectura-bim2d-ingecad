# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: temperatura y humedad medias de enero por provincia, para comprobar condensaciones.
"""Condiciones exteriores de enero (DA DB-HE/2, tabla C.1), sin interfaz.

Valores de la capital de cada provincia. Para una localidad situada a más
altura que la capital se aplica el apartado 2.1 del mismo documento: un grado
menos por cada 100 m y la misma presión de vapor. A menor altura se toman los
de la capital.

La altura de referencia de las capitales es la de la tabla D.1 del DB-HE 1 de
2006, salvo León: la tabla dice 346 m y la ciudad está a unos 838 m. Con la
altura publicada, la propia ciudad se calcularía cinco grados más fría.
"""
from __future__ import annotations

FUENTE = "DA DB-HE/2 (octubre de 2013), tabla C.1 y apartado 2.1"

#: provincia del Anejo B: (capital, altura m, temperatura °C, humedad relativa %)
ENERO = {
    "Albacete": ("Albacete", 677, 5.0, 78),
    "Alicante/Alacant": ("Alicante", 7, 11.6, 67),
    "Almería": ("Almería", 0, 12.4, 70),
    "Araba/Álava": ("Vitoria-Gasteiz", 512, 4.6, 83),
    "Asturias": ("Oviedo", 214, 7.5, 77),
    "Ávila": ("Ávila", 1054, 3.1, 75),
    "Badajoz": ("Badajoz", 168, 8.7, 80),
    "Balears, Illes": ("Palma", 1, 11.6, 71),
    "Barcelona": ("Barcelona", 1, 8.8, 73),
    "Bizkaia": ("Bilbao", 214, 8.9, 73),
    "Burgos": ("Burgos", 861, 2.6, 86),
    "Cáceres": ("Cáceres", 385, 7.8, 78),
    "Cádiz": ("Cádiz", 0, 12.8, 77),
    "Cantabria": ("Santander", 1, 9.7, 71),
    "Castellón/Castelló": ("Castellón", 18, 10.1, 68),
    "Ceuta": ("Ceuta", 0, 11.5, 87),
    "Ciudad Real": ("Ciudad Real", 630, 5.7, 80),
    "Córdoba": ("Córdoba", 113, 9.5, 80),
    "Coruña, A": ("A Coruña", 0, 10.2, 77),
    "Cuenca": ("Cuenca", 975, 4.2, 78),
    "Gipuzkoa": ("Donostia-San Sebastián", 5, 7.9, 76),
    "Girona": ("Girona", 143, 6.8, 77),
    "Granada": ("Granada", 754, 6.5, 76),
    "Guadalajara": ("Guadalajara", 708, 5.5, 80),
    "Huelva": ("Huelva", 50, 12.2, 76),
    "Huesca": ("Huesca", 432, 4.7, 80),
    "Jaén": ("Jaén", 436, 8.7, 77),
    "León": ("León", 838, 3.1, 81),
    "Lleida": ("Lleida", 131, 5.5, 81),
    "Lugo": ("Lugo", 412, 5.8, 85),
    "Madrid": ("Madrid", 589, 6.2, 71),
    "Málaga": ("Málaga", 0, 12.2, 71),
    "Melilla": ("Melilla", 130, 13.2, 72),
    "Murcia": ("Murcia", 25, 10.6, 72),
    "Navarra": ("Pamplona", 456, 4.5, 80),
    "Ourense": ("Ourense", 327, 7.4, 83),
    "Palencia": ("Palencia", 722, 4.1, 84),
    "Palmas, Las": ("Las Palmas de Gran Canaria", 114, 17.5, 68),
    "Pontevedra": ("Pontevedra", 77, 9.9, 74),
    "Rioja, La": ("Logroño", 379, 5.8, 75),
    "Salamanca": ("Salamanca", 770, 3.7, 85),
    "Santa Cruz de Tenerife": ("Santa Cruz de Tenerife", 0, 17.9, 66),
    "Segovia": ("Segovia", 1013, 4.1, 75),
    "Sevilla": ("Sevilla", 9, 10.7, 79),
    "Soria": ("Soria", 984, 2.9, 77),
    "Tarragona": ("Tarragona", 1, 10.0, 66),
    "Teruel": ("Teruel", 995, 3.8, 72),
    "Toledo": ("Toledo", 445, 6.1, 78),
    "Valencia/València": ("Valencia", 8, 10.4, 63),
    "Valladolid": ("Valladolid", 704, 4.1, 82),
    "Zamora": ("Zamora", 617, 4.3, 83),
    "Zaragoza": ("Zaragoza", 207, 6.2, 76),
}


def enero(provincia, altitud=None):
    """{'t', 'hr', 'texto'} del emplazamiento. Sin altitud, los de la capital."""
    from .higrotermia import p_sat
    from .zonas_climaticas import provincia as canonica

    capital, altura, t, hr = ENERO[canonica(provincia)]
    texto = f"enero en {capital}"
    if altitud is not None and float(altitud) > altura:
        desnivel = float(altitud) - altura
        presion = hr / 100.0 * p_sat(t)
        t -= desnivel / 100.0
        hr = min(100.0, 100.0 * presion / p_sat(t))
        texto += f", corregido por {desnivel:.0f} m de desnivel"
    return {"t": t, "hr": float(hr), "texto": f"{texto}: {t:.1f} °C y {hr:.0f} %".replace(".", ",")}


def del_proyecto(general):
    """El clima de enero según PROYECTOARQ, o None si no consta la provincia."""
    from .datos_partida import emplazamiento

    sitio = emplazamiento(general)
    return enero(sitio["provincia"], sitio["altitud"]) if sitio["provincia"] else None
