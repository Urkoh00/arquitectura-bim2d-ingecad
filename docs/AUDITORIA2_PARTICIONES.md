# Segunda auditoría: ayuda de partición virtual en IngeTrazo

La extensión lee la lista `virtual_partitions` que ya escribe `exchange.py`.
Valida sus identidades, nivel, altura y puntos antes de construir la escena.
Cada registro genera un grupo editable de aristas consecutivas, sin caras,
en `ARQ-PARTICIONES-VIRTUALES`. El grupo no tiene `group.ifc`.

`group.ext.arquitectura` conserva `source_id`, `kind="virtual_partition"` y
el registro completo en `record`; también se conserva la lista original en
la definición del modelo de `scene.plugin_data`. El IGZ guarda esas referencias.
El desplazamiento topográfico es el mismo que el de los sólidos.

No se envía IfcVirtualElement al escritor vigente ni se añade un prisma ficticio.
El recinto usa sus caras ya recortadas: el importador no vuelve a calcularlas.
La polilínea es una ayuda editable con las herramientas nativas del modelador;
moverla **no recalcula recintos ni genera cambios de retorno** en esta entrega.
`record` conserva la procedencia de la importación, no sustituye la geometría
que el usuario edite posteriormente.

El punto de extensión `_crear_ayudas_virtuales` concentra la representación:
cuando exista soporte en el escritor, se podrá cambiar esa representación
sin cambiar la lectura del contrato. No se presupone que ese soporte exista.
Sin particiones no se crea capa ni grupo de ayuda.

Las pruebas ejecutan IngeTrazo en proceso aislado, guardan y abren IGZ, comprueban
los vértices del recinto y el id de la ayuda, mueven y deshacen/rehacen el grupo,
y validan con reglas EXPRESS el IFC escrito por la versión oficial vigente.
