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
Desde el cierre de la auditoría 3, mover el límite con las herramientas nativas
recalcula los recintos asociativos y sus cantidades mediante el mismo motor
del editor. Deshacer/Rehacer actualiza también esos derivados, sin añadir un
paso al historial. El IGZ conserva la geometría, los identificadores y el
contrato actualizado. Véase [AUDITORIA3_CIERRE.md](AUDITORIA3_CIERRE.md).
Las caras originales solo se mantienen si el límite editado no puede resolver
recintos válidos; en ese caso se muestra un aviso explícito de actualización pendiente.
El retorno de geometría virtual mediante `.arqcambios` sigue fuera de este alcance.

El punto de extensión `_crear_ayudas_virtuales` concentra la representación:
cuando exista soporte en el escritor, se podrá cambiar esa representación
sin cambiar la lectura del contrato. No se presupone que ese soporte exista.
Sin particiones no se crea capa ni grupo de ayuda.

Las pruebas ejecutan IngeTrazo en proceso aislado, guardan y abren IGZ, comprueban
los vértices del recinto y el id de la ayuda, mueven y deshacen/rehacen el grupo,
y validan con reglas EXPRESS el IFC escrito por la versión oficial vigente.
