# Integración de la propuesta R51

Base confirmada: el ZIP completo **v1.48.51-dev**, SHA-256 en PROCEDENCIA.json.
La instantánea local `8706782` representa ese árbol; no se presenta como SHA
del main privado. R49 y R50 ya están incluidos en el ZIP: no se reaplican.

1. Verificar las sumas del archivo de entrega y de su contenido.
2. Abrir una rama de revisión sobre las fuentes de v1.48.51.
3. Aplicar los parches numerados mediante `git am parches/*.patch`.
4. Instalar las dependencias de desarrollo y usar las fuentes de IngeCAD 0.8.0
   e IngeTrazo 0.6.4.2 para repetir las comprobaciones de PRUEBAS_R51.md.
5. Generar el instalable con `python scripts/empaquetar.py`; las copias de
   `arq_shared` se construyen desde la fuente, como en la base. No se versionan.

El ZIP completo de fuentes se identifica como **R51_propuesta**. El literal de
versión conserva 1.48.51-dev; Claude asigna la numeración de su integración.
Todos los parches tienen autoría y correo privados de Urkoh00.

Los siete primeros commits corresponden, uno por uno, a las piezas y sus
pruebas negativas/positivas. El siguiente verifica y resuelve el cálculo local
de esos mismos siete detalles. El cierre añade documentación, atlas y auxiliares
reproducibles; no cambia el modelo después de la batería congelada.

La comparación de la biblioteca se basa en los hashes canónicos de la geometría
original, no en redondeos ni en coordenadas usadas como identidad de objetos.
Las 84 piezas restantes conservan trazos y sólidos idénticos. No se modifican
muros, pilares, carpinterías, perfiles de trabajo ni esquemas del contrato.

El diagnóstico de SIMETRÍA es una reserva previa documentada, reproducible en
la base y en la propuesta. No se declara resuelto y no se cambia `frame.py` o
IngeCAD. Su corrección general debe revisarse por separado para no modificar
las otras piezas bajo el alcance de R51.
