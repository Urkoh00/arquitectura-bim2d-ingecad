# Referencia reproducible de C

Estos expedientes se generaron **antes de ampliar C**, con el código de la base
integrada `ebffa4b3a01135cfadb1a767cc6e017570523d7a` (1.49.72-dev), IngeCAD
0.8.2.1 y el generador aportado por Claude el 28-12-2026, conservado en
`scripts/generar_ejemplos_arqexp.py`. No se deben regenerar para hacer pasar las
pruebas de una ampliación.

La respuesta «ejemplos reproducibles» autoriza esta nueva referencia porque el
DXF de la vivienda original no se guardó y su recinto tenía una identidad
aleatoria no publicada. Los ejemplos pasan a generarse de forma reproducible;
el modelo es el mismo, con otras identidades. El modelo DB-HR original sí pudo
reproducirse a partir de sus identidades publicadas, pero se utiliza el mismo
generador documentado para los dos casos.

| Ejemplo | Huella del modelo | Comprobaciones |
| --- | --- | --- |
| Vivienda sencilla | `9ea1cfef0585542e5150592f2d59baf1351e990034b96fba4c649fe822bd1555` | 59 |
| Edificio DB-HR | `81114ae1fb7677ef415d9b80fb035de125df8587e11548db9003da69e02a3b9b` | 56 |

Se generaron también con la rama antes de C: las dos huellas coinciden y la
única diferencia es la versión del generador. La prueba retira exclusivamente
las claves nuevas autorizadas de C y compara el resto con estos archivos.

Para repetir el contraste en dos copias del repositorio:

```bash
python scripts/generar_ejemplos_arqexp.py --raiz COPIA --ingecad INGECAD --salida SALIDA
```

El script guarda además los DXF. La prueba lenta ejecuta dos veces el generador
y compara los bytes de los expedientes.
