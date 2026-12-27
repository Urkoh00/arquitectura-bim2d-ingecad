# Verificación de Windows pendiente

La implementación de la v1.49.72 tiene batería completa y cadena IFC correctas
en Linux. **La entrega no está validada en Windows.** La ejecución
[52137399006](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/actions/runs/52137399006),
trabajo 161218219672 del commit `1480e9e`, se interrumpió al llegar al límite de
tiempo. Su salida parcial registra **77 fallos, 5335 pruebas correctas, cinco
omisiones y cuatro casos lentos excluidos**. No terminó todos los casos.

El inventario exacto, con sus mensajes, está en
[`evidencias_v14972/ci_windows_pendiente.json`](evidencias_v14972/ci_windows_pendiente.json).
No se desactiva la matriz ni se marcan esos casos como omitidos. Tampoco se
afirma que todos sean anteriores a la entrega: falta ejecutar la base en ese
sistema y contrastar cada grupo. Los resultados verdes de Linux no sustituyen
esa comprobación.

## Qué se ha podido confirmar

1. La primera ejecución de Windows no podía recoger una referencia JSON porque
   `read_text()` empleaba cp1252. Se añadió `PYTHONUTF8='1'` al entorno de CI.
   La siguiente ejecución pasó esa recogida y descubrió los demás fallos.
2. El comprobador del instalable intenta leer un nombre ZIP como
   `arquitectura_ingecad/geom\\__init__.py`. La lista de geometría del manifiesto
   usa `str(p.relative_to(SOURCE))`, dependiente del separador del sistema, en
   `scripts/bundle_roundtrip.py:37`. Este script y `comprobar_paquete.py` están
   intactos respecto a `c6ce77b`. Es un defecto concreto de portabilidad del
   empaquetado que debe corregirse conservando nombres POSIX dentro del ZIP.
3. Varios recorridos en ventana ejecutan Python con `-I` y el padre recoge texto
   con `text=True`. Los logs muestran errores de decodificación UTF-8 de bytes
   como `0xe9`. El modo aislado ignora `PYTHONUTF8`; fijarlo en el proceso padre
   no basta para esos hijos. Debe revisarse la codificación de entrada, salida
   y archivos de cada recorrido; no basta con ocultar la excepción.

Estos hechos no explican por sí solos los 77 fallos. También hay discrepancias
de rutas, diagnóstico de extensiones, cobertura y cinco huellas geométricas de
R51. Esas huellas no se han regenerado ni se ha redondeado la geometría para
forzar una coincidencia.

## Propuesta de cierre, separada de los cambios estructurales

| Prioridad | Actuación | Comprobación necesaria |
| --- | --- | --- |
| W1 | Nombres POSIX en el manifiesto y en el comprobador del ZIP | Reproducir el nombre con una ruta Windows y comprobar el instalable aislado en ambos sistemas. El contenido de los módulos debe seguir siendo el mismo. |
| W2 | Codificación explícita de los subprocesos aislados y sus archivos | Mantener `-I`; usar `-X utf8` donde corresponda y UTF-8 explícito al leer/escribir. Repetir los recorridos afectados con caracteres no ASCII, conservando el contenido de los mensajes. |
| W3 | Expectativas de rutas y diagnóstico de extensiones | Usar rutas nativas para archivos y POSIX para contratos/ZIP, distinguiendo ambos casos. Contrastar la búsqueda de extensiones con un caso mínimo. |
| W4 | Cinco huellas de R51 | Comparar base y entrega en el mismo Windows y con las mismas dependencias. Determinar si cambia geometría, serialización o precisión. Conservar las referencias originales; no sustituirlas por el resultado observado. |
| W5 | Duración de la matriz | Medir el tiempo tras corregir los bloqueos; valorar distribución por fichero con procesos separados o un límite suficiente. Repetir la batería entera, la cadena IFC y el instalable. |

Estas actuaciones son una propuesta de seguimiento. No se han aplicado cambios
geométricos, normativos ni de la zona reservada para conseguir un resultado
verde. El PR se entrega para revisión, sin fusionar y con este bloqueo visible.
