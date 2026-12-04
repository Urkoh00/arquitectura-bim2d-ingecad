# Auditoría v1.48.72 — Fase 1: integridad y particiones virtuales

Base: v1.48.72-dev, `3d4ca34c8331d13e7434869e02127e1edad13e04`.
Fecha: 04-12-2026. Alcance autorizado: incidencias 004 y 002 de la auditoría.

## Integridad sin silencios (004)

La validación construye la geometría de cada muro por separado. Un muro curvo
inválido conserva su diagnóstico y no impide comprobar los huecos de los demás.
Los huecos cuyo anfitrión no tiene geometría válida se identifican explícitamente:
la exportación omite ese muro y sus dependencias, conservando los elementos válidos.
La validación sigue siendo de lectura; no modifica el dibujo ni sus metadatos.

Pruebas: puerta y armario fuera de otro muro, con una curva inválida presente;
y exportación con un muro válido y otro inválido, ambos con carpinterías.

## Techos que aparecen o desaparecen (002)

Al mover una partición virtual se recalculan recintos y sus falsos techos con el
motor compartido del editor. Se da de alta el techo que pasa a ser necesario y
se retira el que deja de serlo. Se conservan el orden del contrato y la asignación
de planta, incluido el desfase. No se retiran otros recubrimientos del usuario.

Las áreas se miden por las caras interiores de muros y particiones físicos; las
particiones virtuales no tienen espesor. El caso analítico integra el volumen
bajo cada límite superior: una parte bajo forjado y otra bajo falso techo.

En IngeTrazo la preparación no modifica la escena. La aplicación conserva los
grupos existentes, sus identidades y los datos de otros plugins. Tolera grupos
propios sin `ext` y con el espacio de nombres `arquitectura` vacío. Si falla la
aplicación, restaura geometría, jerarquía, capas, materiales y selección y avisa
de actualización pendiente. No añade un paso de historial: Deshacer/Rehacer
acompaña al movimiento nativo. Los grupos de techos retirados se reutilizan al
reaparecer durante la edición; la reserva se libera al cerrar el documento.

Los recursos nuevos sin uso se retiran al deshacer. Los recursos preexistentes
se conservan. Se rechaza retirar un techo al que se hayan añadido grupos propios,
con un aviso para separarlos antes: esos datos no se eliminan silenciosamente.

Las pruebas usan Scene, History, ExtensionApp y MainWindow reales de IngeTrazo,
con tres ciclos de Deshacer/Rehacer, guardado y lectura IGZ y reimportación.
La prueba de fallo induce una excepción durante la aplicación, después de haber
asignado la malla, para comprobar que no queda un estado parcial.

## Instalación y límites

Copie el paquete completo de la extensión, incluido `_arq_virtuales_escena.py`.
El instalador oficial incluye el módulo tanto en `ingetrazo_ext/` como en la
carpeta única `arquitectura_ingetrazo/`. No basta con copiar el archivo principal.

Esta fase no modifica IngeCAD ni IngeTrazo ni incorpora retorno de geometría
virtual por `.arqcambios`. El estado actualizado se guarda en IGZ. Se prueban
IngeCAD 0.8.0 e IngeTrazo 0.6.4.2, sin ensayar versiones anteriores.

## Decisión pendiente de implementación: tapajuntas (fase 2)

El propietario autoriza revisar la solución. El espesor de muro de 0,20 m no
será una imposición: el proyectista podrá determinar el umbral. Esta decisión
se aplicará en la fase de carpintería, junto con la corrección del diálogo de
referencia; no se mezcla con las correcciones críticas de esta fase.

Las evidencias de la entrega detallan la batería completa, la comparación
rojo→verde, los recorridos automáticos en ventana nativa, los paquetes y sus SHA-256.
