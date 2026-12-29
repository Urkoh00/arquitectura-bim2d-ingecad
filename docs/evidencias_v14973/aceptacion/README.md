# Aceptación de la v1.49.73-dev

La [ejecución 52466339526](https://github.com/Urkoh00/arquitectura-bim2d-ingecad/actions/runs/52466339526)
ha terminado correctamente en Linux y Windows sobre
`a4deba8e965e89d6320c4206e27c51a9a8d9b161`.
Objetivo: IngeCAD 0.8.2.1, commit
`6ba2c2fb8447da6d3f2255c856b027559fb57ad4`, e IngeTrazo 0.6.6.

Cada sistema supera 6958 pruebas de la batería, con las seis omisiones externas
identificadas en el JSON; siete pruebas IFC y cinco lentas, sin omisiones;
y el instalable, con 76 copias verificadas y tres cargas correctas.

`ci_a4deba8.json` conserva los recuentos de los XML, los motivos de omisión,
los pasos de CI y los tres recorridos de botones. Los modos cubren órdenes
que se repiten entre sí: no deben sumarse como órdenes distintas.

Los dos ZIP son los artefactos originales de GitHub, sin recomprimir ni modificar:

| Archivo | Artefacto de GitHub | SHA-256 |
| --- | --- | --- |
| `aceptacion_a4deba8_linux.zip` | 18123266711 | `13d4a0480858080985467d48bf7590b470833a7ff10f6bc7809fa592d75ad90a` |
| `aceptacion_a4deba8_windows.zip` | 18124860837 | `ca4047f18d56566eef23e146fd78991ee237d59841ad88200ad466ed07bfbcef` |

Contienen `bateria.xml`, `cadena.xml`, `lentas.xml` y los JSON/registros de
las opciones en ventana real. La ubicación interior difiere según el sistema.
Son modelos de prueba sintéticos; no contienen planos privados.

El commit posterior de cierre añade únicamente el informe y estas evidencias.
No modifica aplicación, pruebas ni configuración de CI. La omisión de otra
ejecución por ese cambio documental no sustituye ni altera esta aceptación.
