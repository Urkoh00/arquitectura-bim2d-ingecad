# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escribe el IFC4 directamente desde el contrato del modelo, sin IngeTrazo ni bibliotecas externas.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Contrato del modelo → IFC4 (ISO 10303-21).

El modelo sale de ``exchange.build``, el mismo que va en el ``.arqbim``: los
identificadores, las medidas y los sólidos son idénticos en los dos ficheros.
Aquí no se calcula geometría nueva. Un prisma se escribe como extrusión y lo
demás, como sólido de caras; el muro va entero y sus huecos se le restan.

Longitudes en metros. Cada elemento se coloca respecto a su planta, y la
parcela lleva el desplazamiento de las coordenadas lejanas: los números que
leen los programas son siempre pequeños, también en UTM.
"""
from __future__ import annotations

import datetime
import math
from collections import defaultdict

from .exchange import ifc_guid
from .geom import junctions as J
from .geom import polygon as P
from .ifc_esquema import CANTIDADES, CLASES, PROPIEDADES
from .incidencias_ejecucion import primero

ESTADOS = ("NEW", "EXISTING", "DEMOLISH", "TEMPORARY", "OTHER", "NOTKNOWN", "UNSET")
LEJOS = 1000.0                    # m: a partir de aquí la parcela lleva el desplazamiento
IGUAL = 1e-9                      # m: dos cotas o dos vértices son el mismo
#: color de cada pieza o clase: (rojo, verde, azul, transparencia)
COLORES = {"glass": (0.65, 0.82, 0.90, 0.60), "frame": (0.45, 0.33, 0.24, 0.0), "leaf": (0.62, 0.46, 0.32, 0.0),
           "handle": (0.55, 0.56, 0.58, 0.0), "IfcWall": (0.87, 0.83, 0.76, 0.0), "IfcSlab": (0.72, 0.72, 0.70, 0.0),
           "IfcColumn": (0.62, 0.62, 0.62, 0.0), "IfcRoof": (0.70, 0.36, 0.26, 0.0), "IfcSpace": (0.55, 0.75, 0.90, 0.75),
           "IfcCovering": (0.93, 0.93, 0.90, 0.0), "IfcStair": (0.76, 0.73, 0.68, 0.0), "IfcRamp": (0.74, 0.72, 0.68, 0.0), "IfcBeam": (0.60, 0.46, 0.30, 0.0),
           "IfcMember": (0.66, 0.51, 0.34, 0.0), "IfcRailing": (0.40, 0.42, 0.45, 0.0),
           "IfcSanitaryTerminal": (0.96, 0.96, 0.97, 0.0), "IfcShadingDevice": (0.55, 0.42, 0.28, 0.0)}
GRIS = (0.78, 0.78, 0.78, 0.0)
MEDIDA_CANTIDAD = {"Area": "IFCQUANTITYAREA", "Volume": "IFCQUANTITYVOLUME", "Weight": "IFCQUANTITYWEIGHT"}
USOS = {"TipoDeEdificio": "TipoDeEdificio", "UsoDBHE": "UsoDBHE", "UsoDBSI": "UsoDBSI",
        "CargaInternaDBHE": "CargaInternaDBHE", "HorarioDBHE": "HorarioDBHE"}


# --- Texto STEP ------------------------------------------------------------------

class Ref(int):
    """Número de una entidad ya escrita."""


class Enum(str):
    """Valor de un enumerado: ``.ASI.``"""


class Tipado(tuple):
    """``(tipo, valor)`` de un SELECT: ``IFCLABEL('x')``"""

    def __new__(cls, tipo, valor):
        return super().__new__(cls, (tipo, valor))


DERIVADO = object()


def cadena(texto):
    """Cadena de ISO 10303-21: solo ASCII; el resto, en bloques \\X2\\."""
    salida, especiales = [], []

    def vaciar():
        if especiales:
            salida.append("\\X2\\" + "".join(especiales) + "\\X0\\")
            especiales.clear()
    for letra in str(texto):
        codigo = ord(letra)
        if 32 <= codigo < 127:
            vaciar()
            salida.append({"'": "''", "\\": "\\\\"}.get(letra, letra))
        elif codigo > 0xFFFF:
            especiales.append(letra.encode("utf-16-be").hex().upper())
        else:
            especiales.append(f"{codigo:04X}")
    vaciar()
    return "'" + "".join(salida) + "'"


def real(valor):
    valor = float(valor)
    if not math.isfinite(valor):
        raise ValueError("El modelo contiene una medida no finita; ejecute ARQVALIDAR")
    # repr conserva el número binario al releerlo; limitar cifras altera el dato.
    texto = repr(valor).upper()
    if "E" in texto:
        mantisa, exponente = texto.split("E")
        return (mantisa if "." in mantisa else mantisa + ".") + "E" + exponente
    return texto if "." in texto else texto + "."


def valor_step(v):
    if v is None:
        return "$"
    if v is DERIVADO:
        return "*"
    if isinstance(v, Ref):
        return f"#{int(v)}"
    if isinstance(v, Enum):
        return f".{v}."
    if isinstance(v, Tipado):
        return f"{v[0].upper()}({valor_step(v[1])})"
    if isinstance(v, bool):
        return ".T." if v else ".F."
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return real(v)
    if isinstance(v, str):
        return cadena(v)
    if isinstance(v, (list, tuple)):
        return "(" + ",".join(map(valor_step, v)) + ")"
    raise TypeError(f"Valor no admitido en el IFC: {type(v).__name__}")


class Fichero:
    """Entidades numeradas por orden de escritura; las de ``unica`` se comparten."""

    def __init__(self):
        self.lineas = []
        self._unicas = {}

    def crear(self, entidad, *atributos):
        self.lineas.append(f"#{len(self.lineas) + 1}={entidad.upper()}({','.join(map(valor_step, atributos))});")
        return Ref(len(self.lineas))

    def unica(self, entidad, *atributos):
        clave = (entidad, valor_step(atributos))
        if clave not in self._unicas:
            self._unicas[clave] = self.crear(entidad, *atributos)
        return self._unicas[clave]


# --- Geometría -------------------------------------------------------------------

def prisma(caras):
    """(cota, altura, [(contorno, huecos)]) si las caras son un prisma vertical; None si no."""
    cotas = [p[2] for c in caras for p in c["outer"]]
    if not cotas:
        return None
    abajo, arriba = min(cotas), max(cotas)
    if arriba - abajo <= IGUAL:
        return None
    bases = []
    for cara in caras:
        lazos = [cara["outer"], *cara["holes"]]
        niveles = {0 if p[2] - abajo <= IGUAL else 1 if arriba - p[2] <= IGUAL else 2 for lazo in lazos for p in lazo}
        if 2 in niveles:
            return None
        if niveles == {0}:
            bases.append(([p[:2] for p in cara["outer"]], [[p[:2] for p in h] for h in cara["holes"]]))
        elif len(niveles) == 2:
            for lazo in lazos:                        # solo vale una pared vertical
                for p, q in zip(lazo, lazo[1:] + lazo[:1]):
                    if abs(p[2] - q[2]) > IGUAL and math.dist(p[:2], q[:2]) > IGUAL:
                        return None
    if not bases:
        return None
    if len(bases) > 1:
        if any(h for _c, h in bases):
            return None
        bases = P.merge([P.ccw([tuple(p) for p in c]) for c, _h in bases])
    return abajo, arriba - abajo, bases


def _franjas(cuerpo, origen):
    """Extrusiones de un muro entero, con las franjas iguales y seguidas en una sola."""
    unidas = []
    for lo, hi, piezas in cuerpo:
        if unidas and unidas[-1][2] == piezas and abs(unidas[-1][1] - lo) <= IGUAL:
            unidas[-1] = (unidas[-1][0], hi, piezas)
        else:
            unidas.append((lo, hi, piezas))
    return [(lo, hi - lo, P.merge([[(x - origen[0], y - origen[1]) for x, y in pieza] for pieza in piezas]))
            for lo, hi, piezas in unidas if hi - lo > IGUAL and piezas]


class Marco:
    """Sistema local en planta: origen, eje X y cota."""

    def __init__(self, origen, cota=0.0, eje=(1.0, 0.0)):
        self.o, self.z, self.u = (float(origen[0]), float(origen[1])), float(cota), eje

    def plano(self, p):
        x, y = p[0] - self.o[0], p[1] - self.o[1]
        return (x * self.u[0] + y * self.u[1], -x * self.u[1] + y * self.u[0])

    def punto(self, p):
        return (*self.plano(p), p[2] - self.z)

    def respecto(self, padre):
        """(origen, eje X) de este marco medidos en el de ``padre``."""
        u = padre.u
        return ((*padre.plano(self.o), self.z - padre.z),
                (self.u[0] * u[0] + self.u[1] * u[1], -self.u[0] * u[1] + self.u[1] * u[0]))


# --- Modelo ----------------------------------------------------------------------

def muro_de(elemento):
    """Muro geométrico de un elemento del contrato, o None."""
    p = elemento["params"]
    if "a" not in p or "b" not in p or "reference" not in p:
        return None
    return J.Wall(elemento["id"], p["a"], p["b"], float(p["thickness"]), p["reference"], bulge=p.get("bulge", 0))


def capas_de(elemento, muro):
    """(capas, sentido, desplazamiento) para IfcMaterialLayerSetUsage.

    Sin composición, el muro lleva una sola capa con su espesor. ``sentido`` es
    None si no se conoce la cara exterior: se escriben las capas sin situarlas."""
    p = elemento["params"]
    total = float(p["thickness"])
    capas = [(float(c["thickness"]), c["material"] or "Sin definir") for c in elemento.get("material_layers") or ()]
    if not capas or abs(math.fsum(t for t, _m in capas) - total) > 5e-4:
        return [(total, elemento.get("material") or "Sin definir")], "POSITIVE", muro.lo
    if p.get("orden_capas") == "exterior-interior":
        lado = p.get("cara_exterior_resuelta")
        if lado == "izquierda":
            return capas, "NEGATIVE", muro.hi
        if lado != "derecha":
            return capas, None, muro.lo
    return capas, "POSITIVE", muro.lo


def clase_y_enumerados(elemento):
    """Clase IFC, enumerados válidos y ObjectType. El mobiliario recupera la clase que declara."""
    clase = elemento["ifc_class"]
    enums = dict(elemento.get("enums") or {})
    atributos = elemento.get("attributes") or {}
    objeto = atributos.get("ObjectType")
    mueble = elemento["psets"].get("ARQ_Mobiliario") or {}
    if mueble.get("ClaseIFCDeclarada") in CLASES and CLASES[mueble["ClaseIFCDeclarada"]][2]:
        clase = mueble["ClaseIFCDeclarada"]
        if mueble.get("TipoIFCDeclarado"):
            enums = {"PredefinedType": mueble["TipoIFCDeclarado"]}
        objeto = objeto or mueble.get("TipoPersonalizado") or None
    if clase not in CLASES:
        clase, objeto, enums = "IfcBuildingElementProxy", objeto or clase, {}
    admitidos, validos = CLASES[clase][1], {}
    for nombre, valores in admitidos.items():
        valor = enums.get(nombre)
        if valor is not None and valor not in valores:
            valor, objeto = "USERDEFINED" if "USERDEFINED" in valores else "NOTDEFINED", objeto or str(enums[nombre])
        validos[nombre] = valor
    if validos.get("PredefinedType") == "USERDEFINED":
        objeto = objeto or elemento.get("type_name") or elemento["name"]
    return clase, validos, objeto, atributos


class Escritor:
    def __init__(self, contrato, cuerpos, version, fecha, huella_modelo=None):
        self.c, self.cuerpos, self.f = contrato, cuerpos or {}, Fichero()
        self.avisos, self.version, self.fecha = [], version, fecha
        self.huella_modelo = huella_modelo
        self.hechos = {}                                 # id del contrato -> (Ref, Marco, Ref del emplazamiento)
        self.huecos = {}                                 # guid del hueco -> (Ref, Marco, Ref del emplazamiento)

    # Entidades comunes
    def raiz(self, entidad, guid, *atributos):
        return self.f.crear(entidad, guid, self.propietario, *atributos)

    def relacion(self, entidad, clave, *atributos):
        return self.raiz(entidad, ifc_guid(f"{entidad}|{clave}"), None, None, *atributos)

    def punto(self, *p):
        return self.f.unica("IfcCartesianPoint", [float(v) for v in p])

    def direccion(self, *d):
        return self.f.unica("IfcDirection", [float(v) for v in d])

    def ejes(self, origen=(0.0, 0.0, 0.0), eje=(1.0, 0.0)):
        if math.dist(eje, (1.0, 0.0)) <= 1e-12:
            return self.f.unica("IfcAxis2Placement3D", self.punto(*origen), None, None)
        return self.f.unica("IfcAxis2Placement3D", self.punto(*origen), self.direccion(0, 0, 1), self.direccion(*eje, 0))

    def colocar(self, marco, padre, ref_padre):
        origen, eje = marco.respecto(padre)
        return self.f.crear("IfcLocalPlacement", ref_padre, self.ejes(origen, eje))

    def material(self, nombre):
        return self.f.unica("IfcMaterial", nombre or "Sin definir", None, None)

    def pintar(self, pieza, color):
        r, g, b, transparencia = color
        estilo = self.f.unica("IfcSurfaceStyle", None, Enum("BOTH"), [self.f.unica(
            "IfcSurfaceStyleRendering", self.f.unica("IfcColourRgb", None, float(r), float(g), float(b)),
            float(transparencia), None, None, None, None, None, None, Enum("NOTDEFINED"))])
        self.f.crear("IfcStyledItem", pieza, [estilo], None)

    # Sólidos
    def extrusion(self, cota, altura, contornos):
        def lazo(puntos):
            ps = [self.punto(*p) for p in puntos]
            return self.f.crear("IfcPolyline", [*ps, ps[0]])
        piezas = []
        for exterior, huecos in contornos:
            perfil = (self.f.crear("IfcArbitraryProfileDefWithVoids", Enum("AREA"), None, lazo(P.ccw(list(exterior))), list(map(lazo, huecos)))
                      if huecos else self.f.crear("IfcArbitraryClosedProfileDef", Enum("AREA"), None, lazo(P.ccw(list(exterior)))))
            piezas.append(self.f.crear("IfcExtrudedAreaSolid", perfil, self.ejes((0.0, 0.0, cota)), self.direccion(0, 0, 1), float(altura)))
        return piezas

    def facetado(self, caras):
        puntos = {}

        def vertice(p):
            if p not in puntos:
                puntos[p] = self.f.crear("IfcCartesianPoint", [float(v) for v in p])
            return puntos[p]
        salida = []
        for exterior, huecos in caras:
            limites = [self.f.crear("IfcFaceOuterBound", self.f.crear("IfcPolyLoop", [vertice(p) for p in exterior]), True)]
            limites += [self.f.crear("IfcFaceBound", self.f.crear("IfcPolyLoop", [vertice(p) for p in h]), True) for h in huecos]
            salida.append(self.f.crear("IfcFace", limites))
        return [self.f.crear("IfcFacetedBrep", self.f.crear("IfcClosedShell", salida))]

    def solido(self, caras, marco):
        """(piezas, tipo de representación) de unas caras del contrato."""
        recto = prisma(caras)
        if recto:
            cota, altura, contornos = recto
            return self.extrusion(cota - marco.z, altura, [([marco.plano(p) for p in c], [[marco.plano(p) for p in h] for h in hs])
                                                           for c, hs in contornos]), "SweptSolid"
        return self.facetado([([marco.punto(p) for p in c["outer"]], [[marco.punto(p) for p in h] for h in c["holes"]])
                              for c in caras]), "Brep"

    def representar(self, piezas, tipo, eje=None):
        formas = [] if eje is None else [self.f.crear("IfcShapeRepresentation", self.ctx_eje, "Axis", "Curve2D", [eje])]
        if len(piezas) > 1 and tipo == "mixto":
            tipo = "SolidModel"
        formas.append(self.f.crear("IfcShapeRepresentation", self.ctx_cuerpo, "Body", tipo, piezas))
        return self.f.crear("IfcProductDefinitionShape", None, None, formas)

    # Propiedades y cantidades
    def propiedad(self, conjunto, nombre, valor):
        medida = PROPIEDADES.get(conjunto, {}).get(nombre)
        if medida == "ENUM":
            lista = self.f.unica("IfcPropertyEnumeration", "PEnum_ElementStatus", [Tipado("IfcLabel", v) for v in ESTADOS], None)
            return self.f.crear("IfcPropertyEnumeratedValue", nombre, None, [Tipado("IfcLabel", str(valor))], lista)
        if medida is None:
            medida = ("IfcBoolean" if isinstance(valor, bool) else "IfcInteger" if isinstance(valor, int) else "IfcReal"
                      if isinstance(valor, float) else "IfcLabel" if len(str(valor)) <= 255 else "IfcText")
        if medida in ("IfcLabel", "IfcText", "IfcIdentifier"):
            valor = str(valor)[:255] if medida != "IfcText" else str(valor)
        elif medida == "IfcBoolean":
            valor = bool(valor)
        elif medida == "IfcInteger":
            valor = int(valor)
        else:
            valor = float(valor)
        return self.f.crear("IfcPropertySingleValue", nombre, None, Tipado(medida, valor), None)

    def conjuntos(self, ident, objeto, conjuntos):
        for nombre, datos in conjuntos.items():
            llanos = {}
            for clave, valor in datos.items():
                if isinstance(valor, (list, tuple)):
                    valor = "; ".join(map(str, valor))
                if valor is not None and valor != "" and not isinstance(valor, dict):
                    llanos[clave] = valor
            if llanos:
                grupo = self.raiz("IfcPropertySet", ifc_guid(f"{ident}|{nombre}"), nombre, None,
                                  [self.propiedad(nombre, k, v) for k, v in llanos.items()])
                self.relacion("IfcRelDefinesByProperties", f"{ident}|{nombre}", [objeto], grupo)

    def cantidades(self, ident, objeto, clase, datos):
        normal, admitidas = CANTIDADES.get(clase, (None, ()))
        grupos = defaultdict(list)
        for nombre, valor in datos.items():
            entidad = next((v for k, v in MEDIDA_CANTIDAD.items() if k in nombre), "IFCQUANTITYLENGTH")
            grupos[normal if nombre in admitidas else "ARQ_Cantidades"].append(
                self.f.crear(entidad, nombre, None, None, float(valor), None))
        for nombre, lista in grupos.items():
            grupo = self.raiz("IfcElementQuantity", ifc_guid(f"{ident}|{nombre}"), nombre, None, None, lista)
            self.relacion("IfcRelDefinesByProperties", f"{ident}|{nombre}", [objeto], grupo)

    # Estructura del proyecto
    def cabecera(self):
        f, c = self.f, self.c
        persona = f.crear("IfcPerson", "Proyectista", None, None, None, None, None, None, None)
        casa = f.crear("IfcOrganization", None, "ARQBIM-CTEX para IngeCAD", None, None, None)
        autor = f.crear("IfcPersonAndOrganization", persona, casa, None)
        programa = f.crear("IfcApplication", casa, self.version, "ARQBIM-CTEX para IngeCAD", "ARQBIM-CTEX")
        self.propietario = f.crear("IfcOwnerHistory", autor, programa, None, Enum("NOTDEFINED"), None, None, None,
                                   int(self.fecha.timestamp()))
        norte = math.radians(float(c["project"].get("north_deg") or 0.0))
        ctx = f.crear("IfcGeometricRepresentationContext", None, "Model", 3, 1e-5, self.ejes(),
                      self.direccion(math.sin(norte), math.cos(norte)))

        def vista(nombre, objetivo):
            return f.crear("IfcGeometricRepresentationSubContext", nombre, "Model", DERIVADO, DERIVADO, DERIVADO, DERIVADO,
                           ctx, None, Enum(objetivo), None)
        self.ctx_cuerpo, self.ctx_eje = vista("Body", "MODEL_VIEW"), vista("Axis", "GRAPH_VIEW")
        self.ctx_planta = vista("FootPrint", "PLAN_VIEW")
        unidades = [f.crear("IfcSIUnit", DERIVADO, Enum(t), Enum(p) if p else None, Enum(n)) for t, p, n in (
            ("LENGTHUNIT", None, "METRE"), ("AREAUNIT", None, "SQUARE_METRE"), ("VOLUMEUNIT", None, "CUBIC_METRE"),
            ("PLANEANGLEUNIT", None, "RADIAN"), ("MASSUNIT", "KILO", "GRAM"), ("TIMEUNIT", None, "SECOND"),
            ("THERMODYNAMICTEMPERATUREUNIT", None, "KELVIN"))]
        nombre = c["project"].get("name") or "Proyecto"
        proyecto = self.raiz("IfcProject", ifc_guid(f"proyecto|{nombre}"), nombre, None, None, None, None, [ctx],
                             f.crear("IfcUnitAssignment", unidades))
        self.proyecto = proyecto
        esquina = [min((p[i] for e in c["elements"] for cara in e["faces"][:1] for p in cara["outer"]), default=0.0) for i in (0, 1)]
        self.suelo = Marco([math.floor(v) for v in esquina] if max(map(abs, esquina)) > LEJOS else (0.0, 0.0))
        lugar = f.crear("IfcLocalPlacement", None, self.ejes((*self.suelo.o, 0.0)))
        parcela = self.raiz("IfcSite", ifc_guid(f"parcela|{nombre}"), "Parcela", None, None, lugar, None, None,
                            Enum("ELEMENT"), None, None, None, None, None)
        # Lo que está en la parcela y no es del edificio: los obstáculos remotos.
        self.parcela = {"ref": parcela, "lugar": lugar, "marco": Marco(self.suelo.o, 0.0), "recintos": [], "contiene": [],
                        "nombre": "Parcela"}
        lugar = f.crear("IfcLocalPlacement", lugar, self.ejes())
        edificio = self.raiz("IfcBuilding", ifc_guid(f"edificio|{nombre}"), nombre, None, None, lugar, None, None,
                             Enum("ELEMENT"), None, None, None)
        self.conjuntos("edificio", edificio, {"ARQ_Usos": {k: c["project"].get(k) for k in USOS}})
        self.plantas, refs = {}, []
        for nivel in c["levels"]:
            cota = float(nivel["elevation"])
            guid = nivel.get("guid") or ifc_guid(f"planta|{nivel['name']}")
            sitio = f.crear("IfcLocalPlacement", lugar, self.ejes((0.0, 0.0, cota)))
            planta = self.raiz("IfcBuildingStorey", guid, nivel["name"], None, None, sitio, None, None, Enum("ELEMENT"), cota)
            refs.append(planta)
            datos = {"ref": planta, "lugar": sitio, "marco": Marco(self.suelo.o, cota), "recintos": [], "contiene": [], "nombre": nivel["name"]}
            for clave in (nivel.get("id"), nivel["name"]):
                if clave:
                    self.plantas.setdefault(clave, datos)
        self.relacion("IfcRelAggregates", "proyecto", proyecto, [parcela])
        self.relacion("IfcRelAggregates", "parcela", parcela, [edificio])
        if refs:
            self.relacion("IfcRelAggregates", "edificio", edificio, refs)

    def planta_de(self, elemento):
        if (elemento.get("params") or {}).get("shading_kind") == "obstaculo":
            return self.parcela                      # un edificio vecino no está en ninguna planta del nuestro
        return self.plantas.get(elemento.get("level_id")) or self.plantas.get(elemento.get("level")) or primero((iter(self.plantas.values())), "el nivel no figura en el catálogo de niveles")

    # Elementos
    def producto(self, clase, elemento, enums, objeto, atributos, sitio, forma):
        ident, p, q = elemento["id"], elemento["params"], elemento.get("quantities") or {}
        nombre = elemento["name"]
        cabeza = [nombre, None, objeto, sitio, forma]
        propios = {k: Enum(v) if v else None for k, v in enums.items()}
        if clase in ("IfcDoor", "IfcWindow"):
            propios.update(OverallHeight=float(q["Height"]), OverallWidth=float(q["Width"]))
            for campo in ("UserDefinedOperationType", "UserDefinedPartitioningType"):
                propios[campo] = atributos.get(campo)
        if clase == "IfcSpace":
            numero = (elemento["psets"].get("Pset_SpaceCommon") or {}).get("Reference")
            # Muchos visores solo enseñan Name: lleva el número y el nombre; LongName, el nombre.
            cabeza[0] = f"{numero} · {nombre}" if numero and str(numero) != nombre else str(numero or nombre)
            propios.update(LongName=nombre, CompositionType=Enum("ELEMENT"), ElevationWithFlooring=float(p.get("base") or 0.0))
        else:
            cabeza.append(ident)
        return self.raiz(clase, elemento["guid"], *cabeza, *(propios.get(a) for a in CLASES[clase][0]))

    def cuerpo(self, elemento, clase, marco, muro):
        """(forma, huecos que se restan)."""
        huecos, eje = elemento.get("openings") or [], None
        if muro is not None and clase == "IfcWall":
            puntos = [marco.plano(muro.point(s, 0.0)) for s in ((0.0, muro.length) if not muro.curved else (0.0, muro.length / 2, muro.length))]
            if muro.curved:
                lista = self.f.crear("IfcCartesianPointList2D", [[float(v) for v in p] for p in puntos])
                eje = self.f.crear("IfcIndexedPolyCurve", lista, [Tipado("IfcArcIndex", (1, 2, 3))], False)
            else:
                eje = self.f.crear("IfcPolyline", [self.punto(*p) for p in puntos])
        entero = self.cuerpos.get(elemento["id"]) if clase in ("IfcWall", "IfcRoof") else None
        if isinstance(entero, dict):
            piezas, tipo = self.solido([{"outer": o, "holes": h} for o, h in entero["faces"]], marco)
        elif entero:
            piezas, giro = [], Marco((0.0, 0.0), 0.0, marco.u)
            for cota, altura, contornos in _franjas(entero, marco.o):
                piezas += self.extrusion(cota - marco.z, altura, [([giro.plano(p) for p in c], [[giro.plano(p) for p in h] for h in hs])
                                                                  for c, hs in contornos])
            tipo = "SweptSolid"
        elif clase == "IfcSlab" and huecos and elemento.get("footprint"):
            p = elemento["params"]
            piezas = self.extrusion(p["base"] - marco.z, p["height"], [([marco.plano(v) for v in c], []) for c, _h in elemento["footprint"]])
            tipo = "SweptSolid"
        elif elemento.get("parts") and all("part" in c for c in elemento["faces"]):
            return self.por_piezas(elemento, marco), huecos
        else:
            piezas, tipo = self.solido(elemento["faces"], marco)
            huecos = [] if clase != "IfcSlab" else huecos
        for pieza in piezas:
            self.pintar(pieza, COLORES.get(clase, GRIS))
        return self.representar(piezas, tipo, eje), huecos

    def por_piezas(self, elemento, marco):
        """Puertas, ventanas y muebles: un sólido por pieza, cada uno con su color."""
        por = defaultdict(list)
        for cara in elemento["faces"]:
            por[cara["part"]].append(cara)
        piezas = []
        for numero, caras in sorted(por.items()):
            parte = elemento["parts"][numero]
            hechas = self.facetado([([marco.punto(p) for p in c["outer"]], [[marco.punto(p) for p in h] for h in c["holes"]]) for c in caras])
            for pieza in hechas:
                self.pintar(pieza, COLORES.get(parte.get("role")) or COLORES.get(elemento["ifc_class"], GRIS))
            piezas += hechas
        return self.representar(piezas, "Brep")

    def marco_de(self, elemento, muro, hueco):
        p = elemento["params"]
        if muro is not None:
            return Marco(muro.a, p["base"], muro.u)
        if hueco is not None:
            # La puerta abre hacia +Y de su sistema y su origen es la jamba de ese lado.
            _ref, marco, _sitio, ancho = hueco
            if p.get("side") is not None and p["side"] < 0:
                giro = Marco(marco.o, marco.z, marco.u)
                giro.o = (marco.o[0] + marco.u[0] * ancho, marco.o[1] + marco.u[1] * ancho)
                giro.u = (-marco.u[0], -marco.u[1])
                return giro
            return marco
        puntos = [v for c in elemento["faces"] for v in c["outer"]]
        return Marco((min(v[0] for v in puntos), min(v[1] for v in puntos)), min(v[2] for v in puntos))

    def escribir_elemento(self, elemento):
        clase, enums, objeto, atributos = clase_y_enumerados(elemento)
        planta = self.planta_de(elemento)
        muro = muro_de(elemento) if clase == "IfcWall" else None
        hueco = self.huecos.get(elemento.get("fills"))
        marco = self.marco_de(elemento, muro, hueco)
        padre, ref_padre = (hueco[1], hueco[2]) if hueco else (planta["marco"], planta["lugar"])
        sitio = self.colocar(marco, padre, ref_padre)
        forma, huecos = self.cuerpo(elemento, clase, marco, muro)
        ref = self.producto(clase, elemento, enums, objeto, atributos, sitio, forma)
        self.hechos[elemento["id"]] = (ref, marco, sitio, clase)
        planta["recintos" if clase == "IfcSpace" else "contiene"].append(ref)
        for h in huecos:
            self.escribir_hueco(h, elemento, muro, ref, marco, sitio)
        if hueco:
            self.relacion("IfcRelFillsElement", elemento["id"], hueco[0], ref)
        comun = f"Pset_{clase[3:]}Common"
        conjuntos = {}
        for nombre, datos in elemento["psets"].items():
            # Un mueble que recupera su clase no conserva el conjunto de la genérica.
            if nombre.startswith("Pset_") and nombre.endswith("Common") and nombre != comun:
                continue
            conjuntos[nombre] = dict(datos)
        if elemento.get("status") in ESTADOS and PROPIEDADES.get(comun, {}).get("Status"):
            conjuntos.setdefault(comun, {})["Status"] = elemento["status"]
        self.conjuntos(elemento["id"], ref, conjuntos)
        self.cantidades(elemento["id"], ref, clase, elemento.get("quantities") or {})
        self.clasificar(elemento, clase, enums, objeto, atributos, ref, muro)

    def escribir_hueco(self, h, anfitrion, muro, ref, marco, sitio):
        datos = h["params"]
        ancho = float(datos.get("width") or 0.0)
        if muro is not None:
            base = anfitrion["params"]["base"] + float(datos["sill"])
            s = float(datos["offset"])
            p, q = muro.point(s, 0.0), muro.point(min(s + ancho, muro.length), 0.0)
            largo = math.dist(p, q) or 1.0
            propio = Marco(p, base, ((q[0] - p[0]) / largo, (q[1] - p[1]) / largo))
            ancho = largo
        else:
            propio = self.marco_de({"faces": h["faces"], "params": {}}, None, None)
        lugar = self.colocar(propio, marco, sitio)
        pasado = self.cuerpos.get(h["id"])
        caras = [{"outer": o, "holes": hs} for o, hs in pasado] if pasado else h["faces"]
        piezas, tipo = self.solido(caras, propio)
        nicho = h["kind"] != "void" and "niche_depth" in datos and h["guid"] in self.nichos
        void = self.raiz("IfcOpeningElement", h["guid"], h["name"], None, None, lugar, self.representar(piezas, tipo), h["id"],
                         Enum("RECESS" if nicho else "OPENING"))
        self.relacion("IfcRelVoidsElement", h["id"], ref, void)
        self.huecos[h["guid"]] = (void, propio, lugar, ancho)
        # Medidas declaradas del hueco, sin redondeo: ancho sobre el eje, alto y profundidad del anfitrión
        # (o del nicho). El volumen no se declara y se omite (regla 5).
        medidas = {}
        if datos.get("width") is not None and datos.get("height") is not None:
            medidas["Width"], medidas["Height"] = float(datos["width"]), float(datos["height"])
            medidas["Area"] = medidas["Width"] * medidas["Height"]
        fondo = datos.get("niche_depth") if nicho else anfitrion.get("params", {}).get("thickness")
        if fondo is not None:
            medidas["Depth"] = float(fondo)
        self.cantidades(f"{h['id']}|hueco", void, "IfcOpeningElement", medidas)

    # Tipos y materiales
    def clasificar(self, elemento, clase, enums, objeto, atributos, ref, muro):
        from .mediciones import medir_elemento as _elemento

        clave, _capitulo, resumen = _elemento(elemento)[:3] if clase != "IfcSpace" else (f"recinto|{elemento['name']}", "", elemento["name"])
        nombre = elemento.get("type_name") or resumen
        capas = None
        if muro is not None:
            capas, sentido, desplazamiento = capas_de(elemento, muro)
            if sentido is None:
                self.sin_situar += 1
            uso = ("AXIS2", sentido or "POSITIVE", desplazamiento)
        elif clase == "IfcSlab":
            capas, uso = [(float(elemento["params"]["height"]), elemento.get("material") or "Sin definir")], ("AXIS3", "POSITIVE", 0.0)
        firma = (clase, clave, nombre, tuple(sorted((k, v or "") for k, v in enums.items())), objeto or "", tuple(capas or ()))
        tipo = self.tipos.setdefault(firma, {"refs": [], "atributos": atributos, "enums": enums, "objeto": objeto, "nombre": nombre, "clase": clase})
        tipo["refs"].append(ref)
        if capas:
            clave_conjunto = (nombre, *capas)         # tupla explícita: válida también antes de Python 3.11
            conjunto = self.compuestos.get(clave_conjunto)
            if conjunto is None:                      # cada capa pertenece a un solo conjunto
                conjunto = self.compuestos[clave_conjunto] = self.f.crear("IfcMaterialLayerSet", [
                    self.f.crear("IfcMaterialLayer", self.material(m), float(t), None, m, None, None, None) for t, m in capas], nombre, None)
            tipo["material"] = conjunto
            eje, direccion, distancia = uso
            self.materiales[self.f.unica("IfcMaterialLayerSetUsage", conjunto, Enum(eje), Enum(direccion), float(distancia), None)].append(ref)
            return
        if elemento.get("parts"):
            distintos = list(dict.fromkeys((p["name"], p.get("material") or "Sin definir") for p in elemento["parts"]))
            nombres = [n for n, _m in distintos]
            if len(distintos) > 1 and len(set(nombres)) == len(nombres):
                clave = (nombre, *distintos)
                if clave not in self.compuestos:
                    self.compuestos[clave] = self.f.crear("IfcMaterialConstituentSet", nombre, None, [
                        self.f.crear("IfcMaterialConstituent", n, None, self.material(m), None, None) for n, m in distintos])
                self.materiales[self.compuestos[clave]].append(ref)
                return
            self.materiales[self.material(distintos[0][1])].append(ref)
        elif elemento.get("material"):
            self.materiales[self.material(elemento["material"])].append(ref)

    def escribir_tipos(self):
        for firma, t in self.tipos.items():
            _a, _b, clase_tipo, propios = CLASES[t["clase"]]
            guid = ifc_guid("tipo|" + repr(firma))
            valores = {k: Enum(v) if v else None for k, v in t["enums"].items()}
            for obligatorio in ("PredefinedType", "OperationType", "PartitioningType", "AssemblyPlace"):
                if obligatorio in propios and not valores.get(obligatorio):
                    valores[obligatorio] = Enum("NOTDEFINED")
            for campo in ("UserDefinedOperationType", "UserDefinedPartitioningType"):
                valores[campo] = t["atributos"].get(campo)
            tipo = self.raiz(clase_tipo, guid, t["nombre"], None, None, None, None, None, t["objeto"],
                             *(valores.get(a) for a in propios))
            self.relacion("IfcRelDefinesByType", guid, t["refs"], tipo)
            if t.get("material"):
                self.relacion("IfcRelAssociatesMaterial", "tipo|" + guid, [tipo], t["material"])
        for numero, (material, refs) in enumerate(self.materiales.items()):
            self.relacion("IfcRelAssociatesMaterial", f"{numero}", refs, material)

    # Relaciones entre elementos
    def relacionar(self):
        por_id = {e["id"]: e for e in self.c["elements"]}
        cubiertos = defaultdict(list)
        for e in self.c["elements"]:
            anfitrion = self.hechos.get(e.get("host"))
            if e["ifc_class"] == "IfcCovering" and anfitrion and e["id"] in self.hechos:
                cubiertos[e["host"]].append(self.hechos[e["id"]][0])
        for ident, refs in cubiertos.items():
            self.relacion("IfcRelCoversBldgElements", ident, self.hechos[ident][0], refs)
        hechas = set()

        def extremo(ident, punto):
            p = por_id[ident]["params"]
            lejos = [math.dist(p[k], punto) for k in ("a", "b")]
            cerca = float(p["thickness"])
            return "ATSTART" if lejos[0] <= min(cerca, lejos[1]) else "ATEND" if lejos[1] <= cerca else "ATPATH"
        def unir(uno, unos, otro, otros):
            clave = tuple(sorted(((uno, unos), (otro, otros))))
            if uno == otro or clave in hechas or any(w not in self.hechos or self.hechos[w][3] != "IfcWall" for w in (uno, otro)):
                return
            hechas.add(clave)
            self.relacion("IfcRelConnectsPathElements", "|".join(map("-".join, clave)), None, self.hechos[uno][0], self.hechos[otro][0],
                          [], [], Enum(otros), Enum(unos))
        for nudo in self.c["joins"]["nodes"]:
            for i, uno in enumerate(nudo["walls"]):
                for otro in nudo["walls"][i + 1:]:
                    unir(uno, extremo(uno, nudo["point"]), otro, extremo(otro, nudo["point"]))
        for te in self.c["joins"]["tees"]:                # un muro que muere en el costado de otro
            unir(te["host"], "ATPATH", te["wall"], "ATEND" if te["end"] else "ATSTART")
        for planta in [*{id(v): v for v in self.plantas.values()}.values(), self.parcela]:
            if planta["recintos"]:
                self.relacion("IfcRelAggregates", "recintos|" + planta["nombre"], planta["ref"], planta["recintos"])
            if planta["contiene"]:
                self.relacion("IfcRelContainedInSpatialStructure", planta["nombre"], planta["contiene"], planta["ref"])

    def rejillas(self):
        for rejilla in (self.c.get("reference_grids") or {}).get("grids", ()):
            familias = {"U": [], "V": []}
            for eje in rejilla["axes"]:
                curva = self.f.crear("IfcPolyline", [self.punto(*self.suelo.plano(p)) for p in eje["points"]])
                familias[eje["family"]].append((curva, self.f.crear("IfcGridAxis", str(eje["label"]), curva, True)))
            if not (familias["U"] and familias["V"]):
                continue
            planta = primero((iter(self.plantas.values())), "el nivel no figura en el catálogo de niveles")
            lineas = self.f.crear("IfcGeometricCurveSet", [c for f in familias.values() for c, _e in f])
            forma = self.f.crear("IfcProductDefinitionShape", None, None, [
                self.f.crear("IfcShapeRepresentation", self.ctx_planta, "FootPrint", "GeometricCurveSet", [lineas])])
            sitio = self.f.crear("IfcLocalPlacement", planta["lugar"], self.ejes())
            planta["contiene"].append(self.raiz("IfcGrid", ifc_guid(rejilla["id"]), "Rejilla de ejes", None, None, sitio, forma,
                                                [e for _c, e in familias["U"]], [e for _c, e in familias["V"]], None, Enum("IRREGULAR")))

    def virtuales(self):
        for v in self.c.get("virtual_partitions") or ():
            planta = self.planta_de(v)
            base, alto = float(v["base"]), float(v["height"])
            marco = Marco(v["points"][0], base)
            caras = []
            for a, b in zip(v["points"], v["points"][1:]):
                lazo = [marco.punto((*a[:2], base)), marco.punto((*b[:2], base)), marco.punto((*b[:2], base + alto)), marco.punto((*a[:2], base + alto))]
                caras.append(self.f.crear("IfcFace", [self.f.crear("IfcFaceOuterBound", self.f.crear(
                    "IfcPolyLoop", [self.f.crear("IfcCartesianPoint", [float(x) for x in p]) for p in lazo]), True)]))
            modelo = self.f.crear("IfcShellBasedSurfaceModel", [self.f.crear("IfcOpenShell", caras)])
            forma = self.f.crear("IfcProductDefinitionShape", None, None, [
                self.f.crear("IfcShapeRepresentation", self.ctx_cuerpo, "Body", "SurfaceModel", [modelo])])
            sitio = self.colocar(marco, planta["marco"], planta["lugar"])
            planta["contiene"].append(self.raiz("IfcVirtualElement", v["guid"], "Partición virtual", None, None, sitio, forma, v["id"]))

    def todo(self):
        self.tipos, self.compuestos, self.materiales, self.sin_situar = {}, {}, defaultdict(list), 0
        self.nichos = {e.get("fills") for e in self.c["elements"] if e["params"].get("cabinet_mode") == "nicho"}
        self.cabecera()
        # Primero lo que tiene huecos: una puerta se coloca respecto al suyo.
        for elemento in sorted(self.c["elements"], key=lambda e: bool(e.get("fills"))):
            self.escribir_elemento(elemento)
        self.rejillas()
        self.virtuales()
        if self.c.get("ifc_energia"):
            from .ifc_limites_espacio import escribir

            escribir(self)
        self.relacionar()
        self.escribir_tipos()
        if self.huella_modelo is not None:
            from . import version_actual
            from .expediente import ESQUEMA

            # Se añade al final para conservar también las referencias STEP
            # anteriores. La identidad procede del dibujo, no del contrato derivado.
            self.conjuntos("proyecto", self.proyecto, {"ARQ_Origen": {
                "HuellaModelo": self.huella_modelo,
                "Generador": "ARQBIM-CTEX " + (self.version or version_actual()),
                "EsquemaExpediente": ESQUEMA,
            }})
        if self.sin_situar:
            self.avisos.append(f"{self.sin_situar} muros con capas sin cara exterior conocida: llevan sus capas, pero su orden puede ser "
                               "el contrario. Use CARAEXTERIOR.")
        return self.f.lineas


def texto(contrato, cuerpos=None, *, version="", fecha=None, nombre="modelo.ifc", huella_modelo=None):
    """(contenido del fichero IFC, avisos)."""
    fecha = fecha or datetime.datetime.now(datetime.timezone.utc)
    escritor = Escritor(contrato, cuerpos, version, fecha, huella_modelo)
    lineas = escritor.todo()
    cabecera = ["ISO-10303-21;", "HEADER;", "FILE_DESCRIPTION(('ViewDefinition [DesignTransferView_V1.0]'),'2;1');",
                f"FILE_NAME({cadena(nombre)},{cadena(fecha.strftime('%Y-%m-%dT%H:%M:%S'))},(''),(''),"
                f"{cadena('ARQBIM-CTEX para IngeCAD ' + version)},{cadena('ARQBIM-CTEX para IngeCAD ' + version)},'');",
                "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
    return "\n".join([*cabecera, *lineas, "ENDSEC;", "END-ISO-10303-21;", ""]), escritor.avisos


def escribir(contrato, cuerpos, ruta, *, version="", fecha=None, huella_modelo=None):
    """Escribe el IFC de una vez, sin dejar ficheros a medias. Devuelve los avisos."""
    from pathlib import Path

    from .escritura import abrir_atomico

    contenido, avisos = texto(contrato, cuerpos, version=version, fecha=fecha,
                             nombre=Path(ruta).name, huella_modelo=huella_modelo)
    with abrir_atomico(ruta, modo_json=True) as fichero:
        fichero.write(contenido)
    return avisos
