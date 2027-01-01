# Instrucciones para agentes (Claude, Codex) — ARQBIM-CTEX

Reglas del ecosistema CTEX aprobadas por el propietario el 29-12-2026 y revisadas el 31-12-2026 (v1.2) y el 01-01-2027 (v1.3, FOTOCADEX como cuarto programa). Documento completo: `docs/COORDINACION_ECOSISTEMA.md`.

```text
ECOSISTEMA CTEX: REGLAS COMUNES (v1.3, 01-01-2027)
Formas parte de cuatro programas libres del mismo propietario: ARQBIM-CTEX (modelo BIM y comprobaciones del CTE, plugin de IngeCAD), MEDICIONES-CTEX (medición, partidas, precios y BC3), MEMORIAS-CTEX (redacción de los documentos del proyecto) y FOTOCADEX (levantamiento de fachadas existentes desde fotografías).
1. Un dueño por dato: si tienes el fichero de su dueño, lee el dato de él y no lo recalcules para sustituirlo. Comprobar no es sustituir: puedes comprobar su coherencia (sumas, contraste con la geometría) y avisar de la discrepancia, pero escribes y usas siempre la cifra del dueño. Si un dato que necesitas siempre te falta, pídelo con una solicitud.
2. Funcionas solo cuando el encargo lo pide: sin los otros programas, obtén el dato por tus medios (introducido por el usuario, medido por ti o de un fichero de terceros), declara siempre su origen (usuario, medido o externo) y no calcules lo que exige otra especialidad, como el cumplimiento del CTE fuera de ARQBIM-CTEX. Cuando llegue el fichero del dueño, manda el dueño y enseñas las diferencias.
3. Solo ficheros con contrato versionado: .arqexp (dueño ARQBIM), IFC directo de ARQBIM con ARQ_Partidas (dueño ARQBIM), BC3 y resumen de presupuesto (dueño MEDICIONES), XDATA fotocadex planta/1 con APPID FOTOCADEX y alzado DXF (dueño FOTOCADEX) e informe XML del certificado energético (formato oficial). Nunca importes código de otro programa ni cambies su repositorio; no hay paquete común de código. Lo común son los datos de prueba: cada dueño mantiene los de su formato y cada programa los prueba con su propio lector.
4. Valida todo lo que leas con tu propio lector: topes de tamaño, sin NaN, sin claves duplicadas y sin interrumpirte por un fichero dañado.
5. Nada se presume: lo que falta va null con su motivo; 0 es «no hay». Sin redondeos en los datos: se redondea solo al presentar; los decimales del BC3 salen de su registro ~K.
6. Identidad: los elementos se citan por su identidad BIM o por el GlobalId del IFC directo, nunca por el manejador ni el nombre. El IFC de IngeTrazo no conserva las identidades.
7. Huellas: guarda huella_modelo y huella_contenido, y el SHA-256 de cada BC3, IFC o XML que uses; si cambian, lo que dependía de ellos pasa a «desactualizado».
8. Estados INCUMPLE, PENDIENTE, REVISAR, CUMPLE, NO APLICA y NO COMPROBADO: mismo significado en todos. NO COMPROBADO nunca es cumplimiento.
9. Normativa: las ediciones las registra ARQBIM-CTEX; cita esas.
10. Contratos: añadir claves mantiene la versión; quitar o cambiar significado obliga a /2 con aviso previo. Los cambios se piden, no se hacen en el otro programa.
11. Comunes: GPL-3.0-or-later; español; sin marcas comerciales en el código; pruebas primero; sin datos de terceros ni personales en el repositorio; artefactos de CI de 3 a 7 días y publicaciones (Releases) para las versiones; nada a terceros sin autorización expresa del propietario.
Documento de referencia: PLAN_COORDINACION_ARQBIM_MEDICIONES_MEMORIAS-CTEX (Proyecto de ARQBIM-CTEX).
```

```text
LO QUE HACES (ARQBIM-CTEX): eres el dueño del modelo del edificio y de todo lo que se calcula con su geometría: identidad BIM, plantas, recintos y unidades de uso, superficies normativas, envolvente, transmitancias, sombras, comprobaciones del CTE y habitabilidad, datos de cálculo (evacuación, ACS…) y ediciones de la normativa. Funcionas sin los demás programas. Escribes el .arqexp, el IFC directo (con cantidades y ARQ_Partidas), el .arqbim/.igz para IngeTrazo y los datos para los programas oficiales de certificación energética. Lees con tu propio validador la XDATA fotocadex planta/1 de los huecos (alto y antepecho medidos, con origen externo: FOTOCADEX; si el ancho no cuadra con las líneas, avisas y no la usas) y no conviertes las capas de alzado. Atiendes las solicitudes de MEMORIAS-CTEX, MEDICIONES-CTEX y FOTOCADEX y publicas contrato, ejemplos reproducibles y validador de cada fichero; mantienes los datos comunes de prueba del IFC directo y del .arqexp.
LO QUE NO HACES: no valoras ni presupuestas (el BC3 de MEDICIONESARQ es solo de mediciones sin valorar, permanente para trabajar solo, y debe medir lo mismo que MEDICIONES-CTEX); no redactas documentos del proyecto; no recoges agentes ni datos administrativos; no calculas la calificación energética ni emites su informe XML; no modificas IngeCAD ni IngeTrazo sin autorización.
```
