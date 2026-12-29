# Estudio de exportación para certificación energética

ARQBIM-CTEX v1.49.74-dev · Consulta: 29-12-2026.

Este estudio distingue documentación de interoperabilidad comprobada. No se ha
instalado ni ejecutado ningún programa de certificación en esta entrega. Superar
un validador IFC no demuestra que otro programa interprete el edificio correctamente.
La aceptación en cada destino corresponde al protocolo manual del propietario.
Los manuales y programas consultados permanecen fuera del repositorio.

## 1. Versiones y alcance de las fuentes

El registro del MITECO [1], consultado el 29-12-2026, ofrece CYPETHERM HE Plus
2027.a, SG SAVE 2026.0915, TeKton3D TK-CEEP 1310, CE3X 3.2, complemento para
edificios nuevos 3.1.0.0 y CERMA 2026.12.05. Para HULC remite al CTE. Ese registro
indica que desde el 30-09-2026 los registros autonómicos solo admiten certificados
con la última versión actualizada de los procedimientos que enumera [1]. No debe
congelarse esta lista como una regla normativa en código.

La página del CTE consultada [2] ofrece HULC 2.0.2546.1182, con ejecutable de
21-04-2026. Antes de emitir un certificado debe comprobarse de nuevo la versión
publicada y el procedimiento reconocido; este estudio no sustituye ese control [1,2].

| Destino | Entrada documentada y datos | Lo disponible en ARQBIM | Lo pendiente |
|---|---|---|---|
| HULC | Proyecto propio `.ctehexml`; el lector abierto [9] interpreta DatosGenerales, EntradaGraficaLIDER y Definicion_Sistema. [2,9] | Proyecto/clima, recintos, geometría, capas, U y sombras en sus módulos dueños. | Correspondencias BDL, instalaciones y controles de integridad; el formato no es una especificación oficial de intercambio. Solo estudio. |
| CYPETHERM HE Plus 2027.a | Manual §6.1, pp. 91–94: proyecto BIM con geometría IFC4 y conversión a modelo de cálculo vinculado; §6.2: información constructiva e instalaciones complementarias. [3] | IFC4 directo con plantas, recintos, muros, losas, huecos, materiales e identidades. `he_global_modelo` y `he_envolvente` son dueños de la envolvente y sus U. | Límites de espacio de segundo nivel y prestaciones comunes; contraste real de importación, adyacencias, cerramientos e instalaciones. |
| SG SAVE 2026.0915 | Manual §3, pp. 46–47: exportar BIM a gbXML, importar mediante OpenStudio, revisar geometría, emparejar superficies y introducir puentes y características térmicas. [4] | Recintos, superficies interiores, envolvente y puentes ya calculados. | No se ha verificado importación directa de nuestro IFC. El flujo documentado es gbXML. Adaptador y prueba externa posteriores. Solo estudio. |
| TeKton3D TK-CEEP 1310 | Manual de octubre de 2026, §6.1.7, p. 22: el módulo adicional TK-IFC importa/vincula geometrías IFC; enlaza un procedimiento de modelo analítico. [5,10] | Geometría IFC, plantas, soluciones y datos térmicos del modelo. | Verificar licencia del módulo adicional, versión IFC aceptada, creación de modelo analítico, emparejamiento y datos que conserva. No se presume que lea cualquier Pset privado. |
| CE3X 3.2 | Ampliación del manual, §§6.5–6.6: superficies y plantas afectan a los cálculos; la entrada debe corresponder al objeto certificado. [6] | Ficha con áreas, orientaciones, U, puentes y sombras desde los motores existentes. | Transcripción y revisión técnica; los datos de sistemas y perfiles de uso incompletos deben declararse. No se genera un fichero de proyecto propietario. |
| Complemento CE3X 3.1.0.0 | Manual, p. 5: datos de envolvente y puentes como en el procedimiento para existentes; generación de informe/XML para edificio nuevo. [7] | Los mismos datos de la ficha. | El técnico verifica el alcance de edificio nuevo y sus instalaciones en el programa. |
| CERMA 2026.12.05 | Manual, §§2.2.1–2.2.3: datos generales, clima, muros, cubiertas, suelos, puentes y huecos; el programa permite volver a abrir sus proyectos propios. [8] | Ficha para introducir los datos disponibles, identificados por planta/orientación y con procedencia. | No se ha verificado importación automática del modelo ARQBIM. La ficha no es un proyecto CERMA ni un certificado. |

**Precaución sobre los límites de segundo nivel.** El encargo cita una ficha de
buildingSMART Spain. Las dos rutas candidatas consultadas devolvieron 404. El manual
oficial [3] acredita IFC4, pero no permite afirmar por sí solo todos los detalles de
esa ficha. Se conserva el requisito del encargo para nuestra opción experimental;
no se presenta como una compatibilidad comercial ya demostrada. Tampoco se confunde
la vinculación de un IFC con la generación correcta de su modelo analítico [5,10].

## 2. Un dueño por dato

| Dato | Fuente dentro del plugin | Regla de transferencia |
|---|---|---|
| Plantas y cotas | `levels.load` y contrato `exchange` | Identidad de planta y nombre, sin deducirlos de la cota. |
| Superficies de intercambio y puentes | `he_global_modelo.medir`, el usado por CUMPLIMIENTOCTE/HEGLOBAL | Medidas por cara interior; conservar exclusiones, hipótesis y motivos. No usar la superficie bruta exterior del IFC como sustituto. |
| U, solución y origen | `he_envolvente.filas`, `tipologias` y biblioteca térmica del usuario | Una U desconocida queda vacía; no sustituir por U=0. |
| Puentes térmicos | Partidas `encuentros` de `he_global_modelo` | Longitud y ψ, incluyendo grupo supuesto y advertencia de fuera de tabla. Un ψ supuesto no se etiqueta como dato ensayado. |
| Orientación y sombras por hueco | `he_envolvente.contexto`, `perfiles_sombras` y `sombras_geom` | Conservar azimut de referencia y causas de falta de clima. No convertir Fsh anual en un patrón geométrico inventado. |
| Zona climática | `general.zona_cte`, `severidad_verano`, datos de emplazamiento | No asignar una provincia o altitud al ejemplo DB-HR para completar celdas vacías. |
| Sistemas y resultados globales | `datos_cte`/comprobaciones existentes | Solo datos ya disponibles; el plugin no inventa rendimientos, consumos ni clase energética. |

La extracción HTML/CSV y la opción IFC energética deben usar estas fuentes. Sus
pruebas comprueban que no cambian la huella del dibujo ni las comprobaciones. Los
huecos abiertos sin puerta o ventana conservan su condición: no se crea un relleno
ficticio para satisfacer una relación IFC.

## 3. `.ctehexml`: estudio, sin exportador

El código abierto de referencia [9], anclado al commit
`73c9cb39f599b45948819778a7037d96d46f21e2`, describe un contenedor XML con datos
administrativos/climáticos, un bloque de texto BDL (`EntradaGraficaLIDER`) y otro
para sistemas (`Definicion_Sistema`). Su módulo `from_ctehexml` los transforma al
modelo de EnvolventeCTE. El README declara adaptación al DB-HE 2019 y licencia MIT;
no acredita compatibilidad con la última HULC ni constituye una especificación
oficial. No se incorpora código ni datos de ese repositorio a ARQBIM [9].

Un futuro adaptador tendría que resolver referencias a materiales y construcciones,
recintos, polígonos, superficies y ventanas en el BDL, además de usos, clima y
sistemas. Renombrar un XML genérico a `.ctehexml` no produce un proyecto válido [9].
Propuesta posterior: empezar por la geometría y construcciones de los dos ejemplos,
abrirlos en la HULC vigente, guardar y comparar estructura y resultados; pedir
confirmación del propietario antes de implementar. Estimación orientativa, no
compromiso: 3–6 jornadas para prototipo y 3–5 para contraste, condicionadas al acceso
a la versión vigente y a documentación suficiente.

## 4. SG SAVE: estudio, sin exportador

El flujo BIM explícito de su manual usa **gbXML** a través de OpenStudio y exige
emparejar superficies después de importar [4]. El manual enlazado por el registro
2026.0915 no indica en la portada que todos sus apartados se hayan reeditado para
esa compilación; se cita lo que efectivamente documenta. No permite prometer que
nuestro `.arqbim`, IFC o un XML arbitrario puedan abrirse directamente.

Propuesta posterior: estudiar gbXML con sus requisitos de espacios y superficies,
resolver encuentros y sistemas con sus dueños y validar la importación manual. No
se introduce ninguna biblioteca de SketchUp ni se modifica un programa ajeno.
Estimación orientativa: 3–5 jornadas para estudio/prototipo geométrico y 2–4 de
contraste; los sistemas quedan sujetos a un alcance propio [4].

## 5. Informe electrónico del certificado y expediente

El XML de certificado es un **resultado del programa reconocido**, distinto del
proyecto `.ctehexml`. ARQBIM no lo emite ni recalcula su calificación. El encargo fija
como destino el formato electrónico 2.2 que ya lee MEMORIAS-CTEX. El manual de
TeKton consultado cita aún el documento de julio de 2015: no se utiliza esa mención
para certificar el esquema 2.2 vigente [5].

Cotejo propuesto en MEMORIAS-CTEX al recibir el informe del programa reconocido:

| Expediente | Comparación con el certificado | Tratamiento de la diferencia |
|---|---|---|
| Emplazamiento, municipio, provincia, zona y uso | Mismo edificio/alcance certificado | Pedir revisión; no sustituir automáticamente datos del técnico. |
| Superficies y unidades de uso | Contrastar superficie acondicionada y ámbito certificado | Explicar diferencias entre útil, construida y acondicionada, sin igualarlas. |
| Soluciones, U y huecos | Comparar elementos identificables y su criterio de área | Señalar diferencias, factor y origen; no emparejar únicamente por nombre. |
| Demanda ACS declarada/calculada | Misma ocupación, uso y temperatura de referencia | Dejar pendiente si el certificado usa otra hipótesis. |
| Consumo, emisiones y clase | No existen como resultado certificado en el `.arqexp` | Se conservan como resultado externo con fecha, versión y autor. |
| Huellas del modelo y contenido | Vincular el certificado a la revisión exportada | Si cambian las huellas, la revisión documental deja de estar al día. |

## 6. Protocolo manual de aceptación

1. Anotar versión exacta del programa receptor, versión del plugin, huella del
   modelo, unidades y opciones de exportación. Conservar el IFC original.
2. Abrir la vivienda sencilla y el edificio DB-HR sin corregir silenciosamente
   sus datos. El segundo carece de emplazamiento completo: debe seguir pendiente.
3. Contar plantas, recintos, cerramientos, puertas y ventanas; verificar nombres,
   orientación y cotas. Contrastar las áreas **interiores** con la ficha y el
   modelo de envolvente, incluyendo los descuentos de huecos.
4. Inspeccionar límites interiores/exteriores, terreno y medianeras; comprobar
   correspondencias entre recintos y que no aparecen duplicados ni espacios abiertos.
5. Revisar U y procedencia por solución, puentes y grupos supuestos, sombras y
   datos que faltan. Completar instalaciones solo dentro del programa reconocido.
6. Guardar y volver a abrir el proyecto del receptor; comprobar que no se han
   perdido elementos o prestaciones. Repetir con seis plantas.
7. Adjuntar registro de avisos y diferencias. Solo tras ese ensayo se podrá
   afirmar compatibilidad con la combinación concreta de versiones.

Para una validación de importación IFC en los dos receptores, reservar de forma
orientativa 1–2 jornadas por programa, además de corregir las incidencias que se
reproduzcan. Las estimaciones no autorizan cambios en los programas receptores.

## Fuentes

[1] MITECO, registro de procedimientos, consulta 29-12-2026:
<https://www.miteco.gob.es/es/energia/eficiencia/certificacion-energetica/documentos-reconocidos/procedimientos-certificacion-proyecto-terminados.html>.

[2] CTE, Herramienta Unificada LIDER-CALENER, consulta 29-12-2026:
<https://www.codigotecnico.org/Programas/HerramientaUnificadaLIDERCALENER.html>.

[3] Manual oficial 2027.a, consulta 29-12-2026:
<https://www.miteco.gob.es/content/dam/miteco/es/energia/eficiencia/certificacionenergetica/documentosreconocidos/procedimientoscertificacion/cypethermheplus/CYPETHERM%20HE%20Plus%20-%20Manual%20del%20Usuario%20v2027_a.pdf>.

[4] Manual enlazado por MITECO para 2026.0915, consulta 29-12-2026:
<https://www.miteco.gob.es/content/dam/miteco/es/energia/eficiencia/certificacionenergetica/documentosreconocidos/procedimientoscertificacion/sgsave/Manual_SGSAVE.pdf>.

[5] Manual oficial de octubre de 2026, TK-CEEP 1310, consulta 29-12-2026:
<https://www.miteco.gob.es/content/dam/miteco/es/energia/eficiencia/certificacionenergetica/documentosreconocidos/procedimientoscertificacion/teckton/TK-CEEP-Manual-usuario-octubre-2026.pdf>.

[6] Ampliación del manual enlazada para CE3X 3.2, consulta 29-12-2026:
<https://www.miteco.gob.es/content/dam/miteco/es/energia/eficiencia/certificacionenergetica/documentosreconocidos/procedimientoscertificacion/ce3x/Ampliaci%C3%B3n%20Manual_usuario_CE3X.pdf>.

[7] Manual del complemento para nuevos, enlazado para 3.1.0.0, consulta 29-12-2026:
<https://www.miteco.gob.es/content/dam/miteco/es/energia/eficiencia/certificacionenergetica/documentosreconocidos/procedimientoscertificacion/complementoce3x/Manual%20complemento%20CE3X%20para%20edificios%20nuevos.pdf>.

[8] Manual de usuario CERMA 2026.12.05, consulta 29-12-2026:
<https://www.miteco.gob.es/content/dam/miteco/es/energia/eficiencia/certificacionenergetica/documentosreconocidos/procedimientoscertificacion/cerma/Manual%20de%20usuario_CERMA_2026_12_05.PDF>.

[9] `pachi/hulc2envolventecte`, README y módulos `src/parsers/ctehexml.rs` y
`src/cte/from_ctehexml.rs`, commit 73c9cb39f599b45948819778a7037d96d46f21e2,
consulta 29-12-2026:
<https://github.com/pachi/hulc2envolventecte/tree/73c9cb39f599b45948819778a7037d96d46f21e2>.

[10] Procedimiento del fabricante enlazado desde su manual, consulta 29-12-2026:
<https://www.imventa.com/modelo-analitico-tekton3d-desde-ifc>.
