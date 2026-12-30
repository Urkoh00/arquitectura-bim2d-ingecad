# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escribe límites IFC4 de segundo nivel en el sistema local de cada recinto.
import math

from .exchange import ifc_guid
from .geom.solids import normal_newell
from .he_limites_espacio import producto


def _superficie(escritor, cara, marco):
    puntos = [marco.punto(p) for p in cara['outer']]
    origen = puntos[0]
    normal, _area = normal_newell(puntos)
    segundo = next((p for p in puntos[1:] if math.dist(p, origen) > 1e-9), None)
    if segundo is None:
        raise ValueError('IFC energético: cara sin una arista válida para definir su plano')
    u = tuple((segundo[i] - origen[i]) / math.dist(segundo, origen) for i in range(3))
    v = (normal[1] * u[2] - normal[2] * u[1], normal[2] * u[0] - normal[0] * u[2],
         normal[0] * u[1] - normal[1] * u[0])
    f = escritor.f
    ejes = f.crear('IfcAxis2Placement3D', escritor.punto(*origen),
                   escritor.direccion(*normal), escritor.direccion(*u))
    plano = f.crear('IfcPlane', ejes)

    def lazo(vertices):
        relativos = [tuple(p[i] - origen[i] for i in range(3)) for p in vertices]
        coordenadas = [escritor.punto(producto(p, u), producto(p, v)) for p in relativos]
        return f.crear('IfcPolyline', [*coordenadas, coordenadas[0]])

    superficie = f.crear('IfcCurveBoundedPlane', plano, lazo(puntos),
                         [lazo([marco.punto(p) for p in hueco]) for hueco in cara['holes']])
    return f.crear('IfcConnectionSurfaceGeometry', superficie, None)


def escribir(escritor):
    from .ifc_directo import Enum, Ref

    limites = (escritor.c.get('ifc_energia') or {}).get('limites', [])
    superficies = []
    elementos_virtuales = {}
    for limite in limites:
        recinto = escritor.hechos[limite['recinto']]
        superficies.append(_superficie(escritor, limite['cara'], recinto[1]))
        if limite['elemento'] is None:
            # IFC4 exige RelatedBuildingElement incluso en una frontera virtual.
            # Se representa la frontera lógica, sin inventar una losa, material ni espesor.
            clave = min(limite['id'], limite['correspondiente'] or limite['id'])
            if clave not in elementos_virtuales:
                referencia = escritor.raiz(
                    'IfcVirtualElement', ifc_guid('limite_virtual|' + clave),
                    'Frontera virtual del modelo HE', limite['motivo'],
                    'Frontera sin elemento constructivo resuelto', None, None, None,
                )
                elementos_virtuales[clave] = referencia
            limite_virtual = elementos_virtuales[clave]
            elementos_virtuales[limite['id']] = limite_virtual
    inicio = len(escritor.f.lineas) + 1
    referencias = {limite['id']: Ref(inicio + indice) for indice, limite in enumerate(limites)}
    for limite, superficie in zip(limites, superficies, strict=True):
        recinto = escritor.hechos[limite['recinto']][0]
        elemento = escritor.hechos.get(limite['elemento'])
        referencia_elemento = elemento[0] if elemento else elementos_virtuales[limite['id']]
        pareja = referencias.get(limite['correspondiente'])
        descripcion = limite['tipo'] + ('; ' + limite['motivo'] if limite['motivo'] else '')
        if limite['U'] is None:
            descripcion += '; U sin dato: ' + limite['motivo_U']
        creada = escritor.raiz(
            'IfcRelSpaceBoundary2ndLevel', ifc_guid(limite['id']), '2a' if pareja else '2b',
            descripcion, recinto, referencia_elemento, superficie,
            Enum('PHYSICAL' if elemento else 'VIRTUAL'), Enum(limite['contacto']), None, pareja,
        )
        if creada != referencias[limite['id']]:
            # Las parejas se citan antes de escribirse: cada límite debe ocupar la línea prevista.
            raise RuntimeError('Las referencias de los límites de espacio no coinciden con lo escrito')
