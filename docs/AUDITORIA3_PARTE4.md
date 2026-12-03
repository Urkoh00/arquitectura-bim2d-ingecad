# Auditoría 3 — Parte 4: consola, texto y niveles

Base: v1.48.67-dev, `3c75c6d91f1f9b3792b1ba1eb6701b5d98515fb8`.
Se conservan las partes 1–3 integradas. Esta parte no cambia los anfitriones.

## Correcciones

- **005:** BLOQUE y -BLOQUE usan el mismo reconocimiento de identificadores,
  números y nombres visibles, sin distinguir mayúsculas. «Punto» solicita texto
  literal para recibir «posterior izquierda» completo. Un texto desconocido
  sigue disponible para el tratamiento de la orden nativa.
- **008:** un elemento sin vínculo se asocia al nivel más próximo a cota cero.
  En empate se prefiere la elevación inferior y después el identificador, para
  que el resultado no dependa de nombres ni del orden de la tabla. Se conserva
  su cota absoluta mediante el desfase. Los elementos vinculados conservan su
  identificación y sus reglas de movimiento. Un nivel inexistente se rechaza
  antes de editar el catálogo. La ficha explica esta regla de adopción.
- **010:** si solo hay una rejilla, el fallo de borrado se informa y termina la
  orden. La capa bloqueada, el modelo y el historial quedan intactos. El fallo
  previo era una pregunta vacía; no era un AttributeError.
- **007:** -ESTRUCTURAVERIFICAR informa una vez y termina si falla la escritura
  del CSV o si cambió la cubierta durante el cuestionario. La operación no
  sobrescribe la cubierta modificada. Una extensión distinta de .csv permite
  corregir solo la ruta, sin volver a elegir la acción.

## Contrato de validación de preguntas de texto (Mejora 4)

`linea_campos.ErrorValidacionCampo` es un ValueError específico para una
entrada corregible. Conserva el campo actual; su parámetro opcional `clave`
permite regresar al campo responsable de una validación cruzada. Tras la
validación final se vuelve al último campo visible; si ninguno es visible,
la orden termina sin repetir la aceptación ni entrar en recursión. Los lectores
numéricos, de opciones, intervalos y pendientes usan esta excepción. Un intento
rechazado no conserva los valores derivados que haya calculado `cambiar`.

OSError, RuntimeError y los errores de dominio no marcados como validación
informan una vez y cierran las preguntas. También se controla el fallo al
preparar las opciones de la pregunta. No se convierte cualquier excepción en
un nuevo intento, ni se ocultan errores de programación arbitrarios.

En -SINCRONIZARARQ, un contenido de archivo inválido es una validación explícita
que permite elegir otra ruta. Un fallo físico de lectura termina la orden.
La exportación por texto tampoco reinicia la orden si recibe un OSError.
Ninguna de estas variantes añade diálogos ni selectores de archivo.

El cuestionario no deshace comandos anteriores por su cuenta. Las mutaciones
siguen usando la transacción arquitectónica existente: si falla uno de sus
pasos, se revierte esa operación y se conserva el historial previo. La prueba
incluye un muro previo, una creación fallida y un Deshacer posterior.

## Verificación y límites

Las pruebas nuevas reproducen los cuatro hallazgos antes de corregirlos y
comprueban el cierre operativo, el reintento de un campo y la conservación del
modelo. Se contrastan las baterías completas de base y propuesta con los mismos
anfitriones actuales y ARQ_PERFIL=termico. Los resultados exactos, XML, parches,
comprobación de reaplicación y capturas se adjuntan en el dosier de entrega.

Pendientes fuera de esta parte: persistencia atómica y catálogo corrupto (parte
5), las partes 6–7, el recorrido completo hasta PDF y el recálculo de recintos
al mover ayudas de partición virtual en IngeTrazo.
