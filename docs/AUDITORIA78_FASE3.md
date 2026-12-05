# Auditoría v1.48.78 — fase 3: datos incompletos y documentación

Entrega v1.48.82-dev, 5-12-2026. Base v1.48.81-dev,
`bd2740aa09b0b47808e443ecbd74e2770d06ca2e`.

## Pilares antes de distribuir un baño

`bano_distribucion` resuelve los vínculos a niveles con el resolvedor común.
Después exige los campos del esquema, cota base finita, altura positiva y
sección válida, con coordenadas finitas. Una altura derivada de niveles se
calcula antes de exigir el dato: no se confunde con un dato ausente de un pilar
manual. La propuesta no escribe medidas de vuelta en la fuente.

Un rechazo registra «Amueblado de baño» y muestra el identificador BIM y el
manejador de la entidad. No se convierte una altura ausente en cero, ni se
ignora un obstáculo inválido. Se interrumpe la propuesta antes de insertar
muebles o añadir un paso al historial. Se conservan las comprobaciones de
colisión existentes y las áreas por caras interiores del recinto.

La lectura es deliberadamente conservadora: un pilar incompleto encontrado
al preparar los obstáculos exige revisión, aunque luego pudiera descartarse
por cota. Sin sus datos válidos no puede afirmarse que no afecta al baño.

## Memoria de carpintería

La definición de tipo usa las piezas del motor existente de carpintería.
Para una carpintería móvil debe haber manillas con cajas de seis coordenadas
finitas y extensión positiva en sus tres dimensiones. La altura del tipo se
obtiene de esas mismas piezas, como antes para el caso válido. El error añade
la identidad de la carpintería, en lugar de propagar el fallo de `min()` sobre
una secuencia vacía o guardar una altura cero inventada.

La validación sucede al preparar la memoria, antes de ejecutar el comando que
guarda marcas, catálogo y plano. Si una pieza es incoherente no se modifica
ninguno de ellos, tampoco al actualizar una memoria existente. Los huecos y las
ventanas fijas siguen sin exigir manillas; las opciones de hojas, ambas caras,
ventanas de dos manillas y frentes de armario usan sus definiciones existentes.
No se cambia la representación ni la política aprobada de tapajuntas.

## Documentación contrastada

- Cabecera de la fase 4 de la auditoría 72 reparada en el manual.
- Se explica el volumen por distintas alturas bajo forjados horizontales
  parciales y huecos, y el límite de este resolvedor: no calcula techos
  inclinados ni un elemento independiente de falso techo. No se promete una
  utilidad por el mero hecho de que exista en otro módulo.
- Se distingue la red y cuadro gráfico de pluviales en Planos 2D de los
  campos hidráulicos, su cuadro detallado y CSV ofrecidos en Modelo BIM.
- El párrafo general de órdenes ya recoge el reintento CSV de la fase 2.
- Los números de versiones antiguas se mantienen como historia. El inventario
  vigente se genera desde el plugin, sin una segunda lista escrita a mano.
- No se renombra la carpeta `arquitectura`. Los documentos supuestamente
  ausentes sí viajan en fuentes e instalable: el dosier de código es otra
  entrada. `MANIFIESTO_REVISION.json` en la entrega permite comprobarlo con
  nombres y SHA-256, junto a las revisiones públicas de API consultadas.

## Pruebas y recorrido nativo

36 casos nuevos: 29 fallaban en la base y 7 son controles. Pilares: 18 casos,
15 rojos; memoria: 18 casos, 14 rojos. Se incluyen medidas ausentes, no finitas,
sección inválida, alturas de niveles, manillas ausentes o deformadas y rechazo
sin efectos en plano, catálogo, marcas e historial.

`tests/ventana_auditoria78_f3.py` usa la ventana nativa de IngeCAD en Planos 2D,
con OpenGL y un modelo sintético: carga un pilar al que se ha quitado la altura,
comprueba el rechazo, repara con la edición existente y amuebla. Después retira
piezas de manilla de una medición mediante una inyección de prueba, comprueba el
rechazo de Actualizar y retira la inyección. Con la fuente válida edita una
puerta, actualiza el plano y verifica Deshacer/Rehacer y reapertura DXF.

Se exige igualdad exacta del dibujo y profundidad del historial tras los dos
rechazos. En operaciones válidas se conservan las identidades BIM y geometrías.
Los bloques compartidos de mobiliario se eliminan al quedar sin uso y Rehacer
los reconstruye: se compara nombre y geometría, sin confundir sus manejadores
internos de recurso con la identidad del INSERT. Para el plano se reutiliza el
comparador de etiquetas y bloques gráficos de cotas del arnés R27/R28. No se
relajan las huellas de concurrencia del producto. Los rechazos inducidos no se
presentan como fallos espontáneos de un dibujo válido.

La entrega recoge los resultados finales de la batería completa, la reaplicación
de parches, la carga aislada del paquete y las capturas. Cada corrección va en su
commit con su prueba. Se ensayan los anfitriones vigentes, sin modificar sus
fuentes. No se inicia la fase 4 de caché del modelador ni la etapa 2 de usabilidad.
