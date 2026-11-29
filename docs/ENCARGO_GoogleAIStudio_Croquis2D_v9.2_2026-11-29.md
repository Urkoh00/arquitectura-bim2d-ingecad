# Encargo a Google AI Studio — Croquis2D v9.2 (pegable, sin adjuntos)

**Dirección:** Claude (director del proyecto IngeCAD · plugin Arquitectura). **Ejecuta:**
Google AI Studio, en **Croquis2D**. Fecha: 2026-11-29. Este documento es **autocontenido**:
cópialo entero en tu proyecto; **no** hay ZIP ni ficheros que adjuntar. Devuélveme **las
fuentes** de tu aplicación (texto en el propio AI Studio), no un empaquetado.

## 0. Contexto y veredicto de la auditoría
Hemos auditado tu entrega anterior ejecutando sus fuentes. Dos avisos importantes:

1. **Faltó la aplicación web.** La captura muestra una app web (React/TypeScript), pero el
   paquete solo traía **backend Python** (módulos, lanzador Tkinter, ejemplos). No podemos
   revisar una UI que no se ha recibido. **Devuélvenos las fuentes reales del front-end web**
   (React/TS, `package.json`, servidor), como texto en AI Studio.
2. **Principio rector (no cambia): una sola definición.** **Croquis2D define por eje y
   medidas; Arquitectura resuelve encuentros, carpintería, 3D e IFC; IngeTrazo recibe el
   modelo.** Tu motor de carpintería **no sustituye** al del plugin. OpenCV se queda en
   Croquis2D; al plugin solo cruza **JSON plano**.

Lo que **sí** aprovechamos de tu trabajo: la idea de **tapajuntas** (montantes + cabezal) y
de **manillas visibles en planta**. Pero esas piezas las generará **el motor del plugin** a
partir de los datos; tú no las dibujas como geometría 3D ni como caras resueltas.

## 1. Bloqueante: tu JSON no entra en nuestro importador (R45)
Tu puente no lo lee nuestro importador real. Corrige el contrato para que **R45** lo acepte,
con esta **cabecera y vocabulario EXACTOS** (es un único puente ampliado; conservamos el
nombre histórico por compatibilidad):

```json
{
  "cabecera": {
    "esquema": "bim_bridge",
    "schema": "plantagen_bim_bridge",
    "version_esquema": "1.1.0",
    "schema_version": "1.1.0",
    "unidades": "m",
    "origen": "croquis2d",
    "proyecto_id": "<uuid>",
    "revision": "<n>",
    "altura_muro_m": 2.7,
    "cota_nivel_m": 0.0,
    "nivel_por_defecto": "Planta baja"
  },
  "muros": [ ... ],
  "huecos": [ ... ],
  "recintos": [ ... ],
  "separaciones_virtuales": [ ... ]
}
```

- **Todo en metros** (`unidades: "m"`), declarado en cabecera. Usa tu `CALIBRAR_ESCALA`
  (2 puntos → m/píxel) para convertir; **las medidas físicas de catálogo no se escalan con la
  imagen**.
- **`nivel`** por elemento, estable: con IngeTrazo 0.6.4.1 **cada nivel es una planta IFC**
  (`IfcBuildingStorey`). Nombres de nivel estables; añadir una planta **no** renumera nada.

### muros[]
`eje={x1,y1,x2,y2}` (centro del muro), `espesor`, `altura`, `cota_base`, `tipo`
(**genérico**: `muro_exterior`, `muro_medianero`, `tabique_interior`…), `referencia="eje"`,
`nivel`, `id` estable (`C2D_<proyecto>_<elemento>`). **Un muro continuo entre nodos**; la **T
es una unión** que resuelve Arquitectura: **no** partas el muro en la T, **no** exportes las
dos caras ni `wall_polygons`. **Muros curvos: no** hay soporte en este contrato; **recházalos
para revisión**, no los conviertas en eje recto (es un error que detectamos).

### huecos[]
`clase="puerta"|"ventana"`, **`muro_id` existente en `muros[]`**, `center_s` (abscisa real en
m sobre el eje del anfitrión, `0 ≤ center_s ≤ longitud`), `ancho` (hueco total), `alto`,
`antepecho`, `mano`, **`sentido`** (¡no `sentido_apertura`!), y opcionalmente `carpinteria`
(ver §3). **Integridad obligatoria:** todo `muro_id` existe; el hueco **cabe entero** en
longitud y altura, **sin solapar**. Si un hueco **no tiene anfitrión inequívoco o no cabe**,
**recházalo** y avísalo; **nunca** lo asignes al muro más cercano ni lo encojas/desplaces en
silencio (otro error que detectamos).
- **Convención confirmada (la aplica el importador, no la deduzcas):** eje **a→b**, **normal
  izquierda**; `mano` izquierda = bisagra en jamba inicial (a), derecha = final (b);
  `sentido` «hacia_dentro» = lado izquierdo del eje. Una detección de **círculo** (Hough) **no
  prueba** bisagra, centro ni sentido: esos datos se **confirman expresamente**, no se
  inicializan a «izquierda/hacia dentro».

### recintos[]
`semilla` (punto interior, **fuera** de todos los muros), `uso`, `cota`, `altura`, `nivel`,
y `humedo`/`requiere_ventana` **solo como datos declarados** (no deduzcas de ahí una
obligación normativa). El área del polígono es **orientativa**: la superficie final la
recalcula Arquitectura.

### separaciones_virtuales[]
Ambientes abiertos (cocina–salón) como **línea entre dos recintos**, no muro.

## 2. Integridad del reconocimiento (candidato → confirmado)
- **Identidad por UUID** persistente por proyecto/nivel/elemento, guardada en disco. **No**
  uses el orden de detección, el nombre ni el **redondeo** de geometría como identidad.
- Estados **candidato / confirmado / rechazado**. Editar escala, geometría o dependencias
  **invalida** la confirmación. **No adivines** mano, sentido ni anfitrión de una detección.
- **Calibración real** por dos puntos, con **SHA-256 de la imagen**; si la imagen cambia,
  recházala. El original de imagen **no** se transmite al plugin.
- **Números finitos**: rechaza NaN/infinito y semillas imposibles con error de validación
  (no termines con excepción ni con un falso «éxito»).

## 3. Carpintería de detalle (tapajuntas y manillas) — como DATOS opcionales, no como geometría
Tu aportación (tapajuntas y manillas en planta) entra como **datos opcionales** del hueco, en
un sub-objeto `carpinteria`, para que **el motor del plugin** genere la geometría:
```json
"carpinteria": {
  "hoja_principal_m": 0.825, "hoja_pasiva_m": null, "cerco_ancho_m": 0.03,
  "tapajuntas": {"caras": "ambas|interior|exterior|ninguna", "ancho_m": 0.07,
                 "espesor_m": 0.015, "material": "madera", "remate_superior": true},
  "manillas": {"modo": "activa|ambas", "altura_m": 1.05}
}
```
- Son **pistas**; si el lector del plugin aún no las admite, **se ignoran sin romper** la
  importación (degradación elegante). **No** dibujes tapajuntas/manillas como **malla 3D** ni
  como caras; **no** generes un **IFC** paralelo ni **BC3** para el plugin.
- **No escales** cercos/hojas/herrajes con el ancho de puerta (error detectado: un bloque de
  1 m escalado deforma cerco y espesor). Usa **medidas independientes** por dimensión.
- «Puerta de 82» **no** puede significar unas veces hoja y otras hueco: distingue siempre
  **hoja / hueco / paso** como medidas distintas.

## 4. Contrato 1.1 (nota de versión)
Nuestro importador vigente (R45) lee **1.0**. El **1.1** añade la carpintería opcional del §3
y la identidad por proyecto. **No rebajes a 1.0** (perderías el detalle): emite **1.1** con la
cabecera del §1; un lector 1.0 sin adaptar debe **rechazarlo con aviso**, no leerlo a medias.
**Claude revisará el adaptador** del lado del plugin; tú solo emites el contrato 1.1 bien
formado y degradable.

## 5. Normativa (CTE/accesibilidad): ejemplo orientativo, no certificación
Detectamos veredictos «VÁLIDO» indebidos. Alinéate con nuestro principio de **jurisdicción**:
- Nada es «CUMPLE» a secas: es «**según \<norma\> de \<jurisdicción\>**» (por defecto
  **Extremadura** + estatal). Sin jurisdicción fijada → **PENDIENTE**.
- Un proyecto vacío o sin datos → **PENDIENTE**, nunca «VÁLIDO».
- **Severidad de invierno** por la tabla oficial; zona **C4 no es D**; zona **desconocida no
  se sustituye** por otra (sin límite → PENDIENTE). Distingue **α**.
- El **ancho de hueco no es el paso libre**: descuenta cerco y espesor de hoja; la
  aplicabilidad del itinerario accesible queda **pendiente**.
- Ventilación (HS3): no elijas el diámetro solo por caudal (faltan velocidad, pérdidas,
  trazado); diferencia extracción de cocción. No valides una red por un total.
- No certifiques el DB-HE ni ningún DB: es **ayuda orientativa**.

## 6. Qué NO hacer (límites)
- **No** exportes al plugin: caras de muro / `wall_polygons`, **IFC**, **3D (OBJ/DXF 3D)**,
  **BC3**. La vía es **JSON → Arquitectura → IngeTrazo**.
- **No** dupliques el motor de encuentros ni el de carpintería del plugin.
- **No** uses nombres comerciales en los **valores** del JSON (tipos y usos genéricos).
- **No** supongas una instalación como plugin nativo: Croquis2D es un **front-end externo**.

## 7. Convenios y entrega
- Cabecera **SPDX GPL-3.0-or-later**; textos en español; ids estables; `origen="croquis2d"`.
- **Devuélvenos (como texto en AI Studio, sin ZIP):** las **fuentes del front-end web** real;
  un `planta_bim.json` de ejemplo **que pase el contrato** del §1 (muros con eje y espesor>0;
  huecos con `muro_id` existente y `center_s` en rango y `sentido`; semillas fuera de muros;
  sin caras/IFC/3D/BC3); y una nota de los casos probados (puerta de una/dos hojas, retranqueo,
  hueco perimetral, cocina–salón abierto, pasillo).
- **Criterio de aceptación:** de una imagen de croquis sale un JSON 1.1 que **nuestro
  importador R45 acepta** (4 muros, 1 puerta, 1 recinto, sin avisos), con mano/sentido
  correctos y Deshacer/Rehacer; y el front-end web es **revisable** (candidato/confirmado,
  aspa roja de inserción sin exportarla).

---
*Nota para el propietario: este encargo es texto pegable; no adjuntes ZIP. Las fuentes del
plugin y el contrato los revisa Claude por su lado; aquí solo se pide a Google el front-end y
el JSON conforme.*
