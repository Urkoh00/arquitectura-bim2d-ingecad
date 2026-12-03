# Auditoría 3 — Parte 2: carpinterías, armarios y cubiertas

Base: fuentes v1.48.65-dev, commit `91ffa63607a44a7481f231de12c0cdf81252c741`.
La entrega prepara v1.48.66-dev para que Claude intente integrarla, conforme a
la rectificación del propietario. No publica esta propuesta en `main`.

## Correcciones

- **011:** CARPINTERIA, PUERTAARQ y VENTANAARQ rechazan un armario designado y
  explican que se edita con ARMARIOBIM o PROPIEDADESARQ. El rechazo ocurre antes
  de sustituir el modelo; la API también protege una sustitución genérica.
  La edición explícita de armarios conserva su camino habitual.
- **012:** la tabla y la modificación de selección preparan la altura mediante
  `cabinets.ajustar_frente`, que ya emplean inserción y regeneración. Consultan
  el límite real, incluido el intradós del forjado, sin confundir la altura total
  del maletero con `altura_puertas`. Desactivarlo restaura esa altura de puertas.
  Se valida la división antes de iniciar la edición. `opening_change` conserva
  la altura de puertas cuando recibe la altura total ya resuelta, mediante un argumento explícito que no viaja
  al modelo. La edición por texto conserva su interpretación de la altura.
- **014:** CUBIERTAARQ consulta los metadatos de los muros originales resueltos
  desde las aristas de encuentro; elimina repeticiones por handle, sin redondear
  coordenadas. CUBCSV y -CUBCSV informan de una cubierta inválida y terminan
  antes de pedir la ruta o abrir un selector de archivos.
- **016:** -PROPIEDADESARQ sobre una cubierta válida indica que debe editarse
  con -CUBEDIT y termina sin abrir cuadros. No presupone `wall_id` ni duplica
  el editor de cubierta. Las entidades no admitidas también terminan con aviso.

## Verificación y límites

Hay 15 casos de regresión que fallan sobre la base y pasan con los cambios.
Se añaden además dos casos de paridad de la ficha de armario (adosado y nicho):
ya pasan en la base y comprueban que no se rompe ese flujo. Otro caso reproduce
el efecto secundario detectado durante el desarrollo al editar altura por texto
y pasa después de distinguir explícitamente la altura resuelta de la tabla. La ficha muestra la
altura editable de puertas; el modelo y su vista previa usan la altura total.

Las pruebas comprueban identidad, contrato, persistencia DXF y un único
Deshacer/Rehacer al activar y desactivar el maletero. Un recorrido automatizado
en una ventana nativa de IngeCAD complementa estas comprobaciones con capturas
de tabla, ficha y cubierta creada desde encuentros. En la comprobación de la
variante de propiedades se controla el selector, sin simular un clic manual.
Los resultados completos y sus versiones de anfitrión se incluyen en la entrega.

No cambia el motor de cubiertas ni se incluyen otras partes de la auditoría.
Siguen pendientes el recorrido completo hasta PDF y el recálculo de recintos al
mover la ayuda de partición virtual en IngeTrazo.
