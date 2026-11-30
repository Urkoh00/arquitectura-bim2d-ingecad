# Pruebas y límites de la entrega R49

30-11-2026. Código funcional congelado en `2e928b5`. Los commits posteriores
actualizan documentación y el recorrido de captura; no cambian `arquitectura/`.
Base aportada v1.48.47-dev (`22e079d`, instantánea local del ZIP identificado).

## Resultados finales

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Batería general, perfil térmico | 3251 correctas, 4 omitidas, 0 fallos; 612,94 s | `54_bateria_definitiva.txt` |
| Mobiliario R46/R49 y puerta fusionada | 303 correctas, 0 fallos; 25,26 s | `58_focalizadas_definitivas.txt` |
| Ventana real, perfil planos | Qt xcb, OpenGL válido; BLOQUE y -BLOQUE; 0 excepciones; auditoría DXF sin errores | `55_ventana_definitiva.txt` y capturas |
| DXF → contrato → IngeTrazo → IGZ → IFC | 91 símbolos, 77 objetos/proxies, 14 ayudas excluidas; IGZ releído; 0 errores EXPRESS | `56_cadena_definitiva.txt` y `modelo/RESULTADO.json` |
| Volumen tras intercambio | Error máximo 6,762587165809464 × 10⁻⁶ m³ | Caso sintético completo, no exactitud universal del escritor |
| Catálogo inicial | 2168 vértices de planta; máximo 70 por símbolo; límite aceptado 80 | `57_laminas_definitivas.txt` y `CATALOGO.json` |
| Sólidos iniciales | 3420 caras entre los 77 objetos; máximo 168 en una pieza | Modelo sintético incluido |
| Aplicación de parches sobre la base | 12 parches aplicados; árbol idéntico e identidad privada | `59_aplicacion_parches.json` |

Se prueba solo IngeCAD 0.8.0 e IngeTrazo 0.6.4.1. Python, bibliotecas y commits de
los anfitriones constan en `ENTORNO.json`. El escritor IFC es el oficial de
IngeTrazo; no se ha modificado. La extensión propia sí adapta su capa de mobiliario.

## Qué cubren las pruebas

- Cada una de las 64 piezas nuevas: medidas, geometría, alto o ayuda 2D, clase
  declarada, presupuesto de planta, inserción, capa y Deshacer/Rehacer.
- Las 91 definiciones: esquema gráfico común, cuatro esquinas de suelo, aspa
  solo en interfaz, parametrización, persistencia DXF, identidad y edición CAD.
- Plantas: selección por ficha y texto, montaje independiente del punto base,
  cambio de planta y de elevación, ESCALA y su volumen, Deshacer/Rehacer.
- Frentes: puertas y tiradores físicos en módulos bajos/altos, columna e isla;
  mismo origen geométrico para planta, modelo y vistas; herrajes al escalar.
- Geometría 3D: 77 sólidos cerrados; volumen de su unión sin contar dos veces
  los encuentros; cantidades y caras coherentes; las 14 ayudas no dan sólidos.
- Vistas nativas ALZADOARQ/SECCIONARQ: generación con mobiliario, dependencias y
  detección de su movimiento, con restauración al deshacer y rehacer.
- Autoamueblado: usos, contención e islas, pilares, mobiliario existente y cajas
  conservadoras de los barridos reales; omisiones y rollback de creación fallida.
- Carpintería: geometría original de v1.48.47 conservada, tapajuntas por ambas
  caras y reflexión exacta de la manilla exterior en doce orientaciones. La
  referencia de la manilla interior aceptada permanece igual.
- Los tres perfiles producen el mismo modelo: únicamente cambia la oferta de
  funciones en la interfaz.

Dos regresiones de la revisión visual tienen reproducción negativa incluida:
`47_tirador_oculto_reproduccion.txt` (el panel tapaba la manilla de un módulo alto)
y `52_huella_L_rojo.txt` (una pata del sofá caía en su entrante). Cada corrección
lleva su prueba y commit. No se presenta una prueba roja como estado final.

## Reproducir

Usar las fuentes de los anfitriones indicados y dependencias de desarrollo.
Las rutas son ejemplos locales del entorno de ensayo, no requisitos del plugin.

```sh
export INGECAD_SRC=/ruta/ingecad
export INGETRAZO_SRC=/ruta/ingetrazo
export ARQ_PERFIL=termico
export QT_QPA_PLATFORM=offscreen
python -m pytest -q
python scripts/verificar_modelo_r49.py /tmp/modelo_r49
python scripts/laminas_r49.py /tmp/laminas_r49
```

Para la ventana real, usar un display X con OpenGL disponible (no `offscreen`):

```sh
ARQ_PERFIL=planos QT_QPA_PLATFORM=xcb DISPLAY=:115 LIBGL_ALWAYS_SOFTWARE=1 \
  python tests/ventana_biblioteca_r49.py /tmp/ventana_r49
```

El script exige `viewport.isValid()`, recorre la galería y cinco vistas, acepta
la ficha, inserta por orden normal y textual, mueve, deshace, rehace, guarda las
91 piezas y audita el DXF. Las capturas se toman de los widgets nativos de Qt;
no son maquetas. El aspa de inserción puede proyectarse visualmente sobre el
cuerpo en una axonométrica: su coordenada sigue en la esquina del suelo.

## Alcance de la evidencia

El ensayo de ventana es Linux, Qt xcb y OpenGL por software; no certifica Windows.
Las clases de mobiliario específicas no están aún admitidas por el escritor
vigente: el IFC usa proxies explícitos, con su intención preservada. Cero errores
EXPRESS no demuestra esa semántica ni sustituye ensayos en aplicaciones receptoras.
El volumen se contrasta con la geometría real del IFC mediante IfcOpenShell y
la tolerancia documentada del paso por coordenadas float32 en IngeTrazo.

Una batería anterior agotó el almacenamiento temporal; no se utiliza como
resultado. Los recorridos interrumpidos para incorporar las dos correcciones
visuales tampoco se cuentan como baterías terminadas. Las evidencias de esta
entrega señalan el estado final y los defectos reproducidos por separado.
No se han usado planos del propietario, modelos de fabricantes ni SketchUp.

Las cuatro omisiones son recursos opcionales ajenos a esta ampliación: catálogo
real BDC (`ARQ_BDC_PRUEBA`), IFC reales CEC (`ARQ_CEC_PRUEBA`), contrato externo
limpio del productor (`ARQ_PLANTAGEN_V18`) y guardado visual adicional de vistas
(`ARQ_VISTAS_DXF`). Sus motivos están en `60_motivos_omisiones.txt`. No se
presentan como validaciones completadas ni impiden el recorrido sintético R49.
