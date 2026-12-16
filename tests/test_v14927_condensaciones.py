# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: balance anual de condensaciones contrastado con un cálculo por pasos de tiempo distinto.
import pytest

from arquitectura_ingecad import biblioteca_termica as B
from arquitectura_ingecad import clima_mensual as C
from arquitectura_ingecad import higrotermia as H

MATERIALES = {"Ladrillo": (.6, 10), "Lana": (.035, 1), "Yeso": (.4, 6), "Hormigón": (2.3, 80),
              "EPS": (.037, 20), "Bloque": (.3, 10), "Gres": (1.3, 1000), "Pintura": (.2, 3000)}
BIB = {"materiales": {k: {"conductividad": a, "difusion_vapor": b} for k, (a, b) in MATERIALES.items()}}
CASOS = [
    ("Barcelona", [("Gres", .01), ("EPS", .06), ("Lana", .06), ("Ladrillo", .115)]),
    ("Girona", [("Bloque", .115), ("Lana", .06), ("Ladrillo", .115), ("Yeso", .015), ("Pintura", .001)]),
    ("Huelva", [("Pintura", .001), ("EPS", .06), ("Lana", .06), ("Bloque", .115), ("Ladrillo", .115)]),
    ("Burgos", [("Hormigón", .15), ("Lana", .06), ("Yeso", .015)]),
    ("Cáceres", [("Ladrillo", .115), ("Lana", .06), ("Ladrillo", .07), ("Yeso", .015)]),
]


def por_pasos(capas, clima, pasos=30):
    """Presión de vapor por relajación con la saturación como techo, y agua paso a paso."""
    dentro = capas[::-1]
    resistencia = [B.resistencia_capa(BIB, m, e) for m, e in dentro]
    total = .17 + sum(resistencia)
    sd, r = [0.0], [.13]
    for (m, e), x in zip(dentro, resistencia):
        sd.append(sd[-1] + MATERIALES[m][1] * e)
        r.append(r[-1] + x)
    agua, p_i, historia = [0.0] * len(sd), .55 * H.p_sat(20), []
    for mes in [(7 + i) % 12 for i in range(15)]:
        t_e, hr = clima[mes]
        techo = [H.p_sat(20 - x / total * (20 - t_e)) for x in r]
        p_e = hr / 100 * H.p_sat(t_e)
        dt = C.DIAS[mes] * 86400 / pasos
        for _ in range(pasos):
            p = [p_i, *techo[1:-1], p_e]
            for _vuelta in range(5000):
                cambio = 0.0
                for k in range(1, len(sd) - 1):
                    a, b = 1 / (sd[k] - sd[k - 1]), 1 / (sd[k + 1] - sd[k])
                    v = techo[k] if agua[k] > 1e-7 else min(techo[k], (a * p[k - 1] + b * p[k + 1]) / (a + b))
                    cambio, p[k] = max(cambio, abs(v - p[k])), v
                if cambio < 1e-8:
                    break
            for k in range(1, len(sd) - 1):
                g = 2e-10 * ((p[k - 1] - p[k]) / (sd[k] - sd[k - 1]) - (p[k] - p[k + 1]) / (sd[k + 1] - sd[k]))
                agua[k] = max(0.0, agua[k] + g * dt)
        historia.append(sum(agua))
    return historia


@pytest.mark.parametrize("provincia, capas", CASOS)
def test_coincide_con_un_calculo_independiente(provincia, capas):
    clima = C.meses(provincia)
    r = H.balance_anual(BIB, capas, "fachada", clima)
    historia = por_pasos(capas, clima)
    assert r["maximo"] == pytest.approx(max(historia), rel=1e-3, abs=1e-5)
    assert r["evapora"] == (min(historia[historia.index(max(historia)):]) < 1e-5 or not r["condensa"])


def test_los_tres_resultados_posibles():
    def estado(provincia, capas, zona, altitud=None):
        return H.estado_condensaciones(H.comprobar(BIB, capas, zona=zona, clima=C.anual(provincia, altitud)))
    assert estado("Cáceres", CASOS[4][1], "C") == ("CUMPLE", "")
    incumple, motivo = estado("Huelva", CASOS[2][1], "A", 1400)
    assert incumple == "INCUMPLE" and "no se evapora" in motivo
    # entre dos hojas sin aislante: condensa, pero se seca en el año
    r = H.comprobar(BIB, [("Gres", .01), ("Bloque", .24), ("Yeso", .015)], zona="C", clima=C.anual("Burgos"))
    assert r["balance"]["condensa"] and r["balance"]["evapora"] and not r["en_aislante"]
    assert "se evapora en el año" in H.estado_condensaciones(r)[1]


def test_clima_mensual_completo_y_corregido_por_altitud():
    for provincia, (_c, _a, t, hr) in C.MENSUAL.items():
        assert len(t) == len(hr) == 12 and max(t) in (t[6], t[7]) and min(t) in (t[0], t[11]), provincia
        assert all(35 <= h <= 90 for h in hr)
    assert C.MENSUAL["Cáceres"][3] == (78, 73, 63, 60, 55, 44, 37, 39, 49, 65, 76, 80)
    alto = C.meses("Cáceres", 885)
    assert [a[0] for a in alto] == pytest.approx([t - 5 for t in C.MENSUAL["Cáceres"][2]])
