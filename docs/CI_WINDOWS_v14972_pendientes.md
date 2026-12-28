# Verificación de Windows: cierre del 27-12-2026

**El bloqueo está resuelto.** La [ejecución 52170470638](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/actions/runs/52170470638), del commit `21dd09687cf4dee99a3d49ab0ffb3f5bfdcc5900`, termina en `success` en Linux y Windows. En cada plataforma pasan 6904 pruebas, con seis omisiones declaradas por materiales externos; pasan también las siete pruebas de la cadena IFC y la construcción y comprobación del instalable aislado.

El anfitrión de esta CI es IngeCAD 0.8.1, commit `42a39660198e48f44cd427f967174fe8cc7f7da6`, con IngeTrazo 0.6.6. No se confunde este cierre con la adaptación a IngeCAD 0.8.2.1 de la v1.49.73. Los recorridos Qt se realizan con plataforma `offscreen`.

## Correcciones aplicadas

- **W1:** el manifiesto del ZIP utiliza nombres POSIX; el comprobador rechaza separadores de Windows dentro del contrato del paquete.
- **W2:** los procesos aislados conservan `-I` y añaden `-X utf8`; se lee su salida con codificación explícita. Una prueba impide omitir esta configuración.
- **W3:** las rutas del equipo, la cobertura y la carpeta de extensiones se comprueban según el sistema. Cada proceso de Windows dispone de su propio `APPDATA`.
- **W4:** se conserva la referencia sellada de R51 y se añade la geometría completa que la produce. La comparación entre base y entrega en el mismo Windows es idéntica; entre sistemas, las diferencias de seno y coseno se contrastan cota a cota con tolerancia de 1e-12 m, sin sustituir la huella ni redondear puntos.
- **W5:** la batería se distribuye entre cuatro procesos, manteniendo cada fichero completo en uno. Windows termina la batería en 853,53 s; Linux, en 506,67 s.
- **Copia concurrente:** la primera repetición de `6a8dfcb` superó Windows, pero Linux registró tres errores al copiar bytecode temporal de otro proceso. El commit `21dd096` excluye `__pycache__` y `*.pyc` de las copias de fuentes de las pruebas. La prueba nueva falla antes de corregirlo; la nueva CI completa pasa en ambos sistemas.

Estos cambios afectan a pruebas, scripts de empaquetado y CI. Los directorios de la aplicación conservan su contenido respecto a `6a8dfcb`. No se regeneran las ocho referencias congeladas.

Se fusionó el PR #4 y después el PR #3, con commits de fusión. `main` y `integraciones/v1.49.72-dev` quedan en `ebffa4b3a01135cfadb1a767cc6e017570523d7a`, cuyo árbol coincide con el ensayado. Los datos del cierre están en [`evidencias_v14972/cierre_A/ci_cierre.json`](evidencias_v14972/cierre_A/ci_cierre.json).

## Registro histórico del bloqueo inicial

Los apartados siguientes describen el estado anterior a las correcciones. Se conservan para explicar el diagnóstico; no representan el estado actual de Windows.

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
