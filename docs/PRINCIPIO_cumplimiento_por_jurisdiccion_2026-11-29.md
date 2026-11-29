# Principio de diseño — cumplimiento normativo por jurisdicción (no implementar aún)

Fecha: 2026-11-29. Registrado por indicación del propietario como **requisito de futuro**,
no para ejecutar ahora. Afecta a toda la rama normativa del plugin (habitabilidad,
accesibilidad, urbanística y, en parte, CTE/RITE/REBT).

## El problema real
España se organiza en **Comunidades Autónomas, Diputaciones Provinciales, Mancomunidades y
Municipios**. Algunas normas son **estatales y comunes a todos** (CTE, RITE, REBT…), pero
**muchas leyes y reglamentos cambian por autonomía, por mancomunidad y por municipio**. En la
práctica, **pasar de una autonomía a otra es como trabajar en otro país**. Por eso el
cumplimiento de **accesibilidad, habitabilidad y otras** debe establecerse **bajo una
normativa específica**, no de forma universal.

Lo más cambiante y difícil es la **normativa urbanística** (CYPE intentó unificarla y es casi
imposible: cambia cada semana). Ejemplo concreto del propietario: en **Castilla-La Mancha** hay
fábricas de **nichos prefabricados** baratos que **no se pueden instalar en Extremadura**
porque no cumplen las **dimensiones mínimas** de la normativa extremeña; cumplen la suya. El
mismo producto es legal en una jurisdicción e ilegal en la vecina.

Además, el propietario espera que el plugin **pueda usarlo también técnicos de otros países**.

## Qué implica para el diseño (principio)
1. **Toda comprobación normativa lleva su jurisdicción explícita.** Un veredicto nunca es
   «CUMPLE» a secas, sino «CUMPLE según \<marco normativo\> de \<jurisdicción\>». Sin jurisdicción
   fijada, el resultado es **PENDIENTE** y avisa (como ya hace R36b/R47 con la zona y el
   objetivo solar: no se supone, se exige declararlo).
2. **Jerarquía de jurisdicción seleccionable**: país → autonomía → provincia/mancomunidad →
   municipio. Lo estatal común (CTE, RITE, REBT) se aplica a todos; lo autonómico/local
   **sobrescribe o añade** según el nivel. La comprobación resuelve de lo más específico a lo
   general.
3. **Las reglas son datos, no código.** Los umbrales (superficies útiles mínimas, altura libre,
   círculos inscribibles, dimensiones de nichos, retranqueos urbanísticos, ocupación,
   edificabilidad…) viven en **catálogos versionados por jurisdicción** (como ya hacemos con el
   catálogo de muros o las tablas CTE), con su **fecha de vigencia** y su **fuente oficial**.
   Añadir Extremadura, Castilla-La Mancha u **otro país** es añadir un catálogo, no reprogramar.
4. **Honestidad y alcance** (coherente con R47): el plugin **ayuda a comprobar**, no certifica;
   y cada ficha dice **bajo qué norma y versión** se ha comprobado. La urbanística, por su
   volatilidad, se marca claramente como **orientativa y fechada**.
5. **Internacionalización**: la misma arquitectura (reglas como datos + jurisdicción explícita)
   permite marcos de otros países sin tocar el motor; los textos y unidades, parametrizables.

## Estado actual del plugin (punto de partida)
Ya existen catálogos y comprobaciones **de Extremadura/estatales**: `NORMATIVA_Extremadura_
habitabilidad_accesibilidad`, Decreto 10/2019, DB-SUA/SI/HS/HE/SE, RITE/REBT, y la validación
de habitabilidad de `integrity.py`/recintos. **Hoy están efectivamente ligadas a una
jurisdicción (Extremadura + estatal) sin declararlo como tal.** El trabajo futuro es
**parametrizar** esa jurisdicción y permitir seleccionar/añadir otras, empezando por rotular en
cada ficha la jurisdicción con la que se comprueba.

## No hacer ahora
No se implementa en esta fase. Se registra para que, cuando se aborde la rama normativa
ampliada (hoja de ruta CTE R48+ y urbanística), se haga **desde el principio** con la
jurisdicción como eje, y no haya que reconstruir las comprobaciones. Encargos afectados en el
futuro: habitabilidad/accesibilidad por recinto, urbanística, y la validación alineada que
piden las órdenes a Grok (plantagen P9) y Google AI Studio (Croquis2D), que deben **declarar su
jurisdicción**.
