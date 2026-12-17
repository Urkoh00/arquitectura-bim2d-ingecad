# v1.49.34-dev: IFC directo y LINEASAMURO

17-12-2026. Base: v1.49.33-dev. Encargo del propietario: que el plugin exporte a IFC con capas y tipos, que se pueda elegir
entre `.arqbim`, IFC o ambos, y revisar si LINEASAMURO admite mejoras.

## IFC directo

El plugin escribe IFC4 desde el mismo contrato que va en el `.arqbim`. No usa bibliotecas externas: funciona en el IngeCAD
instalado, sin añadir nada. IfcOpenShell solo se usa para validar en las pruebas.

Esto cambia el criterio anterior de no desarrollar un exportador propio. Lo autorizó el propietario el 17-12-2026. La
exportación a IngeTrazo se mantiene igual.

### Comprobaciones

- Batería completa con IngeCAD 0.8.0 e IngeTrazo 0.6.5.1: 5953 correctas, 6 omitidas, 0 fallos.
- Desde el ZIP, sin IfcOpenShell: cuatro edificios guardados y reabiertos, con el IFC válido y todas sus mediciones BC3 enlazadas por identificador.
- 288 modelos distintos, recogidos de las propias pruebas: 0 errores de esquema y de reglas; el volumen y la posición de cada
  elemento coinciden con los del modelo.
- El validador del proyecto (`scripts/validar_ifc.py`) no da errores ni avisos en un edificio de tres plantas.
- Edificio girado en UTM, muros curvos, armarios, mobiliario, fases y las cuatro manos de puerta.
- Propiedades y cantidades contrastadas con las plantillas oficiales.

### Qué falta

- Abrirlo en programas comerciales.
- Clase propia para canalones y bajantes de pluviales, que hoy son genéricos.
- Fronteras de espacio, carpintería paramétrica, perfiles metálicos como perfil y escaleras por tramos.

## LINEASAMURO

Ensayo con una vivienda de 6 muros y 6 huecos dibujada de distintas maneras:

| Plano | Antes | Ahora |
| --- | --- | --- |
| Puertas y ventanas sobre muro sin interrumpir | 0 huecos | 6 huecos |
| Capas `A-WALL`, `Murs`, `Wände`, `Muri`, `Albañilería` | 0 muros | 6 muros |
| Escalera de 10 peldaños en la capa de muros | 15 muros, 9 falsos | 6 muros |
| Multilínea o polilínea con grosor | 0 muros | Todos |
| Muro relleno que rodea un recinto | 0 muros | 4 muros |
| Plano en milímetros sin unidades | 0 muros, sin explicación | Avisa y da el factor |
| Conversión de 180 muros y 180 huecos | 12 segundos | 3 segundos |
| Caras con 5 mm de imprecisión | 4 muros, sin explicación | Avisa y propone el paralelismo |

Son planos sintéticos. No había planos del propietario en esta sesión.

### Qué falta

- Aislar las capas que no se convierten durante la revisión.
- Cotas descompuestas en líneas: dos líneas paralelas separadas un espesor de muro se siguen leyendo como muro.
- Huecos sobre muros curvos dibujados sin interrumpir.
