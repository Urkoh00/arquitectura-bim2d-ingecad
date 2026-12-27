# Código compartido con IngeTrazo

La prueba `test_imports_al_cargar_prohibidos_sin_importar_el_bundle` recorre por AST cada fuente que copia `scripts/bundle_roundtrip.py`, incluidos los módulos de `geom`. Examina los bloques condicionales y los cuerpos de clase. No ejecuta esos módulos. Un import de PySide6, core, tools o views fuera de un cuerpo de función hace fallar la batería.

La evidencia `evidencias_v14972/imports_diferidos_shared.json` identifica también los imports interiores. La lista incluye más casos que los tres módulos citados en el encargo:

| Módulo y función | Uso | Ruta de IngeTrazo |
| --- | --- | --- |
| `architectural.ensure_arch_layers` | Crear capas mediante órdenes del editor | La extensión regenera contratos y caras, no ejecuta órdenes de creación DXF |
| `biblioteca_termica._elegir_fichero` | Selector de importación del catálogo | El cálculo usa los datos de biblioteca; la selección de un fichero pertenece a BIBLIOTECAHE, que no ofrece la extensión |
| `cabinets.form`, `tabla_armarios` | Fichas y tabla del editor | La extensión usa geometría y propuestas de `roundtrip_model`; su panel propio está en `_arq_edit`, fuera del bundle |
| `particiones_virtuales._ensure_linetype`, `create` | Crear el tipo de línea y la entidad DXF | La extensión lee los límites ya incluidos en el contrato; no crea portadores DXF |
| `perfiles._ajustes`, `filtrar_menu` | Preferencias Qt y menú del editor | Las propuestas geométricas no ensamblan el menú ni consultan preferencias del editor |

La prueba dinámica usa el cargador real `_arq_edit.shared` y vigila los imports emitidos desde `_arquitectura_shared`. Propone y regenera puerta, ventana y armario; si esa ruta intenta cargar uno de los módulos de editor prohibidos, lanza un fallo de prueba. Se mantiene la misma fuente para el editor y la extensión. No se toca `biblioteca_termica.py`, que pertenece a la zona reservada.

Esta comprobación cubre las rutas descritas, no demuestra que cualquier función futura sea pura. La guardia AST impide añadir un import inmediato y la guardia dinámica debe ampliarse cuando la extensión exponga una ruta nueva.
