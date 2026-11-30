# R48B — Capas IFC con marco material por eje

Propuesta para revisión de Claude, 29-11-2026. Base: ZIP v1.48.47-dev,
SHA-256 `662f55be7128263ea1e084ccff302225f3c159789ed5caf4950654daa8d84f95`.
La instantánea Git local no acredita un commit del repositorio privado.

## Qué se propone

El parche `propuestas_upstream/ingetrazo/0005-ifc-layered-wall-material-frames.patch`
se aplica con `git am` sobre IngeTrazo 0.6.4.1, etiqueta oficial, commit
`1d9ddb6e8f7318617967135ad0ed3a93cd6ac029`. No se ha enviado a sus autores
ni aplicado al anfitrión instalado. Sigue el inglés exigido por su
CONTRIBUTING.md. El plugin y esta documentación siguen en español.

Admite capas opcionales en IfcWall, IfcSlab e IfcRoof, conserva las reglas
anteriores de IfcCovering y rechaza capas en clases sin ese significado,
incluyendo IfcSpace. En muros exige un eje dirigido recto, finito y no nulo.
No deduce el eje de una caja envolvente.

El marco material toma el origen y X del eje; Y es su normal izquierda y Z
completa el sistema. El BRep pasa a coordenadas locales y la colocación IFC
repone su posición mundial. Se componen las transformaciones de grupos
anidados. Un espejo invierte el sentido de apilado; la escala transversal
ajusta espesores y desfase. Si las capas no coinciden con la geometría,
se rechaza antes de escribir. No se usa round() para identificar vértices.

## Extensión y contrato

Se mantiene la detección fina mediante object_issues, sin anticipar un número
de versión futuro. Se añade la condición de eje recto válido; un muro curvo
no recibe un marco plano incorrecto. Los datos se conservan en IGZ y se
explica el motivo cuando no pueden salir como capas. No cambia .arqbim.

Con el anfitrión 0.6.4.1 sin parche, object_issues todavía rechaza las capas
de IfcWall, aunque layer_issues acepte su estructura. Los Psets siguen
filtrados por clase y campo mediante property_values. IfcPipeSegment y
IfcPipeFitting no figuran en IFC_CLASSES: los pluviales salen como proxy.
Esta propuesta no resuelve esas limitaciones ni introduce nuevas funciones
para Planos 2D. El perfil nunca modifica el modelo.

## Reproducción

En una copia aislada de IngeTrazo, aplicar el parche y ejecutar
`python -m pytest -q tests/test_ifc_wall_material_frames.py`.
Las 52 pruebas incluyen IFC4/IFC4X3, tres referencias, ambos sentidos,
giro, traslación, grupos anidados, espejos, escala, perfil de entrega y
rechazos. Consultar los resultados exactos en el informe de entrega.

La prueba del plugin test_r48b_cadena_con_propuesta.py se activa con
ARQ_R48B_INGETRAZO_PROPUESTA apuntando a esa copia. El resto de la batería
usa el anfitrión publicado. Un proceso separado recorre nueve muros por
.arqbim → IGZ → IFC4/IFC4X3 y verifica reglas EXPRESS, marco local, capas,
desfases, geometría mundial, identidades y cantidades.

El primer ensayo de regresiones encontró restricciones de escritura del
registro AI en la carpeta de usuario. Se repite con la variable pública
INGETRAZO_AI_REGISTRY; no se modifica el anfitrión para sortearlo.
El informe distingue regresiones relacionadas de la batería completa de
IngeTrazo, que no se afirma haber ejecutado. No usa bibliotecas de SketchUp.

## Límites

No resuelve capas concéntricas en muros curvos, Psets arbitrarios ni tuberías.
Aceptar capas en losas y cubiertas no implementa un generador de cubiertas.
