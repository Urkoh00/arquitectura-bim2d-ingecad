# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: fichero .MET sintético para las pruebas: el sol calculado para una latitud y un cielo despejado sencillo.
"""Solo para pruebas: no sustituye a los climas de referencia del CTE."""
import math

DIAS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def sintetico(latitud=40.0, nombre="C3_peninsula"):
    lineas = [nombre, f"{latitud} -3.7 650.0 15.0"]
    n = 0
    fi = math.radians(latitud)
    for mes, dias in enumerate(DIAS, 1):
        for dia in range(1, dias + 1):
            n += 1
            dec = math.radians(23.45 * math.sin(math.radians(360 * (284 + n) / 365)))
            for hora in range(1, 25):
                w = math.radians(15 * (hora - 12.5))
                cz = math.sin(fi) * math.sin(dec) + math.cos(fi) * math.cos(dec) * math.cos(w)
                cenit = math.degrees(math.acos(max(-1.0, min(1.0, cz))))
                azimut = math.degrees(math.atan2(math.sin(w), math.cos(w) * math.sin(fi) - math.tan(dec) * math.cos(fi)))
                if cenit >= 90:
                    directa = difusa = 0.0
                    cenit, azimut = 90.0, 0.0
                else:
                    directa, difusa = 900 * cz * 0.75 ** (1 / max(cz, 0.05)), 90 * cz
                lineas.append(f"{mes} {dia} {hora} 25 10 {directa:.1f} {difusa:.1f} 0.01 50 1 0 {azimut:.2f} {cenit:.2f}")
    return "\n".join(lineas)


def carpeta(tmp_path, monkeypatch, nombre="C3_peninsula", fichero="zonaC3.met"):
    """Carpeta de climas con el sintético ya elegida."""
    from arquitectura_ingecad import clima_referencia as CR

    destino = tmp_path / "climas"
    destino.mkdir(exist_ok=True)
    (destino / fichero).write_text(sintetico(40.0, nombre), encoding="latin-1")
    monkeypatch.setenv("ARQ_CONFIG_CLIMAS", str(tmp_path / "climas.json"))
    CR.elegir(destino)
    return destino
