# Integración privada de R49

30-11-2026. Propuesta para Claude sobre **v1.48.47-dev**, por indicación expresa
del propietario. No es una nueva versión oficial ni una integración en main.

## Contenido y base

- Fuentes completas de la propuesta, incluido el código compartido generado para
  la extensión de IngeTrazo, pruebas, guía y manual actualizado.
- Serie numerada de parches `git am`, informe, manual Word/Markdown, atlas de las
  91 piezas, comparador de puerta, procedencia e inventario con sumas.
- Evidencias finales y modelos sintéticos DXF, contrato, IGZ e IFC experimental.
  No se incluyen los PDFs de referencia ni planos del propietario.

La instantánea local de base es `22e079d12291d77fd027177c938ee1bde1c059bb`, creada
con el ZIP aportado. **No se presenta como SHA del main privado.** Su ZIP tiene
SHA-256 `662f55be7128263ea1e084ccff302225f3c159789ed5caf4950654daa8d84f95`.
Esta base se puede contrastar con `PROCEDENCIA.json` y con el árbol de los parches.
No se han añadido los cambios de R48B ni el lector Croquis2D 1.1 de otra propuesta.

## Aplicar

Trabajar en una rama de revisión de la base indicada. Comprobar primero las sumas
y la equivalencia del árbol, si el repositorio de integración usa otro SHA.
Aplicar la serie en orden mediante `git am parches/*.patch`.

**El primer parche reutiliza el de tapajuntas/proyección de manillas de v9.2.**
Si ese cambio ya está integrado, omitir exclusivamente ese primer parche. La
corrección posterior de la manilla exterior sí forma parte de esta entrega.
No volver a aplicar parches ya integrados ni forzar una aplicación con conflictos.
Si main ha avanzado, Claude debe revisar y rebasar la propuesta sobre sus cambios.

Todos los autores y committers de esta serie usan:
`Urkoh00 <343099309+Urkoh00@users.noreply.github.com>`.
La identidad de versión interna se mantiene en 1.48.47-dev para no adjudicar una
numeración de entrega oficial que corresponde a la integración de Claude.
El ZIP de fuentes se denomina expresamente **propuesta R49** para distinguirlo.

## Comprobaciones

Consultar el informe de pruebas final, con comandos y resultados exactos.
La batería general usa `ARQ_PERFIL=termico`; el recorrido de ventana y las pruebas
específicas comprueban también `planos`. Solo se ensayan IngeCAD 0.8.0 e IngeTrazo
0.6.4.1. La ventana real se comprueba en Linux con Qt xcb y OpenGL; no se presenta
como certificación de instalación en Windows.

Los objetos físicos comparten geometría para planta, alzado, sección y contrato.
Se preservan UUID, edición CAD, referencias de vistas y Deshacer/Rehacer. Las
14 ayudas solo 2D no se convierten en sólidos. La clase específica de cada tipo
se conserva como intención, pero el IFC de esta entrega usa **proxies explícitos**.
No se ha modificado ningún anfitrión ni se han enviado propuestas a sus autores.

La selección de planta no cambia la planta activa. La esquina posterior izquierda
es el punto de suelo predeterminado; el montaje del cuerpo se guarda aparte.
La renovación se aplica a las nuevas inserciones: no sustituye en masa bloques
que ya existan en el documento.

El amueblado por uso es una ayuda de colocación conservadora. Puede omitir piezas
que un proyectista lograría colocar; no certifica normativa ni accesibilidad.
Las imágenes son esquemáticas de arquitectura, no modelos de fabricación.
