# Estudio — ARQUITECTURA_BIM_CTE_UNIFICADO 2.8 (LISP): correcciones, mejoras y qué reutilizar

Fecha: 2026-11-28 (estudio de director). Programa del propietario (portable bajo GPL;
sin nombres comerciales en nuestro plugin). Base: el estudio del ArqLISP del 27-11
(`ESTUDIO_ArqLISP_CTE_util_para_el_plugin`), que ya fijó el plan R38–R41.

## 0. Alcance del estudio (honesto)
El fichero tiene **24.057 líneas y 658 `defun`**. **No** es proporcionado auditarlo
entero línea a línea aquí. He hecho una **revisión dirigida**: estructura, configuración
CTE, el bloque de **carpintería DB-HE 1**, el patrón de fallo que ya conocíamos de otros
LISP, y las novedades 2.8. Para un módulo concreto puedo hacer auditoría a fondo si se
pide.

## 1. Estado / correcciones
- **No aparece** el patrón de fallo que sí tenía el LISP de cubiertas (`(list ("...")`
  evaluando sublistas sin `quote`). En lo muestreado, el unificado 2.8 está limpio de ese
  defecto.
- El programa **se autovalida** (`VALIFC`/`IFCCHECK`, re-auditoría anti-falsos de v2.6) y
  la configuración CTE es coherente (`U_HUECO_LIM=2,10`, `CLASE_AIRE=3`, control solar
  `q_sol ≤ q_lim`). No detecto correcciones urgentes en lo revisado.
- **Recomendación:** si quieres una auditoría formal, señala el módulo (p. ej. el nuevo
  exportador IFC 2ndLevel) y lo reviso a fondo; una auditoría total de 24k líneas no aporta
  en proporción a su coste.

## 2. Novedad 2.8 — hallazgo estratégico (NO para nuestro plugin directamente)
La 2.8 añade **IFC4 de 2º nivel**: `IfcRelSpaceBoundary2ndLevel` (conecta cada `IfcSpace`
con los elementos que lo delimitan), validación **buildingSMART IDS v1.0** (.ids con reglas
CTE) y reporte **BCF v2.1** (.bcfzip con cámaras 3D y GUIDs). Esto es justo lo que pide el
encargo del proyecto: «IFC válido e interoperable, con relaciones».

**Pero en nuestra arquitectura el IFC lo escribe IngeTrazo, no el plugin.** Por tanto:
- **No** portamos el escritor IFC del LISP a nuestro plugin (duplicaría IngeTrazo y rompería
  «una sola definición»).
- Lo que sí nos toca: **(a)** que nuestro plugin **aporte el dato de adyacencia espacio↔
  elemento** (qué muros/forjados delimitan cada recinto) para que el escritor pueda emitir
  los *space boundaries* de 2º nivel; **(b)** verificar si **IngeTrazo 0.6.3.3** ya emite
  `IfcRelSpaceBoundary2ndLevel` (encaja con la verificación pendiente de 0.6.3.3 — ver
  `ESTADO_IngeTrazo_0.6.3.3`). Si no, es una **propuesta upstream a IngeTrazo**, no un
  encargo de plugin.
- **IDS/BCF**: idea potente para el futuro (validar el IFC contra una especificación y
  reportar incidencias), pero pertenece al lado del IFC/IngeTrazo, no al plugin 2D.

## 3. Qué reutilizar AHORA en el plugin (extracción)
El bloque **más directo y plugin-side** sigue siendo el que ya identifiqué el 27-11:
**carpintería DB-HE 1 (huecos)**. En el LISP está maduro: `U_HUECO_LIM`, `CLASE_AIRE`,
control solar de verano (`q_sol`/`g_lim`), U y cerco por hueco, con ficha técnica por
carpintería. Reutiliza directamente la fila `hueco` de nuestra `higrotermia.py` (R36) y
cierra la envolvente (muro + hueco) en DB-HE 1. **→ Encargo R47 a Codex** (documento
aparte, perfil `termico`, post-1.0).

Los demás bloques del plan (puentes térmicos DA DB-HE/2 → R48; habitabilidad Decreto
10/2019 + DB-SUA 9 → R49; exportación BC3 → R50) siguen válidos como hoja de ruta CTE, por
ese orden, tras R47.

## 4. Cautelas
- Todo es código del propietario, portable; se adapta a Python/IngeCAD **sin arrastrar
  nombres de producto**.
- Los valores (`U_H,lim`, `g_lim`, clase de aire, retranqueo) dependen de la **zona
  climática**, que el plugin ya fija con `BIBLIOTECAHE zona` (R36b); R47 debe ampliar esa
  configuración de proyecto (zona de verano, uso) donde haga falta.
- **Sin `round()`** para identidad; redondeo solo en cantidades/fichas. Sin terceros.
