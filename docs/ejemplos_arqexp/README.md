# Fuentes sintéticas de los expedientes de ejemplo

Generadas con `scripts/generar_ejemplos_arqexp.py`, semilla 1497. Se conservan el
DXF de la vivienda sencilla, el del edificio DB-HR y la biblioteca térmica de
prueba, sin datos de un proyecto privado.

Los expedientes están en `docs/ejemplo_v1.arqexp` y
`docs/ejemplo_v1_DBHR.arqexp`. El contrato describe sus límites. Para obtener las
mismas identidades y los mismos bytes del expediente, use el generador:

```bash
python scripts/generar_ejemplos_arqexp.py --raiz . --ingecad RUTA_INGECAD --salida SALIDA
```

La serie mensual del DB-HR está sin calcular porque no se declara emplazamiento.
No se ha añadido uno para rellenar el ejemplo. Los materiales y prestaciones
son ficticios y no describen productos comerciales.
