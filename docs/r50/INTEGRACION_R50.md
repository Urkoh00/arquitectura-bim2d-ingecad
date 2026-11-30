# Integración de R50

Propuesta del 30-11-2026 sobre **v1.48.47-dev**, por confirmación expresa del
propietario. R49 sigue separado. El repositorio privado devuelve 404: la base es
el ZIP original identificado en PROCEDENCIA.json, con instantánea local `22e079d`.
Este SHA no se presenta como commit del main privado.

1. Verificar SHA256SUMS e inventario de la entrega.
2. Abrir una rama de revisión sobre el árbol de la base indicada.
3. Aplicar la serie numerada `git am parches/*.patch`.
4. Construir el paquete con `python scripts/empaquetar.py`: genera el código
   compartido desde sus fuentes; no se versiona `arq_shared`.
5. Ejecutar la batería y el instalable aislado con IngeCAD 0.8.0 e IngeTrazo
   0.6.4.2, incluido el recorrido de ventana.

No reaplicar propuestas ya integradas ni forzar conflictos sobre un main avanzado.
R49 y R50 tienen la misma base: Claude debe revisar y combinar sus propuestas.
Esta entrega no incorpora el mobiliario/puerta de R49, ni los parches de R48B.

Todos los autores/committers usan la dirección privada autorizada de Urkoh00.
La versión interna sigue en 1.48.47-dev; el nombre del archivo identifica R50
como propuesta. La numeración oficial corresponde a la integración de Claude.
El ZIP de fuentes incluye todos los módulos auxiliares y los 45 archivos de la
copia compartida vigente. Una instalación parcial se detiene con un diagnóstico.

Las funciones nuevas de la extensión consultan `perfiles.incluye` y se ofrecen
solo en Modelo BIM/Térmico. No se cambia `PUBLICADOS`, no se altera la geometría
por perfil y no se añaden dependencias a la ejecución normal del plugin.

Se conserva el estudio previo como documento histórico; sus guardas/CI antiguas
quedan resueltas por R50. Las reservas IFC y el caso USD oculto siguen separados
como incidencias del escritor, con ejemplos y propuestas sin comunicar externamente.
