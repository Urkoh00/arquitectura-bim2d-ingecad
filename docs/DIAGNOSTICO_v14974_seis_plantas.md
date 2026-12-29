# Diagnóstico del recorrido largo y de los cierres de proceso

ARQBIM-CTEX v1.49.74-dev · 29-12-2026.

## Recorrido de opciones: termina y conserva todas las comparaciones

El ensayo partió de la base integrada v1.49.73 y de IngeCAD 0.8.3 exacto
`383536be`, con la biblioteca Rust compilada y cargada (ABI 5), en Linux.
No se amplió el tiempo de espera del subproceso ni se desactivó el diagnóstico.

| Recorrido | Órdenes | Avisos | Comparaciones | Diferencias |
|---|---:|---:|---:|---:|
| Censo general | 178 | 556 | 2672 | 0 |
| Tras designar | 29 | 40 | 146 | 0 |
| Rutas guiadas | 61 | 379 | 1816 | 0 |
| Total de comparaciones | — | — | 4634 | 0 |

Pytest finalizó con **3 pruebas correctas**, 15 no seleccionadas, en 3699,02 s.
Los cuatro trabajadores siguieron avanzando después del aviso de dos minutos.
Ese aviso es `faulthandler_timeout=120`, que imprime la pila; el plazo real de
cada subproceso es de 3600 s. El total agrupa tres recorridos sucesivos y no
equivale a un trabajador bloqueado durante una hora. La máquina dispone de una
cuota de dos CPU. Los JSON originales se conservan como evidencia.

La matriz final debe repetir el recorrido sobre el código completo de la .74,
también en Windows y sin cargar la biblioteca nativa. Este ensayo local no
sustituye esa aceptación.

## Cierre en seis plantas: aislamiento del mecanismo de diagnóstico

Dos ensayos locales de expediente terminaron con SIGSEGV al producirse el
volcado temporizado de Pytest. La salida se interrumpía dentro de la propia
impresión de la pila, con marcos `File ???`. No se atribuye ese síntoma al
modelo, al JSON exportado ni a la biblioteca Rust sin un contraste.

`scripts/reproducir_volcado_json.py` permite repetir el contraste sin cargar
ningún módulo del plugin, IngeCAD, IngeTrazo ni paquetes externos. Ejecuta dos
rutas sobre el mismo JSON sintético: un control y la misma operación con
`faulthandler.dump_traceback_later`. Los hijos arrancan con `-I -S` y tienen
una fecha límite externa. El intervalo breve del reproductor aumenta la
frecuencia del diagnóstico; no pretende reproducir la duración del edificio.

En el intérprete local CPython 3.12.14/Clang:

- El control sin volcado terminó con retorno 0.
- Los tres intentos con volcado temporizado terminaron con retorno -11
  (SIGSEGV).
- Un control adicional sin temporizador completó 194500 lecturas.

El mismo síntoma se reprodujo con el Python 3.13.5 del sistema, con el
CPython 3.12.16/GCC distribuido por `actions/python-versions` y fuera del
aislamiento de comandos. Esos contrastes ejecutan **solo la biblioteca
estándar**; no son ensayos del plugin con otro anfitrión.

Esto aísla un fallo de la ruta de volcado temporizado en este entorno. No
identifica la instrucción nativa que lo causa ni demuestra que afecte a todos
los equipos. No se modifica Python ni ningún anfitrión, y no se cambia el
`faulthandler_timeout` de la batería para esconderlo.

## Expediente real de seis plantas

La prueba usa la orden `-EXPEDIENTEARQ`, incluyendo su índice de lectura
compartida, y no una llamada directa al motor sin el contexto de la orden.
Escribe dos ficheros, los relee, valida su JSON Schema y el validador del dueño,
compara ambas huellas de contenido y comprueba que la huella del dibujo no cambió.

| Motor del anfitrión | Resultado | Tiempo local |
|---|---|---:|
| Nativo compilado | 1 correcta, 9 no seleccionadas | 64,79 s |
| Nativo desactivado | 1 correcta, 9 no seleccionadas | 65,64 s |

Ambas ejecuciones conservaron el diagnóstico de Pytest de 120 segundos activo.
No se presenta el ensayo abortado de la API directa como prueba correcta.

## Recorrido IFC de seis plantas

El recorrido completo de EXPORTARBIM, validación EXPRESS, geometría bruta/neta
y estabilidad de GlobalId pasó en **88,95 s**. La validación EXPRESS se ejecuta
sobre la primera exportación; las otras dos comprueban repetición e identidad
tras editar otro elemento, sin repetir una validación de esquema idéntica.

Este recorrido se ejecuta en `tests/recorrido_ifc_v14974.py`, como hijo de la
prueba, con un plazo externo de 360 s. El hijo conserva `-X faulthandler` para
fallos reales y todas las aserciones; el volcado temporizado de Pytest sigue
activo en el padre. No se suprime una aserción ni se considera correcto un
proceso que excede su fecha límite o retorna un error.

## Otros límites del entorno

Como contraste adicional se ejecutaron pruebas originales del anfitrión:
253 correctas, 4 omitidas y 4 fallidas. Las cuatro fallidas esperan que desaparezca
el PID de un auxiliar después de matar su padre. En este contenedor los auxiliares
ya estaban terminados, como zombis bajo PID 1; la evidencia registra ese estado.
No son fallos de conservación del modelo BIM y no se han cambiado esas pruebas.
