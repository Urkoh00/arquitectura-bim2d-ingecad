# Repetir T-15 en procesos aislados

Use fuentes originales de IngeTrazo 0.6.4.2 (`65e2ed8`) y otra copia a la que
aplique, por orden, 0006 y 0007. No sustituya la instalación habitual. No se
requieren cambios del plugin. La extensión debe tener su copia compartida
`arq_shared` generada con el procedimiento normal del proyecto.

Con el Python de desarrollo, que incluye IfcOpenShell y PySide6:

```sh
python -I reproducir_t15.py --ingetrazo RUTA_OFICIAL --extension RUTA_EXTENSION --contrato ejemplo_cuatro_familias.arqbim --salida antes
python -I reproducir_t15.py --ingetrazo RUTA_PROPUESTA --extension RUTA_EXTENSION --contrato ejemplo_cuatro_familias.arqbim --escena antes/escena.igz --clases-reales --salida despues
```

Añada `--schema IFC4X3_ADD2` para repetir IFC4.3. Se escriben `modelo.ifc`,
`escena.igz` y `RESULTADO.json`. El script valida EXPRESS y los valores leídos,
además de comprobar que exportar no altera las etiquetas ni el contrato.
Antes se esperan cuatro proxies; después, las cuatro clases declaradas.

Para el conjunto completo de R52, pase el contrato sintético íntegro. El mismo
script comprueba las cuatro clases incluidas y exige que las restantes sigan
como proxy. No exige que desaparezcan todos los proxies: quedan trece en el
contrato disponible, fuera del alcance de T15. Compare los pares id/guid de los
dos JSON; deben coincidir para los 127 elementos.

Pruebas del anfitrión: los módulos oficiales IFC/BIM/entrega y los dos nuevos
`tests/test_ifc_furnishing.py` y `tests/test_ifc_furnishing_declarations.py`.
La prueba de referencia de clases antiguas usa un archivo generado por la
versión oficial, hora fija e identidades fijas; no normaliza ni elimina entidades
para hacer coincidir los archivos.

El plugin mantiene v1.48.53-dev. Su batería usa `ARQ_PERFIL=termico` y el
IngeTrazo publicado. Los ejemplos son sintéticos: no contienen planos privados.
No se ha realizado un ensayo Windows ni se requiere ninguna biblioteca de SketchUp.
