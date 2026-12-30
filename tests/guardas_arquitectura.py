# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: inspección AST de dependencias, lecturas y firmas sin importar el plugin.
import ast
from functools import lru_cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PAQUETES = ('arquitectura_ingecad', 'arquitectura_ingetrazo')


def nombre(nodo):
    if isinstance(nodo, ast.Name):
        return nodo.id
    if isinstance(nodo, ast.Attribute):
        prefijo = nombre(nodo.value)
        return prefijo + '.' + nodo.attr if prefijo else ''
    return ''


def modulo_de(ruta):
    partes = list(Path(ruta).with_suffix('').parts)
    if partes[-1] == '__init__':
        partes.pop()
    return '.'.join(partes)


def resolver_importacion(nodo, modulo, inicializador=False):
    if nodo.level == 0:
        origen = nodo.module or ''
        if origen == 'arq_shared' or origen.startswith('arq_shared.'):
            return 'arquitectura_ingecad' + origen[len('arq_shared'):]
        if modulo.startswith('arquitectura_ingetrazo.'):
            if origen == 'arquitectura_bim' or origen.startswith('_arq'):
                return 'arquitectura_ingetrazo.' + origen
        return origen
    partes = modulo.split('.') if inicializador else modulo.split('.')[:-1]
    if nodo.level > 1:
        partes = partes[:-(nodo.level - 1)]
    return '.'.join(partes + ([nodo.module] if nodo.module else []))


def importaciones(arbol, modulo, inicializador=False):
    alias = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for entrada in nodo.names:
                destino = entrada.name if entrada.asname else entrada.name.split('.')[0]
                if modulo.startswith('arquitectura_ingetrazo.'):
                    if destino == 'arquitectura_bim' or destino.startswith('_arq'):
                        destino = 'arquitectura_ingetrazo.' + destino
                alias[entrada.asname or entrada.name.split('.')[0]] = destino
        elif isinstance(nodo, ast.ImportFrom):
            origen = resolver_importacion(nodo, modulo, inicializador)
            for entrada in nodo.names:
                alias[entrada.asname or entrada.name] = (
                    origen + '.' + entrada.name if origen else entrada.name)
    return alias


def resolver_nombre(texto, alias):
    primero, *resto = texto.split('.')
    return '.'.join([alias.get(primero, primero), *resto])


def contextos(arbol):
    resultado = {}

    def recorrer(nodo, contexto=''):
        if isinstance(nodo, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            contexto = contexto + '.' + nodo.name if contexto else nodo.name
        resultado[id(nodo)] = contexto or '<módulo>'
        for hijo in ast.iter_child_nodes(nodo):
            recorrer(hijo, contexto)

    recorrer(arbol)
    return resultado


@lru_cache(maxsize=1)
def fuentes():
    # Las copias compartidas y el proveedor conservan sus propios controles;
    # se inspecciona el código fuente mantenido por este repositorio una sola vez.
    resultado = {}
    for paquete in PAQUETES:
        for ruta in sorted((RAIZ / paquete).rglob('*.py')):
            if {'arq_shared', 'vendor', '__pycache__'} & set(ruta.parts):
                continue
            relativa = ruta.relative_to(RAIZ).as_posix()
            resultado[relativa] = ast.parse(ruta.read_text(encoding='utf-8'), filename=relativa)
    return resultado


def dependencias_superiores(arbol, ruta, modulos):
    if '/geom/' not in ruta:
        return set()
    modulo = modulo_de(ruta)
    resultado = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.ImportFrom):
            origen = resolver_importacion(nodo, modulo, ruta.endswith('/__init__.py'))
            for entrada in nodo.names:
                completo = origen + '.' + entrada.name
                destino = completo if completo in modulos else origen
                if destino.startswith('arquitectura_ingecad.'):
                    es_geometria = (destino == 'arquitectura_ingecad.geom'
                                    or destino.startswith('arquitectura_ingecad.geom.'))
                    if not es_geometria:
                        resultado.add((ruta, destino))
        elif isinstance(nodo, ast.Import):
            for entrada in nodo.names:
                if entrada.name.startswith('arquitectura_ingecad.'):
                    es_geometria = (entrada.name == 'arquitectura_ingecad.geom'
                                    or entrada.name.startswith('arquitectura_ingecad.geom.'))
                    if not es_geometria:
                        resultado.add((ruta, entrada.name))
    return resultado


def tipos_retornados(todas):
    clases = set()
    for ruta, arbol in todas.items():
        modulo = modulo_de(ruta)
        clases.update(modulo + '.' + nodo.name for nodo in arbol.body
                      if isinstance(nodo, ast.ClassDef))
    retornos = {}
    for ruta, arbol in todas.items():
        modulo = modulo_de(ruta)
        alias = importaciones(arbol, modulo, ruta.endswith('/__init__.py'))
        for nodo in arbol.body:
            if not isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            encontrados = set()
            for hijo in ast.walk(nodo):
                if isinstance(hijo, ast.Return) and isinstance(hijo.value, ast.Call):
                    llamado = resolver_nombre(nombre(hijo.value.func), alias)
                    if llamado in clases:
                        encontrados.add(llamado)
            if encontrados:
                retornos[modulo + '.' + nodo.name] = encontrados
    return clases, retornos


def simbolos_privados(arbol, ruta, modulos, clases=(), retornos=None):
    modulo = modulo_de(ruta)
    alias = importaciones(arbol, modulo, ruta.endswith('/__init__.py'))
    resultado = set()
    instancias = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign) and isinstance(nodo.value, ast.Call):
            objetivo = resolver_nombre(nombre(nodo.value.func), alias)
            tipos = {objetivo} if objetivo in clases else (retornos or {}).get(objetivo, set())
            for destino in nodo.targets:
                if tipos and nombre(destino):
                    instancias[nombre(destino)] = tipos
        if isinstance(nodo, ast.ImportFrom):
            origen = resolver_importacion(nodo, modulo, ruta.endswith('/__init__.py'))
            for entrada in nodo.names:
                if (entrada.name.startswith('_') and not entrada.name.startswith('__')
                        and origen in modulos and origen != modulo):
                    resultado.add((ruta, origen, entrada.name))
        elif isinstance(nodo, ast.Attribute):
            if not nodo.attr.startswith('_') or nodo.attr.startswith('__'):
                continue
            base = nombre(nodo.value)
            objetivo = resolver_nombre(base, alias)
            propietarios = instancias.get(base, set())
            if objetivo in clases:
                propietarios = propietarios | {objetivo}
            if objetivo in modulos:
                propietarios = propietarios | {objetivo}
            for propietario in propietarios:
                if propietario != modulo and not propietario.startswith(modulo + '.'):
                    resultado.add((ruta, propietario, nodo.attr))
    return resultado


def lecturas_externas(arbol, ruta):
    if ruta.endswith('/lectura_acotada.py'):
        return set()
    alias = importaciones(arbol, modulo_de(ruta), ruta.endswith('/__init__.py'))
    ubicaciones = contextos(arbol)
    por_contexto = {}
    manejadores = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            argumentos = {*[a.arg for a in nodo.args.posonlyargs],
                          *[a.arg for a in nodo.args.args], *[a.arg for a in nodo.args.kwonlyargs]}
            por_contexto[ubicaciones[id(nodo)]] = bool(
                argumentos & {'ruta', 'origen', 'entrada', 'path', 'filename', 'archivo'})
        elif isinstance(nodo, (ast.With, ast.AsyncWith)):
            for item in nodo.items:
                if isinstance(item.context_expr, ast.Call):
                    llamada = nombre(item.context_expr.func)
                    if llamada == 'open' or llamada.endswith('.open'):
                        manejadores.add((ubicaciones[id(nodo)], nombre(item.optional_vars)))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute):
            if nodo.func.attr in ('read_text', 'read_bytes'):
                por_contexto[ubicaciones[id(nodo)]] = True
    resultado = set()
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        contexto = ubicaciones[id(nodo)]
        llamada = resolver_nombre(nombre(nodo.func), alias)
        lectura = False
        if isinstance(nodo.func, ast.Attribute):
            if nodo.func.attr in ('read_text', 'read_bytes'):
                lectura = True
            elif nodo.func.attr == 'read' and not nodo.args and not nodo.keywords:
                receptor = nodo.func.value
                encadenado = isinstance(receptor, ast.Call) and (
                    nombre(receptor.func) == 'open' or nombre(receptor.func).endswith('.open'))
                lectura = encadenado or (contexto, nombre(receptor)) in manejadores
        if llamada == 'json.load':
            lectura = True
        elif llamada == 'json.loads' and por_contexto.get(contexto):
            # Serializar y releer una copia en memoria no lee un fichero de usuario.
            memoria = (nodo.args and isinstance(nodo.args[0], ast.Call)
                       and resolver_nombre(nombre(nodo.args[0].func), alias) == 'json.dumps')
            lectura = not memoria
        if lectura:
            resultado.add((ruta, contexto, ast.unparse(nodo)))
    return resultado


def firmas_largas(arbol, ruta):
    ubicaciones = contextos(arbol)
    resultado = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            parametros = [*nodo.args.posonlyargs, *nodo.args.args, *nodo.args.kwonlyargs]
            cantidad = sum(p.arg not in ('self', 'cls') for p in parametros)
            if cantidad > 12:
                resultado[(ruta, ubicaciones[id(nodo)])] = cantidad
    return resultado


def inventario():
    todas = fuentes()
    modulos = {modulo_de(ruta) for ruta in todas}
    # El proveedor no se reescribe por estilo, pero sí se vigila el acceso
    # que el código mantenido hace a sus símbolos privados.
    modulos.update(modulo_de(p.relative_to(RAIZ))
                   for p in (RAIZ / 'arquitectura_ingecad' / 'vendor').rglob('*.py'))
    clases, retornos = tipos_retornados(todas)
    resultado = {'capas': set(), 'privados': set(), 'lecturas': set(), 'firmas': {}}
    for ruta, arbol in todas.items():
        resultado['capas'].update(dependencias_superiores(arbol, ruta, modulos))
        resultado['privados'].update(simbolos_privados(arbol, ruta, modulos, clases, retornos))
        resultado['lecturas'].update(lecturas_externas(arbol, ruta))
        resultado['firmas'].update(firmas_largas(arbol, ruta))
    return resultado
