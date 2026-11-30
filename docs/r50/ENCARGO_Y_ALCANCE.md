# R50 — objetivo y alcance confirmado

30-11-2026. Petición del propietario: corregir el plugin para trabajar con la nueva
versión de IngeTrazo, aprovechar sus capacidades e incorporar el estudio y sus
incidencias/evidencias. Entrega completa autorizada en el repositorio privado de
entregas, para revisión e integración de Claude.

**Base confirmada expresamente:** v1.48.47-dev; R49 sigue siendo una entrega
separada. El main privado devolvió 404: se usa el ZIP original aportado, no se
presupone una integración ni se presenta la instantánea local como SHA de main.

Se implementa:

1. Objetivo de ensayos IngeTrazo 0.6.4.2, CI y comprobaciones coherentes; aviso de
   exportación referido a la publicación realmente verificada.
2. Comparación de referencias del contrato con las cantidades y GlobalIds
   nativos que comparte el escritor IFC, con diagnóstico, selección y CSV.
3. Presentación USDZ usando el escritor nativo, preservando el archivo anterior
   si falla y rechazando el caso de contenido oculto anidado que este incluye.
4. Estudio previo, manual, registro de incidencias, pruebas y reproductores.

No se modifican IngeCAD/IngeTrazo ni se publican PR, incidencias o comentarios.
Las funciones BIM se ofrecen mediante `perfiles.incluye`; Planos 2D y el modelo
no cambian. No se añaden compatibilidad con versiones antiguas ni migraciones.
No se incorpora R49 ni se asigna una nueva versión oficial del plugin.

Los componentes dinámicos, matrices, estados de reforma y nuevas clases IFC
requieren sus propios datos y reglas de ida y vuelta. No se anuncian como
integrados por cambiar el modelador. No se copian bibliotecas ni se usa SketchUp.
