# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: panel «Cumplimiento CTE»: reúne en una lista las comprobaciones que ya hace el plugin.
"""Cumplimiento CTE: una fila por exigencia con su semáforo.

No calcula nada nuevo: llama a las comprobaciones existentes (``he_envolvente``,
``he_global``, ``higrotermia``, ``defensas``, ``cubiertas_pluviales``) y las
resume. Cada fila dice el documento y el apartado del CTE, el valor más
desfavorable, el límite, el estado y su alcance; el detalle lleva los
elementos implicados con sus handles para ir a ellos. Las exigencias que el
plugin aún no comprueba aparecen como «NO COMPROBADO»: una lista sin rojos no
es un proyecto que cumple.

Sin dependencias de Qt.
"""

from .indice_orden import entidades as entidades_de_orden

#: Estados, del más al menos grave; el semáforo de una fila es el de su peor detalle.
ESTADOS = ("INCUMPLE", "PENDIENTE", "REVISAR", "CUMPLE", "NO APLICA", "NO COMPROBADO")
SEMAFORO = {"INCUMPLE": "rojo", "PENDIENTE": "ambar", "REVISAR": "ambar", "CUMPLE": "verde",
            "NO APLICA": "gris", "NO COMPROBADO": "gris"}
#: Barreras de protección (DB-SUA 1, 3.2.1): 0,90 m hasta 6 m de desnivel; 1,10 m por encima.
ALTURA_BARRERA = (0.90, 1.10)
TOLERANCIA = 1e-9


def _num(valor, decimales=2, unidad=""):
    if valor is None:
        return "—"
    return f"{valor:.{decimales}f}".replace(".", ",") + (f" {unidad}" if unidad else "")


def peor(estados):
    """Estado más grave de una lista (NO APLICA si está vacía)."""
    presentes = [e for e in estados if e in ESTADOS]
    if not presentes:
        return "NO APLICA"
    activos = [e for e in presentes if SEMAFORO[e] != "gris"]
    return min(activos or presentes, key=ESTADOS.index)


def fila(clave, documento, exigencia, articulo, estado, *, valor="", limite="", detalle=(), alcance="",
         ayuda=False):
    """Una exigencia del panel. ``ayuda``: orienta, pero no decide el estado global."""
    return {"clave": clave, "documento": documento, "exigencia": exigencia, "articulo": articulo,
            "estado": estado, "semaforo": SEMAFORO[estado], "valor": valor, "limite": limite,
            "detalle": list(detalle), "alcance": alcance, "ayuda": ayuda}


def detalle(texto, estado, handles=()):
    return {"texto": texto, "estado": estado, "handles": [h for h in handles if h]}


def manejadores_de(dibujo):
    """{id BIM: handle} de los elementos del dibujo."""
    from .architectural import metadata

    salida = {}
    for entidad in entidades_de_orden(dibujo):
        registro = metadata(entidad) or {}
        if registro.get("id") and registro.get("kind") in ("wall", "opening", "roof", "slab", "column"):
            salida.setdefault(registro["id"], entidad.dxf.handle)
    return salida


CLASES = {"wall": "Muro", "roof": "Cubierta", "door": "Puerta", "window": "Ventana", "gap": "Hueco"}


def _nombre(registro_o_fila, por_defecto):
    """Nombre del elemento con el comienzo de su id: varios muros pueden llamarse igual."""
    clase = CLASES.get(registro_o_fila.get("tipo") or registro_o_fila.get("kind"), por_defecto)
    nombre = registro_o_fila.get("nombre") or registro_o_fila.get("name") or registro_o_fila.get("mark") or clase
    return f"{nombre} ({str(registro_o_fila.get('id', ''))[:6]})"


def _cuantos(n, singular, plural):
    return f"{n} {singular if n == 1 else plural}"


# --- Datos de partida ---------------------------------------------------------

def datos_de_partida(valores):
    from .datos_partida import pendientes, zona_texto

    faltan = pendientes(valores)
    return fila("datos", "CTE", "Datos de partida del proyecto", "DB-HE Anejo B; PROYECTOARQ",
                "PENDIENTE" if faltan else "CUMPLE",
                valor=f"Zona {zona_texto(valores['general'])}; uso DB-HE {valores['usos']['uso_dbhe']}",
                detalle=[detalle(f.capitalize(), "PENDIENTE") for f in faltan],
                alcance="Sin datos de partida, las demás comprobaciones quedan pendientes")


# --- DB-HE 1 por elemento -------------------------------------------------------

def _filas_he(filas, manejadores, *, tipos, campo, motivo, valor, limite, mayor_es_peor=True, decimales=2):
    """(estado, valor peor, límite del peor, detalle) de una columna de ``he_envolvente.filas``."""
    elegidas = [f for f in filas if f["tipo"] in tipos and f[campo] != "NO APLICA"]
    lineas, peor_fila = [], None
    for f in elegidas:
        if f[valor] is not None and f[limite] is not None:
            margen = f[valor] - f[limite] if mayor_es_peor else f[limite] - f[valor]
            if peor_fila is None or margen > peor_fila[0]:
                peor_fila = (margen, f)
        if f[campo] == "CUMPLE":
            continue
        texto = _nombre(f, "Elemento")
        if f[valor] is not None and f[limite] is not None:
            texto += f": {_num(f[valor], decimales)} frente a {_num(f[limite], decimales)}"
        if f[motivo]:
            texto += f" — {f[motivo]}"
        lineas.append(detalle(texto, f[campo], [manejadores.get(f["id"])]))
    estado = peor([f[campo] for f in elegidas])
    if peor_fila is None:
        return estado, "", "", lineas, len(elegidas)
    f = peor_fila[1]
    return (estado, f"{_num(f[valor], decimales)} en {_nombre(f, 'Elemento')}", _num(f[limite], decimales),
            lineas, len(elegidas))


def he_elementos(filas, manejadores):
    """Filas de U de opacos, U de huecos, permeabilidad y control solar por hueco."""
    salida = []
    for clave, exigencia, articulo, tipos, campo, motivo, valor, limite, mayor, alcance, decimales in (
        ("he1_u_opacos", "HE 1 · Transmitancia de muros y cubiertas", "DB-HE 1, 3.1.1 y tabla 3.1.1.a",
         ("wall", "roof"), "estado_U", "motivo_U", "U_W_m2K", "U_lim_W_m2K", True,
         "U de cada elemento con capas, sin puentes térmicos (estos entran en K)", 2),
        ("he1_u_huecos", "HE 1 · Transmitancia de huecos", "DB-HE 1, 3.1.1 y tabla 3.1.1.a",
         ("door", "window", "gap"), "estado_U", "motivo_U", "U_W_m2K", "U_lim_W_m2K", True,
         "Uh declarada de cada hueco de la envolvente", 2),
        ("he1_aire", "HE 1 · Permeabilidad al aire de huecos", "DB-HE 1, 3.1.3 y tabla 3.1.3.a",
         ("door", "window", "gap"), "estado_aire", "motivo_aire", "clase_aire", "clase_minima", False,
         "Clase de permeabilidad declarada", 0),
        ("he1_solar_hueco", "HE 1 · Factor solar por hueco", "DB-HE 1, 3.1.2 (objetivo por hueco)",
         ("door", "window", "gap"), "estado_solar", "motivo_solar", "g_efectivo", "g_objetivo", True,
         "Objetivo orientativo de g por hueco; la exigencia es qsol,jul del edificio", 2),
    ):
        estado, peor_valor, peor_limite, lineas, total = _filas_he(
            filas, manejadores, tipos=tipos, campo=campo, motivo=motivo, valor=valor, limite=limite,
            mayor_es_peor=mayor, decimales=decimales)
        if total:
            peor_valor = (peor_valor + " · " if peor_valor else "") + _cuantos(total, "elemento", "elementos")
        salida.append(fila(clave, "DB-HE", exigencia, articulo, estado, valor=peor_valor,
                           limite=peor_limite, detalle=lineas, alcance=alcance,
                           ayuda=clave == "he1_solar_hueco"))
    return salida


def condensaciones(modelo, general, biblioteca, manejadores):
    """Condensaciones superficiales e intersticiales de los muros de envolvente."""
    from . import higrotermia
    from .biblioteca_termica import resolver_capas
    from .clima_mensual import del_proyecto
    from .wall_categories import category

    clima = del_proyecto(general)
    articulo = "DB-HE 1, 3.3 (DA DB-HE/2)"
    alcance = ("Muros de fachada con capas declaradas desde el exterior; balance de los doce meses"
               + (f" ({clima['texto']})" if clima else "")
               + ", interior a 20 °C y 55 %. No incluye los puentes térmicos")
    muros = [r for r in modelo["muros"].values() if category(r) == "fachada"]
    if not muros:
        return fila("he1_condensaciones", "DB-HE", "HE 1 · Condensaciones", articulo, "NO APLICA",
                    alcance=alcance)
    lineas, estados, calculos = [], [], {}
    for registro in muros:
        nombre = _nombre(registro, "Muro")
        manejador = [manejadores.get(registro["id"])]
        capas = registro.get("layers") or []
        motivo = ""
        resueltas = []
        if general.get("zona_cte") not in higrotermia.ZONAS:
            motivo = "zona de invierno sin fijar"
        elif biblioteca is None:
            motivo = "biblioteca térmica no instalada (BIBLIOTECAHE)"
        elif not capas:
            motivo = "sin capas"
        elif registro.get("orden_capas") != "exterior-interior":
            motivo = "capas no declaradas desde el exterior"
        else:
            resueltas, motivo = resolver_capas(biblioteca, capas)
            if not motivo and clima is None:
                motivo = "indique la provincia del proyecto (PROYECTOARQ) para conocer su clima"
        if motivo:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{nombre}: {motivo}", "PENDIENTE", manejador))
            continue
        elemento = higrotermia.ELEMENTO_POR_CATEGORIA[category(registro)]
        clave = (elemento, tuple((m, float(e)) for e, m in resueltas))
        if clave not in calculos:
            calculos[clave] = higrotermia.comprobar(biblioteca, list(clave[1]), elemento=elemento,
                                                    zona=general["zona_cte"], clima=clima)
        estado, por_que = higrotermia.estado_condensaciones(calculos[clave])
        estados.append(estado)
        if por_que:
            lineas.append(detalle(f"{nombre}: {por_que}", estado, manejador))
    return fila("he1_condensaciones", "DB-HE", "HE 1 · Condensaciones", articulo, peor(estados),
                valor=(f"incumplen {estados.count('INCUMPLE')}, " if "INCUMPLE" in estados else "")
                      + f"revisar {estados.count('REVISAR')} de "
                      + _cuantos(len(estados) - estados.count("PENDIENTE"), "muro calculado", "muros calculados"),
                detalle=lineas,
                alcance=alcance)


def _ff_simplificado(resultado):
    """Nota del alcance cuando qsol,jul toma la fracción de marco simplificada."""
    huecos = resultado.get("FF_simplificado") or 0
    if not huecos:
        return ""
    return (f"; FF = 0,25 simplificado (DB-HE, Anejo A) en {huecos} "
            + ("hueco" if huecos == 1 else "huecos") + " sin fracción de vidrio declarada")


def he_global(resultado):
    """Filas de K y qsol,jul a partir de ``he_global.calcular``."""
    from .he_global import INTERVENCIONES

    intervencion = {v: t for t, v in INTERVENCIONES}[resultado["intervencion"]].lower()
    k = fila("he1_k", "DB-HE", "HE 1 · Coeficiente global K", "DB-HE 1, 3.1.1 y tablas 3.1.1.b/c",
             resultado["estado_K"], valor=_num(resultado["K"], unidad="W/m²K"), limite=_num(resultado["K_lim"]),
             detalle=[detalle(p, "PENDIENTE") for p in resultado["pendientes_K"]],
             alcance=f"Incluye puentes térmicos del DA DB-HE/3; V/A {_num(resultado['compacidad'])} m; "
                     f"{intervencion}")
    q = fila("he1_qsol", "DB-HE", "HE 1 · Control solar qsol,jul", "DB-HE 1, 3.1.2 y tabla 3.1.2",
             resultado["estado_qsol"], valor=_num(resultado["qsol_jul"], unidad="kWh/m²·mes"),
             limite=_num(resultado["qsol_jul_lim"]),
             detalle=[detalle(p, "PENDIENTE") for p in resultado["pendientes_qsol"]],
             alcance="Huecos con la protección móvil activada; Hsol;jul del DA DB-HE/1"
                     + _ff_simplificado(resultado))
    return [k, q]


def permeabilidad_edificio(medicion, general, uso):
    """n50 por el método del Anejo H (tabla 3.1.3.b)."""
    from .he_global import n50

    r = n50(medicion, general, uso)
    alcance = ("Método del Anejo H, sin ensayo: clase de cada hueco y valor de referencia de la parte opaca. "
               "Exigible en edificios nuevos de uso residencial privado de más de 120 m² útiles")
    comun = ("he1_n50", "DB-HE", "HE 1 · Relación de cambio de aire n50", "DB-HE 1, 3.1.3, tabla 3.1.3.b y Anejo H")
    if not r["aplica"]:
        return fila(*comun, "NO APLICA", valor=_num(r["n50"], unidad="h⁻¹") if r["n50"] is not None else "",
                    alcance=alcance)
    return fila(*comun, r["estado"], valor=_num(r["n50"], unidad="h⁻¹"), limite=_num(r["limite"]),
                detalle=[detalle(p, "PENDIENTE") for p in r["pendientes"]], alcance=alcance)


# --- DB-SUA, DB-HS 5 y lo no comprobado ----------------------------------------

def barreras(dibujo):
    """Altura de las defensas (muros de categoría «defensa») frente al DB-SUA 1, 3.2.1."""
    from .architectural import metadata
    from .wall_categories import category

    lineas, estados = [], []
    for entidad in entidades_de_orden(dibujo):
        registro = metadata(entidad) or {}
        if registro.get("kind") != "wall" or category(registro) != "defensa":
            continue
        altura = float(registro.get("height", 0.0))
        nombre = _nombre(registro, "Defensa")
        if altura < ALTURA_BARRERA[0] - TOLERANCIA:
            estado = "INCUMPLE"
            texto = f"{nombre}: {_num(altura)} m, menos de 0,90 m"
        elif altura < ALTURA_BARRERA[1] - TOLERANCIA:
            estado = "REVISAR"
            texto = f"{nombre}: {_num(altura)} m, válida solo si el desnivel no supera 6 m"
        else:
            estado = "CUMPLE"
            texto = ""
        estados.append(estado)
        if texto:
            lineas.append(detalle(texto, estado, [entidad.dxf.handle]))
    return fila("sua1_barreras", "DB-SUA", "SUA 1 · Altura de barreras de protección",
                "DB-SUA 1, 3.2.1", peor(estados), valor=_cuantos(len(estados), "defensa", "defensas") if estados else "",
                limite="0,90 / 1,10 m", detalle=lineas,
                alcance="Solo la altura; el plugin no conoce el desnivel ni comprueba la escalabilidad "
                        "ni las aberturas (3.2.3 y 3.2.4)")


def escaleras(dibujo):
    """Peldaños, tramos, anchura y mesetas de las escaleras BIM (DB-SUA 1, 4)."""
    from . import escaleras as E
    from .architectural import metadata

    lineas, estados, cuantas = [], [], 0
    # Un ascensor del modelo que salva el mismo desnivel es la alternativa que admite la norma.
    from .planta_recintos import ascensores_del_dibujo as _ascensores
    con_ascensor = [a["paradas"] for a in _ascensores(dibujo, [])]
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != E.KIND:
            continue
        cuantas += 1
        try:
            datos = E.leer(entidad)
        except ValueError as error:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"Escalera ({entidad.dxf.handle}): {error}", "PENDIENTE",
                                  [entidad.dxf.handle]))
            continue
        nombre = _nombre(datos, "Escalera")
        datos["lift"] = datos["lift"] or any(
            p[0] <= datos["base"] + 0.30 and p[-1] >= datos["base"] + datos["rise"] - 0.30 for p in con_ascensor)
        for criterio, valor, limite, estado in E.comprobaciones(datos):
            estados.append(estado)
            if estado != "CUMPLE":
                lineas.append(detalle(f"{nombre}: {criterio.lower()} {valor} (límite {limite})", estado,
                                      [entidad.dxf.handle]))
    return fila("sua1_escaleras", "DB-SUA", "SUA 1 · Escaleras", "DB-SUA 1, 4.1 y 4.2", peor(estados),
                valor=_cuantos(cuantas, "escalera", "escaleras") if cuantas else "",
                limite="H ≥ 0,28; C 0,13–0,175/0,185; 54 ≤ 2C+H ≤ 70 cm", detalle=lineas,
                alcance="Huella, contrahuella, tramos, anchura (fila «otros casos» de la tabla 4.1) y "
                        "mesetas de las escaleras de ESCALERAARQ; la evacuación (DB-SI) "
                        "se revisa aparte")


def rampas(dibujo):
    """Pendiente, tramos, anchura, mesetas y pasamanos de las rampas BIM (DB-SUA 1, 4.3)."""
    from . import rampas as R
    from .architectural import metadata

    lineas, estados, cuantas = [], [], 0
    for entidad in entidades_de_orden(dibujo):
        if (metadata(entidad) or {}).get("kind") != R.KIND:
            continue
        cuantas += 1
        try:
            datos = R.leer(entidad)
        except ValueError as error:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"Rampa ({entidad.dxf.handle}): {error}", "PENDIENTE", [entidad.dxf.handle]))
            continue
        nombre = _nombre(datos, "Rampa")
        for criterio, valor, limite, estado in R.comprobaciones(datos):
            estados.append(estado)
            if estado != "CUMPLE":
                lineas.append(detalle(f"{nombre}: {criterio.lower()} {valor} (límite {limite})", estado,
                                      [entidad.dxf.handle]))
    return fila("sua1_rampas", "DB-SUA", "SUA 1 · Rampas", "DB-SUA 1, 4.3", peor(estados),
                valor=_cuantos(cuantas, "rampa", "rampas") if cuantas else "",
                limite="Pendiente 6–12 %; tramos ≤ 9/15 m; mesetas ≥ 1,50 m", detalle=lineas,
                alcance="Pendiente, longitud de tramos, anchura, mesetas, superficies horizontales y "
                        "pasamanos declarados de las rampas de RAMPAARQ. No se comprueban la pendiente "
                        "transversal, el zócalo ni los obstáculos ante el arranque")


def pluviales(dibujo):
    """Estado del dimensionado de pluviales de cada cubierta (DB-HS 5, 4.2)."""
    from .architectural import metadata
    from .cubiertas_cad import leer
    from .cubiertas_pluviales import medir

    lineas, estados = [], []
    for entidad in entidades_de_orden(dibujo):
        registro = metadata(entidad) or {}
        if registro.get("kind") != "roof":
            continue
        nombre = _nombre(registro, "Cubierta")
        try:
            resultado = medir(leer(entidad))
        except ValueError as error:
            estados.append("PENDIENTE")
            lineas.append(detalle(f"{nombre}: {error}", "PENDIENTE", [entidad.dxf.handle]))
            continue
        if resultado["estado"] == "resuelto":
            estados.append("CUMPLE")
            continue
        estados.append("PENDIENTE")
        motivo = "; ".join(resultado["avisos"]) if resultado["avisos"] else "sin red de pluviales (PLUVIALCUBIERTA)"
        lineas.append(detalle(f"{nombre}: {motivo}", "PENDIENTE", [entidad.dxf.handle]))
    return fila("hs5_pluviales", "DB-HS", "HS 5 · Evacuación de aguas pluviales",
                "DB-HS 5, 4.2 y tablas 4.6 a 4.9", peor(estados),
                valor=_cuantos(len(estados), "cubierta", "cubiertas") if estados else "", detalle=lineas,
                alcance="Canalones, bajantes y sumideros de cubierta. El colector mixto va en su fila; el de una red separativa de pluviales no se comprueba")


NO_COMPROBADAS = (
    ("si_resto", "DB-SI", "SI 2 · Propagación por las cubiertas", "DB-SI 2, 2",
     "El plugin no comprueba las franjas REI 60, los encuentros con fachadas ni la clase BROOF(t1) de las cubiertas"),
    ("hs_resto", "DB-HS", "HS 1, 2 y 4 · Humedad, residuos y suministro de agua", "DB-HS 1, 2 y 4",
     "El plugin no comprueba estas secciones"),
    ("sua_resto", "DB-SUA", "SUA 2 a 7 · Golpes, atrapamiento, encierro, iluminación, ahogamiento y vehículos", "DB-SUA 2 a 7",
     "Del DB-SUA 2 solo se comprueban los vidrios (1.3)"),
    ("hr", "DB-HR", "HR · Ruido y vibraciones de las instalaciones", "DB-HR, 2.3 y 3.3",
     "El plugin comprueba el aislamiento por la opción simplificada y calcula lo que pide el tiempo de reverberación; "
     "no comprueba el ruido ni las vibraciones de las instalaciones (equipos, conductos, sujeciones y bancadas), que "
     "dependen de los datos de los suministradores"),
    ("se", "DB-SE", "SE · Seguridad estructural", "DB-SE", "Solo la ayuda de flexión y flecha de ESTRUCTURAVERIFICAR"),
)


# --- Conjunto ------------------------------------------------------------------

def evaluar(documento, *, datos_calculo=None):
    """Lista de filas del panel para el documento de IngeCAD (``documento.doc`` es el DXF)."""
    from .parameters_arq import load_defaults

    dibujo = documento.doc
    valores = load_defaults(documento)
    general = valores["general"]
    manejadores = manejadores_de(dibujo)
    filas_panel = [datos_de_partida(valores)]
    filas_panel += _bloque_he(documento, dibujo, valores, general, manejadores)
    filas_panel += [barreras(dibujo), escaleras(dibujo), rampas(dibujo), pluviales(dibujo)]
    filas_panel += bloque_recintos(dibujo, valores, manejadores, datos_calculo=datos_calculo)
    filas_panel += [fila(c, d, e, a, "NO COMPROBADO", alcance=t) for c, d, e, a, t in NO_COMPROBADAS]
    return filas_panel


def bloque_recintos(dibujo, valores, manejadores, *, datos_calculo=None):
    """Filas que dependen de los recintos y de su unidad de uso, con una sola lectura del modelo."""
    from . import (
        accesibilidad_sua9,
        datos_cte,
        habitabilidad,
        incendio_si,
        particiones_he,
        planta_recintos,
        radon_hs6,
        ruido_hr,
        seguridad_filas,
        ventilacion_hs3,
    )
    from .biblioteca_termica import cargar

    general, tipo_edificio = valores["general"], valores["usos"]["tipo_edificio_cee"]

    try:
        modelo = planta_recintos.leer(dibujo)
        termica = cargar()
        salida = (particiones_he.filas(modelo, general, termica, tipo_edificio, manejadores)
                  + ventilacion_hs3.filas(modelo, tipo_edificio)
                  + radon_hs6.filas(modelo, general, datos_cte.config(general)["radon"])
                  + accesibilidad_sua9.filas(modelo, tipo_edificio, manejadores)
                  + seguridad_filas.filas(dibujo, modelo, valores, datos_cte.config(general), manejadores,
                                          datos_calculo=datos_calculo)
                  + incendio_si.filas(dibujo, modelo, tipo_edificio, manejadores, datos_calculo=datos_calculo)
                  + habitabilidad.filas(modelo, general, tipo_edificio)
                  + ruido_hr.filas(modelo, valores, termica, manejadores, dibujo))
    except ValueError as error:
        return [fila("recintos", "CTE", "Recintos del modelo", "DB-HE 1, DB-HS 3, DB-SI, DB-SUA 9 y DB-HR", "PENDIENTE",
                     detalle=[detalle(str(error), "PENDIENTE")], alcance="No se pudieron leer los recintos")]
    datos_cte.con_referencia(salida, general)
    if modelo["avisos"]:
        salida.append(fila("recintos", "CTE", "Recintos sin resolver", "—", "PENDIENTE",
                           detalle=[detalle(a, "PENDIENTE") for a in modelo["avisos"]],
                           alcance="Estos recintos no entran en las comprobaciones"))
    return salida


def _bloque_he(documento, dibujo, valores, general, manejadores):
    """Filas del DB-HE; si el modelo no se puede leer, todas pendientes con el motivo."""
    from . import he_envolvente
    from .biblioteca_termica import cargar
    from .he_global import calcular
    from .he_global_modelo import medir

    try:
        filas = he_envolvente.filas(dibujo)
        modelo = he_envolvente.preparar(dibujo)
        salida = he_elementos(filas, manejadores)
        salida.append(condensaciones(modelo, general, cargar(), manejadores))
        medicion = medir(dibujo)
        salida += he_global(calcular(medicion, general, valores["usos"]["uso_dbhe"]))
        salida.append(permeabilidad_edificio(medicion, general, valores["usos"]["uso_dbhe"]))
    except ValueError as error:
        motivo = [detalle(str(error), "PENDIENTE")]
        return [fila("he1", "DB-HE", "HE 1 · Condiciones de la envolvente térmica", "DB-HE 1, 3.1 a 3.3",
                     "PENDIENTE", detalle=motivo, alcance="No se pudo leer el modelo para el DB-HE")]
    return salida


def resumen(filas_panel):
    """{'estado': peor, 'cuenta': {semáforo: n}} de las exigencias (las ayudas no cuentan)."""
    exigencias = [f for f in filas_panel if not f["ayuda"]]
    cuenta = {}
    for f in exigencias:
        cuenta[f["semaforo"]] = cuenta.get(f["semaforo"], 0) + 1
    return {"estado": peor([f["estado"] for f in exigencias]), "cuenta": cuenta}


def localizables(filas_panel):
    """[(fila, detalle)] de los detalles que llevan a elementos del dibujo, en orden."""
    return [(f, d) for f in filas_panel for d in f["detalle"] if d["handles"]]


def lineas_texto(filas_panel):
    """Informe para la línea de órdenes; numera los detalles que llevan a un elemento."""
    total = resumen(filas_panel)
    cuenta = total["cuenta"]
    cabecera = (f"Cumplimiento CTE: {total['estado']} — {cuenta.get('rojo', 0)} en rojo, "
                f"{cuenta.get('ambar', 0)} en ámbar, {cuenta.get('verde', 0)} en verde, "
                f"{cuenta.get('gris', 0)} sin comprobar o sin aplicar")
    lineas = [cabecera]
    numero = 0
    for f in filas_panel:
        partes = [p for p in (f["valor"], f"límite {f['limite']}" if f["limite"] else "") if p]
        ayuda = ", ayuda" if f["ayuda"] else ""
        lineas.append(f"[{f['estado']}] {f['exigencia']} ({f['articulo']}{ayuda})"
                      + (": " + "; ".join(partes) if partes else ""))
        for d in f["detalle"]:
            if d["handles"]:
                numero += 1
                lineas.append(f"    [{numero}] {d['texto']}")
            else:
                lineas.append(f"    · {d['texto']}")
    from .normativa_fuentes import EN_TRAMITE, edicion
    presentes = dict.fromkeys(f["documento"] for f in filas_panel if f["estado"] != "NO COMPROBADO")
    lineas += ["Ediciones: " + "; ".join(e for d in presentes if (e := edicion(d))) + ".", EN_TRAMITE + "."]
    lineas.append("Las filas sin comprobar no se dan por cumplidas; el panel no certifica el proyecto.")
    return lineas


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
numero_comprobado = _num
cantidad_comprobada = _cuantos
