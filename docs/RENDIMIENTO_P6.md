# Optimización parcial del amueblado después de la fase 3

**Antecedente conservado.** La fase 6 se completa en v1.48.78-dev; véase
[AUDITORIA72_FASE6.md](AUDITORIA72_FASE6.md) para medidas y alcance vigentes.

Se adaptan tres optimizaciones del parche `rendimiento_p6.patch`, aportado por
otra instancia de Claude. El ZIP recibido tiene SHA-256
`1268be271c083970b3377f9d392c388ef4d4de7f06c0a97379bbc37a85602e79`;
el parche, `c09df868f4fa10abae97d48722a6ab253e70e2ebf5f7a938898e68129101a176`.
Se conserva GPL-3.0-or-later. No se modifican los anfitriones.

La adaptación se aplica **después** de corregir identidad de planta, cota real
de las puertas y colisiones de las piezas del baño. No se aplica el parche
original sobre el código nuevo ni se acepta su informe como una ejecución propia.
La fase 6 completa sigue pendiente: no se perfilan aquí encuentros o vistas,
ni se inicia una refactorización general. La fase 5 tampoco se aborda.

## Reproducción

```bash
python scripts/medir_rendimiento.py --tamanos 2 4 6 --repeticiones 7 --json medidas.json
python -m pytest -q tests/test_rendimiento_amueblado.py
```

El banco corregido crea muros compartidos únicos, una puerta por recinto y
habitaciones por sus caras interiores. Cada celda de 5 × 5 m entre ejes tiene
4,70 × 4,70 m interiores: 22,09 m² y 18,80 m de perímetro. Se comprueba que no
se dupliquen sus muros. Los tiempos son orientativos, dependen de la máquina y
su carga; las pruebas se basan en operaciones y equivalencia, nunca en segundos.

## Resultados de la adaptación

La referencia es el código funcional de esta fase, anterior a optimizar.
Se usan los mismos modelos y parámetros en ambos casos.

| Recintos | Entidades | Lecturas en barridos | Intersecciones en propuesta |
|---:|---:|---:|---:|
| 4 | 88 | 176 → 88 | 443 → 32 |
| 16 | 328 | 656 → 328 | 1.559 → 32 |
| 36 | 720 | 1.440 → 720 | 3.419 → 32 |

En el baño accesible del modelo de 224 entidades: 673 → 449 lecturas de
metadatos y 503 → 49 descomposiciones convexas. Las 260 intersecciones y
las 14 piezas propuestas se conservan. Los contadores incluyen la comprobación
funcional nueva de que los accesorios tampoco invadan los obstáculos.

## Cambios y límites

1. Las dos funciones de barridos decodifican una vez cada entidad por llamada.
2. El amueblado general conserva las cajas de sus reservas. Usa el mismo
   `boxes_apart` y la misma tolerancia que `overlap_area`, antes de invocarla.
3. El baño reutiliza las piezas convexas de perfiles, reservas y obstáculos
   dentro de una propuesta. No se guarda ninguna caché entre órdenes.

La comparación independiente de 18 propuestas (seis usos, giros de 0°, 30° y
90°) conserva todos los datos e identificadores y deja intacto el dibujo.
Las pruebas permanentes desactivan la poda y exigen la misma propuesta.
La entrega incluye contadores antes/después, el programa de comparación y
sus resultados. Las regresiones de planta, desfases y Deshacer/Rehacer se
comprueban además contra la base exacta v1.48.74-dev.

No se introduce un índice espacial global: necesitaría invalidación tras
editar, copiar, borrar y Deshacer/Rehacer. El banco no justifica ese cambio.
Las mejoras de encuentros, vistas y refactorización necesitan medidas propias.
