# Entrega R49 — biblioteca ampliada y puerta fusionada

30-11-2026. Codex, para revisión de Claude. Base fijada por el propietario:
**v1.48.47-dev**, instantánea local `22e079d`. El DOCX inicial citaba v1.48.46;
la instrucción directa y su adenda prevalecen. No se presenta esta instantánea
como un commit del main privado más reciente.

## Resultado

Se rehacen las 27 piezas de R46 y se añaden 64: **91 piezas en nueve familias**.
El catálogo comparte un generador gráfico, parámetros y validación. Cada pieza
guarda alto, clase, condición de ayuda 2D y una de cuatro esquinas de inserción a nivel de suelo. Los identificadores
de tipo previos se conservan; horno, lavavajillas y sillón no se duplican.

La galería por familias, búsqueda y miniaturas se inspira en el flujo de la
referencia adjunta: elegir una pieza, revisar propiedades y anclaje e insertarla.
Las miniaturas físicas son proyecciones axonométricas de los sólidos propios;
las ayudas gráficas conservan miniaturas 2D. No se usan renders copiados. El aspa roja pertenece a la elección, no al bloque CAD.

La biblioteca se mantiene ligera: **máximo inicial 70 vértices**, límite validado
80, en las definiciones de partida y por combinación validada de parámetros. Las curvas se reducen
a polígonos pequeños, sin texturas, mallas ni recursos de terceros. El catálogo inicial suma 2168 vértices de planta. La definición
de bloque se comparte entre instancias iguales con identidades independientes.
El tamaño exacto de los modelos sintéticos se recoge en el inventario de la entrega.

Se añade el amueblado por uso a BLOQUE y -BLOQUE. Antes de esta propuesta, las fuentes
de v1.48.47 no implementaban ese flujo, aunque una entrada histórica del manual
lo atribuía a R46. Ahora cocina, baño, lavandería, dormitorio y salón tienen recetas
ejecutables, contención real, evitación de otras piezas y reserva conservadora
de puertas. Las colocaciones se agrupan en un Deshacer; se informa de las omisiones.

## Puertas: decisión del propietario

La opción correcta es **puerta de v1.48.47 + tapajuntas por ambas caras + manillas
de la referencia Croquis2D v9**, adaptadas al motor existente. No la puerta v9.1,
cuya manilla interior estaba mal. La adenda se incorpora al encargo R49 versionado.

Se incluye el parche de tapajuntas/proyección ya preparado en la propuesta v9.2,
sin el adaptador del contrato Croquis2D 1.1: R49 no necesita ese lector. **Si Claude
ya ha integrado ese parche de puerta, debe omitirlo, no reaplicarlo.**
Los siguientes parches son independientes de esa adaptación de intercambio.

Una referencia geométrica de la puerta original, extraída del ZIP v1.48.47, permite
probar que no desaparece ni cambia ninguna de sus figuras. Se añaden cuatro jambas
de tapajuntas y dos manillas en planta, con doce combinaciones de mano/lado/giro.
Las dos L tienen vástagos de igual longitud y normales correctas. Se conserva la
hoja 825 mm, el cerco 45 mm y el hueco 915 mm del ejemplo. El volumen de tapajuntas
deriva de sus piezas; la ficha, la memoria y la persistencia usan los mismos datos.

No se activa una sustitución global de puertas ni de bloques antiguos insertados.
La renovación se aplica al catálogo y a las nuevas inserciones. Las ediciones
nativas continúan reconciliando el modelo y conservando IDs y Deshacer/Rehacer.

## Objetos 3D, alzados y secciones — ampliación del propietario

El propietario amplió el encargo durante el desarrollo: no bastaba dejar alto
y clase para el futuro. Se generan **77 tipos físicos 3D** y se excluyen las 14
ayudas solo 2D. `muebles_catalogo.geometria` es la definición común de perfiles,
anotaciones de planta y piezas. `muebles_piezas` añade los componentes físicos;
`muebles_modelo` resuelve su unión y cantidades. `exchange.build` entrega esas caras
a ALZADOARQ, SECCIONARQ y a la extensión. No se crean alzados alternativos por tipo.

Hay camas con bastidor, colchón y almohadas; asientos con bastidor, cojines y
respaldo; mesas con tablero y soportes; carcasas huecas y baldas; vasos sanitarios
y equipos esquemáticos. La unión se calcula por bandas de altura y resta en
planta: un encuentro de piezas no duplica el volumen. El modelo no se filtra ni
muta por perfil. Sus vistas y dependencias usan la geometría real.

Todas las clases declaradas se contrastan con IFC4. El cuadro eléctrico usa
`IfcElectricDistributionBoard`, porque `IfcDistributionBoard` no es una entidad
IFC4. Se revisaron tanto `core/turkiye_delivery.rules()` como la lista efectiva
`core.bim.IFC_CLASSES` del escritor oficial de IngeTrazo 0.6.4.1. No se confunden.

El anfitrión no incluye todavía esas clases específicas: los objetos se envían
como **proxies explícitos**, con su intención IFC, tipo, medidas y piezas preservados.
La extensión los coloca en ARQ-MOBILIARIO, sin modificar fuentes del anfitrión.
La cadena completa comprueba 91 símbolos, 77 objetos, IGZ guardado/releído e IFC
con 77 proxies y **0 errores EXPRESS**. El mayor error volumétrico tras el paso
por las coordenadas del anfitrión es aproximadamente **6,77 × 10⁻⁶ m³**; se registra
la tolerancia del ensayo. No se afirma una semántica IFC de mobiliario completa.

La nota separada recoge el trabajo pendiente para las clases específicas, sin
enviarlo ni crear incidencias. Los modelos son esquemáticos de arquitectura,
con sólidos ligeros; no son catálogos de fabricación ni simulaciones de aparatos.

## Validación y reservas

El informe de pruebas final de la entrega recoge los recuentos y comandos exactos.
Se incluyen la reproducción inicial de tipos ausentes y los resultados corregidos.
Las pruebas cubren cada tipo nuevo, presupuesto, dimensiones, anclaje, clasificación,
inserción/capa, persistencia, edición nativa, miniaturas, variante sin cuadros,
contención, barridos reales, rollback, Deshacer/Rehacer y ausencia de sólidos de ayudas.

En la ventana real de IngeCAD se ejecutaron BLOQUE y -BLOQUE, filtro Cocina,
selección de isla, anclaje posterior izquierdo y edición/deshacer/rehacer. El DXF con 91 piezas
pasa la auditoría nativa. Plataforma Qt xcb, perfil planos, OpenGL activo y sin
excepciones. Las advertencias de caché de solo lectura del contenedor no impidieron
el ensayo. No se prueban versiones anteriores de IngeCAD/IngeTrazo.

El amueblado usa búsqueda finita y cajas conservadoras de barrido. Puede omitir
piezas que un proyectista lograría colocar; no recoloca ni encoge para disimularlo.
No ofrece verificación de accesibilidad, circulación o instalaciones. El estilo
se entrega mediante el atlas y la captura para que el propietario lo valore.

No se han usado planos privados, fotografías, bibliotecas de SketchUp ni recursos
de los programas de referencia en los bloques. No se modifican IngeCAD/IngeTrazo,
ni se crean PR, incidencias, publicaciones públicas o comunicaciones externas.


## Rectificación de la manilla exterior

El propietario señaló correctamente que la L exterior estaba paralela a la
interior. La prueba previa solo verificaba longitudes iguales y no bastaba.
Se añade la reflexión punto por punto respecto del eje de la hoja y una referencia
que garantiza que la interior aceptada no cambia. La corrección es un commit
independiente; las láminas de la entrega se regeneran después de ella.

Una primera batería general agotó el almacenamiento temporal y produjo errores
de entorno. Se conserva como evidencia previa y no se presenta como resultado
válido. Se limpiaron exclusivamente caches/copias temporales de pruebas propias
antes de repetir la batería del estado final.


## Suelo, plantas y diseño frontal — últimas precisiones

La ficha elige explícitamente la planta. El punto de inserción del INSERT permanece
en su suelo, en una de las cuatro esquinas de la huella, con posterior izquierda
por defecto. El montaje del cuerpo es un desfase independiente. Se comprueban
NIVELASIGNAR, cambio de elevación, ESCALA, Deshacer y Rehacer, conservando identidad
y montaje. No se introduce otro sistema de plantas o capas.

Los frentes de los módulos de cocina llevan paneles y tiradores reales, también
en las dos alas del mueble en L. Los dormitorios, asientos, almacenaje y aparatos
se han revisado con el mismo lenguaje de volúmenes y proporciones. Las puertas
y tiradores derivan de una definición común para planta, alzado, sección y modelo;
no son detalles pegados a una imagen. Los tiradores conservan su tamaño al editar
las medidas del mueble; una transformación CAD escala el conjunto completo.

La presentación axonométrica es esquemática, con caras planas y una paleta neutra;
no se presenta como render fotorrealista ni como catálogo de fabricación.


## Dos defectos encontrados en la revisión visual final

- En la axonométrica del módulo alto, ordenar las caras por profundidad media
  ocultaba el tirador bajo detrás del panel. Se mantienen los rellenos y se
  calculan los bordes visibles con el mismo motor de líneas ocultas de los
  alzados, tras transformar la cámara. La prueba de visibilidad del tirador
  falla con el código anterior y pasa con la corrección.
- Una pata del sofá en L estaba dentro de su rectángulo envolvente, pero fuera
  del contorno real. Se sitúan seis apoyos en las dos alas. La prueba resta la
  huella real a cada perfil físico y rechaza cualquier superficie saliente;
  se comprueban el sofá y el mueble de cocina en L.

Los dos arreglos tienen commits y pruebas propios. Las evidencias finales se
regeneran tras ellos; los ensayos interrumpidos al cambiar el estado probado
no se computan como baterías terminadas.
