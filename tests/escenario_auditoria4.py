# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: sesión mínima con el historial y los reactores reales, para las pruebas de la auditoría 4.
from types import SimpleNamespace

from core import commands
from core.commands import History
from core.document import Document
from ezdxf.math import Matrix44

import arquitectura_ingecad as arquitectura
from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import columns as CO
from arquitectura_ingecad import exchange as X
from arquitectura_ingecad import levels as L
from arquitectura_ingecad import transactions as T
from arquitectura_ingecad import wall_tools
from arquitectura_ingecad.geom import bands, spaces

UTM = (702345.12, 4301234.56)


def giro_utm(grados):
    import math
    return Matrix44.z_rotate(math.radians(grados)) @ Matrix44.translate(*UTM, 0)


class Sesion:
    """Un dibujo nuevo. Úsese con ``with`` para retirar los reactores al acabar."""

    def __init__(self):
        self.d = Document.new()
        self.h = History(self.d)
        self.avisos = []
        self.ctx = SimpleNamespace(document=self.d, execute=self.h.execute, echo=self.avisos.append)

    def __enter__(self):
        for reactor in arquitectura._spec_kwargs()["reactors"]:
            commands.register_reactor(reactor, "auditoria4")
        self.h.execute(L.StoreCatalog(L.load(self.d)))
        return self

    def __exit__(self, *_error):
        commands.unregister_reactors("auditoria4")

    def aplicar(self, orden, **opciones):
        T.apply_architectural_change(self.ctx, orden, **opciones)
        return getattr(orden, "entity", None)

    def muro(self, a, b, espesor=0.3, altura=2.7, **datos):
        return self.aplicar(A.create_wall(a, b, espesor, altura, **datos))

    def pilar(self, centro, **valores):
        valores = {"shape": "rect", "width": 0.3, "depth": 0.3, "height": 2.7, "base": 0.0,
                   "rotation": 0, **valores}
        return self.aplicar(CO.column_command(centro, valores), kind="column")

    def recinto(self, punto, nombre):
        muros, pilares, _huecos, _avisos = X.read_model(self.d.doc)
        sala, motivo = spaces.space_at(bands.solve_records(muros, pilares), punto)
        assert sala is not None, motivo
        orden, _ = wall_tools.create_space(punto, sala, name=nombre, number=1, height=2.5)
        return self.aplicar(orden, kind="space")

    def entidades(self):
        return list(self.d.doc.modelspace())

    def datos(self, clase):
        return [m for e in self.entidades() if (m := MD.metadata(e) or {}).get("kind") == clase]

    def de_clase(self, clase):
        return [e for e in self.entidades() if (MD.metadata(e) or {}).get("kind") == clase]

    def contrato(self):
        return X.build(self.d.doc, project="prueba")

    def foto(self):
        return sorted((e.dxf.handle, repr(MD.metadata(e))) for e in self.entidades())


def caja_con_tabique(sesion):
    for a, b in (((0, 0), (8, 0)), ((8, 0), (8, 5)), ((8, 5), (0, 5)), ((0, 5), (0, 0))):
        sesion.muro(a, b)
    sesion.muro((4, 0), (4, 5), 0.1, reference="izquierda")
