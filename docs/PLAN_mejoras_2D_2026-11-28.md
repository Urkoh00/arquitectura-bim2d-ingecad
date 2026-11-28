# Mejoras de la Fase 2D (encargos del propietario, 28-11-2026)

Cinco mejoras de usabilidad/corrección del perfil **Planos 2D**, para la primera
versión pública. Se abordan **después** de integrar R46 (para no chocar con sus
parches). Dirección: Claude. Reparto propuesto entre Claude y Codex.

## M-1 · El Norte debe expresarse en grados
- **Qué:** el norte del proyecto (`PARAMETROSARQ`) debe fijarse/mostrarse **en grados**
  (no solo por dirección gráfica).
- **Lectura:** cambio acotado en la configuración de proyecto y en lo que lee la
  orientación (afecta a alzados/soleamiento). **Pequeño.** → Claude.

## M-2 · Rastreo en muros para cerrar un muro
- **Qué:** el rastreo (referencia a objetos) sobre muros **no reconoce bien** el extremo
  al **cerrar un muro**; es el uso principal.
- **Lectura:** integración del snap/osnap con los extremos del eje del muro en la
  entrada de puntos de la herramienta de muro. **Medio.** → Claude (toca el núcleo de
  entrada de puntos).

## M-3 · Rejillas (ejes): editar una cota para cambiar la separación, eligiendo el lado
- **Qué:** poder **seleccionar una cota** de la rejilla y **modificarla** para aumentar o
  disminuir la separación, **eligiendo a qué lado** afecta el incremento/decremento.
- **Lectura:** edición paramétrica de la rejilla (`EJES`/`PILARESENEJES`), con reglas de
  propagación por lado. **Medio.** → Codex (candidato), con diseño de Claude.

## M-4 · Borrar la rejilla completa de una vez
- **Qué:** borrar **toda** la rejilla sin designar elemento a elemento. Propuesta del
  propietario: **borrar los elementos de la capa asignada**.
- **Lectura:** una orden que borre por **capa/grupo de la rejilla**, en un solo Deshacer.
  **Pequeño-medio.** → Claude.

## M-5 · Cubierta: acepta solo polilínea y confunde muro con polilínea; además el diálogo
- **Bug de designación:** `CUBIERTAARQ` pide una **polilínea** y **no acepta designar los
  muros exteriores**; si se dibuja la polilínea sobre la **cara exterior** de los muros,
  **falla porque elige el muro** en vez de la polilínea. → corrección de la designación
  (preferir/filtrar la polilínea, o permitir designar el contorno exterior de los muros).
  **Correctness. Prioridad alta.** → Claude.
- **Diálogo:** reestructurar el cuadro de diálogo (es difícil de entender), **con una
  figura aclaratoria**; por defecto **misma pendiente en todos los faldones** (no
  desplegar todas las aristas salvo que se pida). **Confrontar con el DCL del LISP de
  cubierta** y mejorarlo. **Pieza mayor de UX.** → estudio de Claude (DCL del LISP) →
  encargo a Codex.

## Orden propuesto
1. R46 integrado primero.
2. Correcciones/rápidas: **M-5 bug de designación**, **M-1 norte en grados**, **M-4 borrar
   rejilla por capa**.
3. Medias: **M-2 rastreo al cerrar muro**, **M-3 edición de cota de rejilla por lado**.
4. Mayor: **M-5 diálogo de cubierta** (estudio del DCL del LISP → encargo).

Cada cambio con su test que falla primero; identidad `Urkoh00`; sin `round()` para
identidad; sin nombres comerciales; batería verde. Todo del perfil `planos`.
