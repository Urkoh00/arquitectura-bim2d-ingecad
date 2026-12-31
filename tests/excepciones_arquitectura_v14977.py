# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las dependencias heredadas solo salen de la lista; ninguna nueva queda admitida.

# Cada clave retirada debe pertenecer al inventario inicial, anclado por SHA-256.
# Se añaden aquí al completar B/C: una dependencia ya saneada no vuelve a admitirse.
RESUELTAS = {
    'capas': frozenset({
        ('arquitectura_ingecad/geom/bands.py', 'arquitectura_ingecad.recubrimientos_pilar'),
        ('arquitectura_ingecad/geom/bands.py', 'arquitectura_ingecad.sections'),
        ('arquitectura_ingecad/geom/solids.py', 'arquitectura_ingecad.openings'),
        ('arquitectura_ingecad/geom/vistas.py', 'arquitectura_ingecad.clases_mobiliario'),
        ('arquitectura_ingecad/geom/vistas.py', 'arquitectura_ingecad.incidencias_ejecucion'),
        ('arquitectura_ingecad/geom/vistas.py', 'arquitectura_ingecad.vistas_quebrada'),
    }),
    'privados': frozenset(),
    'lecturas': frozenset({
        ('arquitectura_ingecad/bc3.py', 'leer', 'ruta.read_bytes()'),
        ('arquitectura_ingecad/biblioteca_termica.py', 'cargar', "json.loads(origen.read_text(encoding='utf-8'))"),
        ('arquitectura_ingecad/biblioteca_termica.py', 'cargar', "origen.read_text(encoding='utf-8')"),
        ('arquitectura_ingecad/bim_export.py', 'salida_preferida', "_ruta_preferencia().read_text(encoding='utf-8')"),
        ('arquitectura_ingecad/bim_export.py', 'salida_preferida', "json.loads(_ruta_preferencia().read_text(encoding='utf-8'))"),
        ('arquitectura_ingecad/catalogo_constructivo.py', 'cargar', "json.loads(origen.read_text(encoding='utf-8'))"),
        ('arquitectura_ingecad/catalogo_constructivo.py', 'cargar', "origen.read_text(encoding='utf-8')"),
        ('arquitectura_ingecad/clima_referencia.py', 'carpeta', "json.loads(ruta_config().read_text(encoding='utf-8'))"),
        ('arquitectura_ingecad/clima_referencia.py', 'carpeta', "ruta_config().read_text(encoding='utf-8')"),
        ('arquitectura_ingecad/clima_referencia.py', 'clima', "ruta.read_text(encoding='latin-1')"),
        ('arquitectura_ingecad/diagnostico.py', '_metadatos_extension', "ruta.read_text(encoding='utf-8-sig')"),
        ('arquitectura_ingecad/entrada_revisada.py', 'cargar_procedencia', 'json.loads(contenido, object_pairs_hook=_objeto_sin_duplicados)'),
        ('arquitectura_ingecad/entrada_revisada.py', 'cargar_procedencia', 'ruta.read_bytes()'),
        ('arquitectura_ingecad/mediciones.py', 'ruta_base', "json.loads(ruta_config().read_text(encoding='utf-8'))"),
        ('arquitectura_ingecad/mediciones.py', 'ruta_base', "ruta_config().read_text(encoding='utf-8')"),
        ('arquitectura_ingecad/parcelario_ficha.py', 'formulario.al_importar', 'archivo.read()'),
        ('arquitectura_ingecad/plantagen_lectura.py', 'leer', 'json.loads(texto, object_pairs_hook=_objeto_sin_duplicados, parse_constant=_constante_no_valida)'),
        ('arquitectura_ingecad/version_ingetrazo.py', 'detectar', "ruta.read_text(encoding='utf-8-sig')"),
        ('arquitectura_ingetrazo/arquitectura_bim.py', 'read_contract', "Path(path).read_text(encoding='utf-8')"),
        ('arquitectura_ingetrazo/arquitectura_bim.py', 'read_contract', "json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=reject)"),
    }),
}
