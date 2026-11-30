# Encargo a Codex — R52: baño accesible BIM (imprescindible) + bloques para centros juveniles

**Base:** `arquitectura-bim2d-ingecad` en la última versión integrada (la que incorpora R51; identidad `Urkoh00`). Dirección: Claude, director del proyecto, revisa e integra. Uso: mantenimiento de **Albergues Juveniles, Factorías Jóvenes y Espacios de Creación Joven** de la Junta de Extremadura.

## 0. Principio y reglas (heredadas de R46/R49/R51, obligatorias)
- Cada pieza con **objeto 3D físico** de **una sola definición** (planta, alzado, sección), clase IFC coherente, anclaje en **esquina posterior-izquierda sobre el suelo** (`base=0`, `punto_insercion="superior_izquierda"`) salvo piezas de muro, <=80 vértices por símbolo, editable por ancho/fondo donde sea paramétrica.
- **Sin nombres comerciales. Sin bibliotecas de terceros** en el núcleo. Español. **Nunca `round()`** para identificar puntos/ejes/vértices.
- **Cada pieza con su test**; **batería completa verde** contra IngeTrazo 0.6.4.2. Entrega **ZIP + SHA256SUMS + parches git am + informe**. **Sin PR, sin incidencias, sin push.**
- Clase IFC no admitida aún por el escritor -> pieza vale en 2D con su clase declarada + propuesta de alta upstream (como R47/R48B); el importador degrada a proxy sin romper la exportación.

## 1. PRIORIDAD — Amueblado de baño accesible (IMPRESCINDIBLE)
Base normativa: **CTE DB-SUA**, **Orden VIV/561/2010** y **Decreto 135/2018** de Extremadura (baño accesible con **transferencia 0,80x1,20 m**; giro **D1,50 m**). **Verifica los valores exactos en fuente oficial antes de fijarlos**; los siguientes son de referencia.

Hoy existen solo en 2D: `inodoro_accesible`, `plaza_pmr`, `simbolo_pmr`, `barra_apoyo`, círculos D1,50/D1,20. R52 debe **convertirlos en objetos BIM 3D** y **añadir** los que faltan, conservando los símbolos 2D de comprobación.

- **Inodoro accesible** (IfcSanitaryTerminal/TOILETPAN): asiento ~0,45-0,50 m; transferencia lateral >=0,80x1,20 m como ayuda 2D asociada.
- **Barra de apoyo abatible** y **barra fija** (IfcFurniture/USERDEFINED "GRAB_BAR"): ~0,70-0,75 m de altura, separación ~0,65-0,70 m. Paramétricas (longitud, lado).
- **Lavabo accesible sin pedestal** (WASHHANDBASIN): borde superior <=0,85 m, **hueco inferior libre para rodillas**; grifería de palanca en relieve.
- **Espejo inclinable** (IfcFurniture): borde inferior ~0,90 m, ligera inclinación.
- **Ducha accesible enrasada** (SHOWER): reutiliza la `ducha` de R51 con pendiente a sumidero, >=1,20x0,80; **asiento abatible** 0,40x0,40 a ~0,45-0,50 m; barras de apoyo; sin bordillo.
- **Barra en U / asidero vertical** junto a ducha e inodoro (paramétrico).
- Conservar/afinar **círculo de giro D1,50** (solo 2D) y el **símbolo PMR**.

Objetivo: **amueblar un aseo accesible completo** (auto-amueblado por recinto "aseo accesible") respetando transferencia y giro, en un solo Deshacer.

## 2. Bloques para centros juveniles
Familias nuevas del CATALOGO y del diálogo. 3D físico salvo marca solo 2D. Paramétricas por ancho/fondo donde aplique. Clases IFC a verificar.

### Informática y fabricación digital (IfcFurniture / IfcElectricAppliance)
- Mesa de ordenadores (puesto corrido con separadores), silla de oficina, torre/CPU, monitor (reutilizar `ordenador`/`televisor`).
- **Impresora 3D** de sobremesa y de cerramiento (IfcElectricAppliance/USERDEFINED "3D_PRINTER").
- **Plotter de corte** (IfcElectricAppliance/PLOTTER o USERDEFINED): mesa larga con cabezal.
- Armario/rack de materiales/bobinas.

### Deporte de interior — Skatepark (IfcFurniture/USERDEFINED "SKATE_*", paramétricos)
- Rampa (quarter pipe), rampa doble (mini ramp), fun box, cajón/ledge, grind rail, bank, manual pad, pirámide. Extrusión de perfil; altura y longitud paramétricas.

### Parkour y calistenia de interior (IfcFurniture/USERDEFINED)
- Módulo de parkour (bloques/plataformas), barras de salto, muro de parkour.
- Estructura de calistenia (dominadas, paralelas, espaldera), barra fija, paralelas, anillas.

### Danza y expresión
- **Barra de ballet** mural y de pie (USERDEFINED "BALLET_BARRE", longitud paramétrica).
- **Danza aérea** (USERDEFINED "AERIAL_RIG"): anclaje de techo (constructivo) + aro/telas como símbolo colgante (representación).
- Espejo mural de sala (gran formato, paramétrico).

### Juegos y ocio
- Mesa de ping-pong (plegable), futbolín, mesa de juegos de mesa (modular), sillas apilables.

### Laboratorio de fotografía
- Mesa de revelado/cubetas (húmeda si procede), ampliadora (IfcElectricAppliance), armario opaco/secado.

## 3. Criterios de aceptación
- Baño accesible: 3D con medidas verificadas, amueblado funcional, símbolos de comprobación conservados.
- Bloques juveniles: ligeros, reconocibles, paramétricos donde aplique, con clase IFC declarada (2D si el escritor no admite la clase).
- Cada pieza con test; batería completa verde; ZIP+SHA+git am+informe; sin publicar.
- Informe que distinga 3D de ayudas 2D y señale clases que requieren alta upstream.

## 4. Orden recomendado
1) Baño accesible (prioridad). 2) Informática/fabricación. 3) Deporte. 4) Danza. 5) Juegos. 6) Fotografía. Puede entregarse por fases.
