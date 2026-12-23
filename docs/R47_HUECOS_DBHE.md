# R47 — Huecos de la envolvente térmica

> **Anexo histórico** (nota de la v1.49.71-dev). Las huellas de PDF y el estado del código que cita son los de su fecha; desde entonces se publicaron otras copias de los documentos y `perfiles.PUBLICADOS` publica todos los perfiles. Las huellas vigentes, cotejadas con `scripts/comprobar_fuentes.py`, están en `arquitectura_ingecad/normativa_fuentes.py`.

Propuesta para revisión de Claude, 29-11-2026. Base aportada: **v1.48.45-dev**.
Solo se ofrece en **Modelo Térmico**; `perfiles.PUBLICADOS` sigue siendo
`("planos",)`. No modifica los anfitriones ni incorpora código del LISP.

## Criterio comprobado en fuentes oficiales

Fuentes consultadas el 29-11-2026:

- [DB-HE vigente, edición de junio de 2022](https://www.codigotecnico.org/pdf/Documentos/HE/DBHE.pdf):
  HE1, tablas 3.1.1.a y 3.1.3.a. Uh del conjunto: 3,20 / 2,70 / 2,30 /
  2,10 / 1,80 / 1,80 W/m²K, para α/A/B/C/D/E. En puertas con fracción
  semitransparente ≤50 %, el límite es 5,70. La clase mínima de aire es
  **2 en α/A/B y 3 en C/D/E**, incluyendo el cajón cuando existe.
- El control solar reglamentario es **qsol,jul del edificio**: 2 kWh/m²·mes
  en residencial privado y 4 en otros usos (tabla 3.1.2). **No hay un g=0,40
  universal por severidad 4**, ni una clase 4 general obligatoria.
- [DA DB-HE/1, enero de 2020](https://www.codigotecnico.org/pdf/Documentos/HE/DA_DB-HE-1_Calculo_de_parametros_caracteristicos_de_la_envolvente.pdf):
  figura 8 y tablas 16–17 para orientación, voladizos y retranqueos. Es un
  documento de apoyo, sin rango reglamentario.

Huellas de los PDF consultados, para repetir el contraste:

```text
DBHE.pdf  7f890bd495552e979f83f72c5f5c7b642e745911a8e343a7b5b73023ce0e1f05
DA_HE1.pdf  2f49d884d3b508ef4a506ac9a99454212b0198ffb1a11125b6495ed76cf98ada
```

Se corrigen así dos supuestos del encargo inicial. El aprendizaje del LISP
se aplica a la gestión de datos desconocidos, a la separación de resultados
y a la trazabilidad; sus constantes no se adoptan como fuente normativa.
Tampoco se usa su aproximación térmica como prestación de un producto.

## Uso

1. En `PARAMETROSARQ`, General, fije zona de invierno, severidad de verano
   y, si desea comparar el control solar por hueco, un **objetivo g del proyecto**.
   También puede escribir `BIBLIOTECAHE zona C` y
   `BIBLIOTECAHE verano 4 0.40`. `sin_fijar` permite retirar el dato:
   `BIBLIOTECAHE verano sin_fijar sin_fijar`.
2. Abra la ficha habitual de carpintería. La pestaña **DB-HE 1** pide confirmar
   si pertenece a la envolvente. No se deduce de un nombre de material, del
   lado de apertura ni de que el muro se llame fachada.
3. Declare **Uh del conjunto**, clase de aire y g. Uh incluye marco, vidrio y
   cajón si existe; no se sustituye por Ug ni por una media que omita el borde.
   En puertas declare además la fracción semitransparente, entre 0 y 1.
   Los tipos de carpintería del dibujo pueden proporcionar estas prestaciones.
4. Elija el obstáculo y, cuando proceda, la protección móvil. Para lamas,
   contraventanas, persianas u otras protecciones móviles se requiere el
   **g conjunto vidrio + protección activa** y su referencia. La mera presencia
   del dispositivo no le asigna un g. Las lamas fijas y las combinaciones de
   obstáculos se introducen como Fsh conjunto justificado.
5. Exporte con `BIBLIOTECAHE envolvente /ruta/escrita/envolvente.csv`.
   Se conserva la ruta completa, incluidos espacios; no se abre un selector.
   El comando informa del destino.

Las variantes `-CARPINTERIA`, `-PUERTAARQ`, `-VENTANAARQ`,
`-PROPIEDADESARQ` y `-PARAMETROSARQ` usan los mismos datos y validaciones.
En las preguntas numéricas opcionales, Enter conserva el valor y
`sin_fijar` lo retira. No se abren cuadros de diálogo.

## Sombra y alcance del resultado

- **Retranqueo**: usa la cara exterior resuelta por la geometría del edificio,
  sus patios y espacios exteriores, o la anulación `cara_exterior` del muro.
  La dirección del norte procede del dibujo. R se mide hasta el centro del
  vidrio modelado; en correderas se toma el vidrio menos protegido. Invertir
  el eje y conservar la disposición física conserva el resultado.
- El lado `side` sigue siendo relativo al eje del muro: nunca se equipara
  automáticamente con el exterior físico. Si este no se resuelve, se avisa.
- **Voladizo**: se declaran L y D según la figura de la tabla 16. L se mide
  desde el centro del vidrio. No se reconoce automáticamente un voladizo
  ajeno al hueco ni se suman beneficios de sombras sin justificar.
- Fuera de los intervalos tabulados se conserva Fsh=1, sin extrapolar ni
  conceder un beneficio no demostrado. En orientaciones sin tabla se usa
  también 1. Para muros/carpinterías curvos se requiere Fsh justificado.
- El indicador local compara **g efectivo del vidrio = Fsh × g declarado**
  con el objetivo del proyecto. Muestra **CUMPLE OBJETIVO** o
  **INCUMPLE OBJETIVO**, nunca una certificación solar del edificio.
- R47 **no calcula qsol,jul global**: faltarían irradiación de julio por zona,
  inclinación y orientación, áreas y fracción de marco de todos los huecos,
  superficie útil acondicionada y delimitación completa de la envolvente.
  La severidad de verano por sí sola no proporciona estos datos.
- No aplica automáticamente la excepción de escaparates comerciales ni las
  alternativas de justificación para reformas. Requieren una justificación
  específica. Las verificaciones parciales no certifican el DB-HE completo.

## Persistencia y perfiles

Los campos `he_*` se guardan en el mismo registro ARQ que la carpintería;
se admiten en el catálogo y en el intercambio editable existente. Los
desconocidos numéricos se guardan como `null`; clase de aire 0 significa
«sin declarar». Un 0 de g o de fracción de vidrio sí es un valor declarado.

`general.severidad_verano` y `general.g_objetivo` se guardan en
`ARQUITECTURA_PARAMETROS`, junto a la zona de invierno. Los cambios usan
las órdenes existentes, con Deshacer/Rehacer y persistencia DXF.
El perfil Planos 2D oculta los controles térmicos y conserva sus valores.
No cambia la geometría, identidades, cantidades ni `PUBLICADOS`.

La tabla `higrotermia.u_lim` ahora contiene las filas de hueco y puerta opaca;
rechaza elementos o zonas desconocidos. `higrotermia.comprobar` tampoco
sustituye una zona incorrecta por C. Sus valores por defecto explícitos se
conservan para las llamadas anteriores; R47 siempre aporta la zona del dibujo.

## CSV

En la base no había un CSV de comprobación térmica de la envolvente. Se
añade a `BIBLIOTECAHE`, reutilizando `higrotermia`, la lectura geométrica
actual y el escritor atómico existente. Incluye muros, cubiertas y huecos,
incluso los pendientes o no aplicables, con identidad y motivo.

Se muestran U y límite, clase y mínimo, g efectivo y objetivo, Fsh,
orientación, retranqueo, referencia y alcance. La U de los opacos reutiliza
las capas y biblioteca existentes. Si faltan biblioteca, capas o materiales,
aparece **PENDIENTE**. Los registros incoherentes se rechazan antes de
sustituir el fichero anterior. Exportar no modifica el modelo.

## Organización del código

- `he_huecos.py`: datos declarados, validación y cálculo por hueco; tablas
  oficiales de sombra y resumen común. Se empaqueta con el código compartido
  para validar/conservar los datos en el intercambio editable.
- `he_envolvente.py`: adapta geometría real, cara exterior y norte; genera
  las filas y escribe el CSV con el motor anterior.
- `he_fichas.py`: construye el panel dentro de la ficha existente y define
  los campos equivalentes de texto y proyecto. No abre otra ventana.
- `openings.py` y `architectural_v10.py`: whitelist y conservación de valores,
  incluido retirar una prestación con `null` durante una edición.
- `parameters_arq`, `bim_dialogs` y variantes: integran la persistencia y los
  controles en los mecanismos existentes, consultando el perfil para ofrecerlos.

No se incorporan comprobaciones de puentes térmicos, habitabilidad, BC3,
IFC ni una calculadora energética global; corresponden a otros encargos.
