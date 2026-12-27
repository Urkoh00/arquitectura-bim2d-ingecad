# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ficha de cubierta por perfil y edición explícita de sus lados y paños manuales.
import uuid
from copy import deepcopy
from dataclasses import replace

from . import cubiertas as C
from . import cubiertas_acabado as A
from .linea_campos import Campo
from .pendientes import valor_modelo
from .incidencias_ejecucion import primero


def campos_representacion(modelo):
    from .cubiertas_representacion_cad import opciones_por_defecto

    opciones = {**opciones_por_defecto(), **(modelo.get("representation") or {})}
    puntos = [v["xy"] for v in modelo["outer"]["vertices"]]
    insercion = opciones["cuadro_insert"] or [
        max(p[0] for p in puntos) + 2,
        max(p[1] for p in puntos),
    ]
    datos = {"rep_" + k: v for k, v in opciones.items() if k != "cuadro_insert"}
    datos.update(rep_cuadro_x=insercion[0], rep_cuadro_y=insercion[1])

    def activar(valores):
        return valores.get("rep_enabled", False)

    lista = [Campo("rep_enabled", "Dibujar representación", "logico")]
    for clave, titulo in (
        ("curvas", "Curvas de nivel"),
        ("flechas", "Flechas de pendiente"),
        ("cotas", "Cotas de cumbrera"),
        ("nombres", "Nombres de faldón"),
        ("cuadro", "Cuadro de superficies"),
        ("pluviales", "Dibujar la red de pluviales"),
    ):
        lista.append(Campo("rep_" + clave, titulo, "logico", cuando=activar))
    lista += [
        Campo(
            "rep_equidistancia",
            "Equidistancia de curvas (m)",
            "numero",
            minimo=0.01,
            cuando=lambda v: activar(v) and v.get("rep_curvas"),
        ),
        Campo(
            "rep_tejas",
            "Tejas en planta",
            "opcion",
            (("Sin representación", "ninguna"), ("Rayado en el sentido de la pendiente", "rayado"),
             ("Trama de tejas", "tejas")),
            cuando=activar,
        ),
        Campo("rep_rotulo_material", "Material delante de la pendiente", "logico",
              cuando=lambda v: activar(v) and v.get("rep_flechas")),
        Campo(
            "rep_pendiente_unidad",
            "Unidad mostrada de pendiente",
            "opcion",
            (("Porcentaje (%)", "%"), ("Grados (°)", "grados"), ("Relación (m/m)", "m/m")),
        ),
        Campo(
            "rep_cuadro_x",
            "Cuadro: X local (m)",
            "numero",
            cuando=lambda v: activar(v) and v.get("rep_cuadro"),
        ),
        Campo(
            "rep_cuadro_y",
            "Cuadro: Y local (m)",
            "numero",
            cuando=lambda v: activar(v) and v.get("rep_cuadro"),
        ),
    ]
    return lista, datos


def aplicar_representacion(modelo, valores):
    from .cubiertas_representacion_cad import opciones_por_defecto

    if "rep_enabled" not in valores:
        return
    iniciales = {**opciones_por_defecto(), **(modelo.get("representation") or {})}
    nuevas = dict(iniciales)
    for clave in iniciales:
        if clave != "cuadro_insert" and "rep_" + clave in valores:
            nuevas[clave] = valores["rep_" + clave]
    if nuevas["cuadro"]:
        nuevas["cuadro_insert"] = [valores["rep_cuadro_x"], valores["rep_cuadro_y"]]
    if nuevas != iniciales:
        modelo["representation"] = nuevas


def campos(modelo, catalogo):
    from .perfiles import BIM, TERMICO, incluye, perfil_activo

    perfil = perfil_activo()
    datos = {
        "mode": modelo["mode"],
        "level_id": modelo["level_id"],
        "base_offset": modelo["base_offset"],
        "thickness": modelo["thickness"]["value"],
        "direction": modelo["thickness"]["direction"],
        "name": modelo["name"],
        "material": modelo["material"],
        "peto_altura": (modelo.get("parapet") or {}).get("height", 0.0),
        "peto_espesor": (modelo.get("parapet") or {}).get("thickness", C.PETO_ESPESOR),
        "formacion": (modelo.get("formation") or {}).get("slope", 0.0),
        "acabado_espesor": (modelo.get("raised_finish") or {}).get("thickness", 0.0),
        **{"acabado_" + k: (modelo.get("raised_finish") or A.ACABADO)[v]
           for k, v in (("camara", "gap"), ("modulo", "module"), ("material", "material"))},
    }
    hay_formacion = bool(modelo.get("formation"))
    lista = [
        Campo(
            "mode",
            "Modo",
            "opcion",
            (("Automática", "automatic"), ("Manual", "manual"), ("Plana", "flat")),
        ),
        Campo(
            "level_id", "Nivel", "opcion", tuple((n["name"], n["id"]) for n in catalogo["levels"])
        ),
        Campo("base_offset", "Desfase vertical (m)", "numero"),
        Campo("thickness", "Espesor (m)", "numero", minimo=1e-7),
        Campo("formacion", "Formación de pendientes hacia las cazoletas (%; 0, sin formación)",
              "pendiente", minimo=0.0,
              cuando=lambda v: v.get("mode") == "flat" and hay_formacion),
        Campo("acabado_espesor", "Pavimento sobre plots: espesor de la baldosa (m; 0, sin pavimento)",
              "numero", minimo=0.0, cuando=lambda v: v.get("mode") == "flat"),
        Campo("acabado_camara", "Pavimento sobre plots: altura mínima del plot (m)", "numero", minimo=0.0,
              cuando=lambda v: v.get("mode") == "flat" and (v.get("acabado_espesor") or 0) > 0),
        Campo("acabado_modulo", "Pavimento sobre plots: lado de la baldosa (m)", "numero", minimo=0.2,
              cuando=lambda v: v.get("mode") == "flat" and (v.get("acabado_espesor") or 0) > 0),
        Campo("acabado_material", "Pavimento sobre plots: material",
              cuando=lambda v: v.get("mode") == "flat" and (v.get("acabado_espesor") or 0) > 0),
        Campo("peto_altura", "Peto: altura sobre la cubierta (m; 0, sin peto)", "numero",
              minimo=0.0),
        Campo("peto_espesor", "Peto: espesor (m)", "numero", minimo=1e-3,
              cuando=lambda v: (v.get("peto_altura") or 0) > 0),
        Campo(
            "direction",
            "Criterio del espesor",
            "opcion",
            (("Vertical", "vertical"), ("Normal", "normal")),
        ),
    ]
    if incluye(perfil, BIM):
        lista += [Campo("name", "Nombre"), Campo("material", "Material principal")]
    for numero_anillo, anillo in enumerate([modelo["outer"], *modelo["holes"]]):
        titulo = "Exterior" if numero_anillo == 0 else f"Patio {numero_anillo}"
        for indice, vertice in enumerate(anillo["vertices"], 1):
            for eje, nombre_eje in enumerate(("X", "Y")):
                clave = vertice["id"] + "." + nombre_eje
                datos[clave] = vertice["xy"][eje]
                lista.append(
                    Campo(clave, f"{titulo}, vértice {indice}: {nombre_eje} local (m)", "numero")
                )
    # M5-b: en la mayoría de los casos todos los faldones tienen la misma
    # pendiente y el mismo vuelo. Por defecto se ofrece una «pendiente única» y
    # un «vuelo único»; el detalle por arista solo se despliega bajo demanda
    # (lo activa automáticamente una cubierta que ya tiene aristas distintas).
    pendientes = {
        lado["slope"]
        for lado in modelo["edges"]
        if lado["role"] == "eave" and lado["slope"] is not None
    }
    vuelos = {lado["overhang"] for lado in modelo["edges"]}
    arranques = {lado["start_offset"] for lado in modelo["edges"]}
    hay_no_alero = any(lado["role"] != "eave" for lado in modelo["edges"])
    detalle = (
        hay_no_alero
        or len(pendientes) > 1
        or len(vuelos) > 1
        or any(abs(a) > 1e-12 for a in arranques)
    )
    datos["detalle_por_lado"] = detalle
    datos["pendiente_unica"] = sorted(pendientes)[0] if pendientes else 0.5
    datos["vuelo_unico"] = sorted(vuelos)[0] if vuelos else 0.0
    lista += [
        Campo(
            "detalle_por_lado",
            "Ajustar cada faldón por separado (papel, pendiente, arranque y vuelo)",
            "logico",
        ),
        Campo(
            "pendiente_unica",
            "Pendiente (%, ° o m/m; sin sufijo = %)",
            "pendiente",
            minimo=0.0,
            cuando=lambda v: not v.get("detalle_por_lado"),
        ),
        Campo(
            "vuelo_unico",
            "Vuelo del alero (m)",
            "numero",
            minimo=0.0,
            cuando=lambda v: not v.get("detalle_por_lado"),
        ),
    ]
    for indice, lado in enumerate(modelo["edges"], 1):
        prefijo = lado["id"] + "."
        datos.update({prefijo + k: lado[k] for k in ("role", "slope", "start_offset", "overhang")})
        peto = modelo.get("parapet") or {}
        datos[prefijo + "peto"] = ("edges" not in peto) or lado["id"] in peto["edges"]
        if lado["role"] == "gable" and lado.get("medianera"):
            datos[prefijo + "role"] = "medianera"
        if datos[prefijo + "slope"] is None:
            datos[prefijo + "slope"] = 0.5
        if lado["ring_id"] == modelo["outer"]["id"]:
            lista.append(Campo(prefijo + "peto", f"Lado {indice}: con peto", "logico",
                               cuando=lambda v: (v.get("peto_altura") or 0) > 0))
        lista += [
            Campo(
                prefijo + "role",
                f"Lado {indice}: papel",
                "opcion",
                (
                    ("Alero", "eave"),
                    ("Piñón", "gable"),
                    ("Medianera (sin faldón)", "medianera"),
                    ("Manual", "manual"),
                ),
                cuando=lambda v: v.get("detalle_por_lado"),
            ),
            Campo(
                prefijo + "slope",
                f"Lado {indice}: pendiente (%, ° o m/m; sin sufijo = %)",
                "pendiente",
                minimo=0.0,
                cuando=lambda v, p=prefijo: v.get("detalle_por_lado") and v[p + "role"] == "eave",
            ),
            Campo(
                prefijo + "start_offset",
                f"Lado {indice}: arranque (m)",
                "numero",
                cuando=lambda v: v.get("detalle_por_lado"),
            ),
            Campo(
                prefijo + "overhang",
                f"Lado {indice}: vuelo (m)",
                "numero",
                minimo=0.0,
                cuando=lambda v: v.get("detalle_por_lado"),
            ),
        ]
    if incluye(perfil, TERMICO):
        # Se conservan los UUID de estratos; las dos interfaces editan los mismos datos.
        for indice, capa in enumerate(modelo["layers"], 1):
            prefijo = capa["id"] + "."
            datos[prefijo + "material"] = capa["material"]
            datos[prefijo + "thickness"] = capa["thickness"]
            lista += [
                Campo(prefijo + "material", f"Estrato {indice}: material"),
                Campo(
                    prefijo + "thickness", f"Estrato {indice}: espesor (m)", "numero", minimo=1e-7
                ),
            ]
    representacion, valores_representacion = campos_representacion(modelo)
    lista += representacion
    datos.update(valores_representacion)
    lista = [
        replace(campo, decimales=None) if campo.tipo in ("numero", "real") else campo
        for campo in lista
    ]
    return lista, datos


def aplicar_campos(modelo, valores):
    nuevo = deepcopy(modelo)
    for anillo in [nuevo["outer"], *nuevo["holes"]]:
        for vertice in anillo["vertices"]:
            for eje, nombre_eje in enumerate(("X", "Y")):
                valor = valores[vertice["id"] + "." + nombre_eje]
                if valor != vertice["xy"][eje]:
                    vertice["xy"][eje] = valor
    for clave in ("mode", "level_id", "base_offset", "name", "material"):
        if valores[clave] != modelo[clave]:
            nuevo[clave] = valores[clave]
    if float(valores.get("peto_altura") or 0) > 0:
        nuevo["parapet"] = {"height": float(valores["peto_altura"]),
                            "thickness": float(valores.get("peto_espesor") or C.PETO_ESPESOR)}
        exteriores = [l["id"] for l in nuevo["edges"] if l["ring_id"] == nuevo["outer"]["id"]]
        con = [i for i in exteriores if valores.get(i + ".peto", True)]
        if len(con) != len(exteriores):
            nuevo["parapet"]["edges"] = con
    else:
        nuevo.pop("parapet", None)
    espesor = float(valores.get("acabado_espesor") or 0)
    if nuevo["mode"] == "flat" and espesor > 0:
        nuevo["raised_finish"] = {"thickness": espesor,
                                  "gap": float(valores.get("acabado_camara", A.ACABADO["gap"])),
                                  "module": float(valores.get("acabado_modulo") or A.ACABADO["module"]),
                                  "material": str(valores.get("acabado_material") or A.ACABADO["material"]).strip()}
    else:
        nuevo.pop("raised_finish", None)
    if nuevo.get("formation"):
        pendiente = float(valores.get("formacion") or 0)
        if nuevo["mode"] != "flat" or pendiente <= 0:
            nuevo.pop("formation")          # las cazoletas se vuelven a poner con CAZOLETA
        else:
            nuevo["formation"]["slope"] = pendiente
    nuevo["thickness"] = {
        "value": modelo["thickness"]["value"]
        if valores["thickness"] == modelo["thickness"]["value"]
        else valores["thickness"],
        "direction": valores["direction"],
    }
    detalle = valores.get("detalle_por_lado", True)
    for lado in nuevo["edges"]:
        if detalle:
            for clave in ("role", "slope", "start_offset", "overhang"):
                valor = valores[lado["id"] + "." + clave]
                if valor != lado[clave]:
                    lado[clave] = valor
            if lado["role"] == "medianera":
                lado.update(role="gable", medianera=True)
            else:
                anterior = primero((l for l in modelo["edges"] if l["id"] == lado["id"]), "no se encuentra el dato buscado")
                if anterior["role"] == "gable" and anterior.get("medianera"):
                    lado.pop("medianera", None)
            if lado["role"] != "eave":
                lado["slope"] = None
            else:
                lado["slope"] = valor_modelo(lado["slope"])
        else:
            # Pendiente y vuelo únicos; se conservan el papel y el arranque de
            # cada arista (no se tocan los piñones ni los lados manuales).
            if lado["role"] == "eave" and "pendiente_unica" in valores:
                lado["slope"] = valor_modelo(valores["pendiente_unica"])
            if "vuelo_unico" in valores:
                lado["overhang"] = valores["vuelo_unico"]
    for capa in nuevo["layers"]:
        for clave in ("material", "thickness"):
            campo = capa["id"] + "." + clave
            if campo in valores and valores[campo] != capa[clave]:
                capa[clave] = valores[campo]
    if nuevo["mode"] == "manual" and not nuevo.get("manual_facets"):
        nuevo["manual_facets"] = deepcopy((modelo.get("solution") or {}).get("facets", []))
    aplicar_representacion(nuevo, valores)
    return nuevo


def _texto_puntos(puntos):
    return "; ".join(" ".join(repr(v) for v in p) for p in puntos)


def _puntos(texto, dimension):
    resultado = []
    for parte in texto.split(";"):
        valores = [float(v.replace(",", ".")) for v in parte.split()]
        if len(valores) != dimension:
            raise ValueError(f"Cada punto necesita {dimension} coordenadas separadas por espacios")
        resultado.append(valores)
    return resultado


def campos_manuales(modelo, cantidad):
    facetas = deepcopy(
        modelo.get("manual_facets") or (modelo.get("solution") or {}).get("facets", [])
    )
    while len(facetas) < cantidad:
        facetas.append(
            {
                "id": uuid.uuid4().hex,
                "source_edge_ids": [],
                "outer": [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]],
                "holes": [],
                "plane": {"point": [0.0, 0.0, 0.0], "gradient": [0.0, 0.0]},
            }
        )
    facetas = facetas[:cantidad]
    lista = []
    datos = {}
    lados = [lado["id"] for lado in modelo["edges"]]
    for indice, faceta in enumerate(facetas, 1):
        prefijo = faceta["id"] + "."
        datos[prefijo + "outer"] = _texto_puntos(faceta["outer"])
        datos[prefijo + "holes"] = " / ".join(_texto_puntos(p) for p in faceta["holes"])
        datos[prefijo + "point"] = _texto_puntos([faceta["plane"]["point"]])
        datos[prefijo + "gradient"] = _texto_puntos([faceta["plane"]["gradient"]])
        datos[prefijo + "sides"] = " ".join(
            str(lados.index(i) + 1) for i in faceta["source_edge_ids"]
        )
        for clave, titulo in (
            ("outer", "Contorno XY (x y; …)"),
            ("holes", "Patios XY separados por /"),
            ("point", "Punto del plano (x y z)"),
            ("gradient", "Pendientes X Y (m/m)"),
            ("sides", "Lados de origen (números separados por espacios)"),
        ):
            lista.append(Campo(prefijo + clave, f"Paño {indice}: {titulo}"))
    return lista, datos, facetas


def aplicar_manuales(modelo, datos, facetas):
    nuevo = deepcopy(modelo)
    nuevo["manual_facets"] = deepcopy(facetas)
    lados = [lado["id"] for lado in modelo["edges"]]
    for faceta in nuevo["manual_facets"]:
        prefijo = faceta["id"] + "."
        exterior = _puntos(datos[prefijo + "outer"], 2)
        patios = [_puntos(p.strip(), 2) for p in datos[prefijo + "holes"].split("/") if p.strip()]
        if exterior != faceta["outer"]:
            faceta["outer"] = exterior
        if patios != faceta["holes"]:
            faceta["holes"] = patios
        for clave, dimension in (("point", 3), ("gradient", 2)):
            valores = _puntos(datos[prefijo + clave], dimension)
            if len(valores) != 1:
                raise ValueError("El plano requiere un único punto y un único gradiente")
            if valores[0] != faceta["plane"][clave]:
                faceta["plane"][clave] = valores[0]
        referencias = []
        for numero in datos[prefijo + "sides"].split():
            indice = int(numero) - 1
            if not 0 <= indice < len(lados):
                raise ValueError("Número de lado de origen fuera de la lista")
            referencias.append(lados[indice])
        faceta["source_edge_ids"] = referencias
    return nuevo


def formulario(ctx, modelo):
    from PySide6.QtWidgets import (
        QCheckBox,
        QComboBox,
        QDialogButtonBox,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QScrollArea,
        QSpinBox,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )

    from .bim_dialogs import crear_dialogo as _dialog, campo_longitud as _spin
    from .compat import require_document
    from .levels import load
    from .perfiles import BIM, incluye, perfil_activo

    ficha, disposicion, botones = _dialog(
        ctx,
        "ARQBIM-CTEX — Cubierta",
        "Planta, sólido y mediciones proceden de la misma solución. "
        "Las coordenadas de paños son locales.",
    )
    from .cubiertas_esquema import crear_widget

    ficha.resize(1140, 800)
    cuerpo = QHBoxLayout()
    disposicion.addLayout(cuerpo)
    pestanas = QTabWidget()
    cuerpo.addWidget(pestanas, 3)
    formularios = {}
    verticales = {}
    for clave, titulo in (
        ("general", "Cubierta"),
        ("lados", "Lados"),
        ("contorno", "Contorno y paños"),
        ("dibujo", "Representación"),
    ):
        area = QScrollArea()
        area.setWidgetResizable(True)
        pagina = QWidget()
        verticales[clave] = QVBoxLayout(pagina)
        formularios[clave] = QFormLayout()
        verticales[clave].addLayout(formularios[clave])
        verticales[clave].addStretch()
        area.setWidget(pagina)
        pestanas.addTab(area, titulo)
    vertical = verticales["contorno"]
    esquema = crear_widget()
    cuerpo.addWidget(esquema, 2)
    catalogo = load(require_document(ctx))
    lista, datos = campos(modelo, catalogo)
    controles = {}
    iniciales = {}
    filas = {}
    for campo in lista:
        valor = datos[campo.clave]
        if campo.tipo == "opcion":
            control = QComboBox()
            for etiqueta, contenido in campo.opciones:
                control.addItem(etiqueta, contenido)
            control.setCurrentIndex(max(0, control.findData(valor)))
        elif campo.tipo == "logico":
            control = QCheckBox()
            control.setChecked(bool(valor))
        elif campo.tipo in ("numero", "real"):
            control = _spin(valor)
            control.setDecimals(9)
            control.setRange(
                campo.minimo if campo.minimo is not None else -1e6,
                campo.maximo if campo.maximo is not None else 1e6,
            )
        elif campo.tipo == "pendiente":
            control = QLineEdit(campo.mostrar(valor))
            iniciales[campo.clave] = control.text()
        else:
            control = QLineEdit(str(valor))
        controles[campo.clave] = control
        if campo.tipo in ("numero", "real"):
            iniciales[campo.clave] = control.value()
        if campo.clave.startswith("rep_"):
            grupo = "dibujo"
        elif campo.clave.endswith((".X", ".Y")):
            grupo = "contorno"
        elif campo.clave.endswith((".role", ".slope", ".start_offset", ".overhang", ".peto")):
            grupo = "lados"
        else:
            grupo = "general"
        formulario = formularios[grupo]
        formulario.addRow(campo.titulo + ":", control)
        filas[campo.clave] = formulario
    if incluye(perfil_activo(), BIM):
        formularios["general"].addRow("Clase IFC:", QLabel("IfcRoof"))
    manuales = QWidget()
    manuales_layout = QFormLayout(manuales)
    cantidad = QSpinBox()
    cantidad.setRange(1, 100)
    cantidad.setValue(
        max(1, len(modelo.get("manual_facets") or (modelo.get("solution") or {}).get("facets", [])))
    )
    titulo_manuales = QLabel(
        "Paños manuales: contorno XY, punto XYZ, pendientes y lados de origen."
    )
    vertical.addWidget(titulo_manuales)
    vertical.addWidget(cantidad)
    vertical.addWidget(manuales)
    estado = {"facetas": [], "controles": {}}

    def filas_manuales():
        previo = deepcopy(modelo)
        if estado["facetas"]:
            valores = {k: v.text() for k, v in estado["controles"].items()}
            try:
                previo = aplicar_manuales(previo, valores, estado["facetas"])
            except ValueError:
                # No se descarta una fila con errores al cambiar la cantidad.
                cantidad.blockSignals(True)
                cantidad.setValue(len(estado["facetas"]))
                cantidad.blockSignals(False)
                return
        while manuales_layout.rowCount():
            manuales_layout.removeRow(0)
        preguntas, valores, facetas = campos_manuales(previo, cantidad.value())
        estado.update(facetas=facetas, controles={})
        for pregunta in preguntas:
            control = QLineEdit(valores[pregunta.clave])
            control.textChanged.connect(lambda *_: actualizar())
            estado["controles"][pregunta.clave] = control
            manuales_layout.addRow(pregunta.titulo + ":", control)

    cantidad.valueChanged.connect(filas_manuales)
    filas_manuales()
    aviso = QLabel()
    aviso.setWordWrap(True)
    disposicion.addWidget(aviso)
    disposicion.addWidget(botones)

    def valores():
        resultado = dict(datos)
        for campo in lista:
            control = controles[campo.clave]
            if campo.tipo == "opcion":
                resultado[campo.clave] = control.currentData()
            elif campo.tipo == "logico":
                resultado[campo.clave] = control.isChecked()
            elif campo.tipo in ("numero", "real"):
                resultado[campo.clave] = (
                    datos[campo.clave]
                    if control.value() == iniciales[campo.clave]
                    else control.value()
                )
            elif campo.tipo == "pendiente":
                resultado[campo.clave] = (
                    datos[campo.clave]
                    if control.text() == iniciales[campo.clave]
                    else control.text().strip()
                )
            else:
                resultado[campo.clave] = control.text().strip()
        return resultado

    def leer():
        nuevo = aplicar_campos(modelo, valores())
        if nuevo["mode"] == "manual":
            nuevo = aplicar_manuales(
                nuevo, {k: v.text() for k, v in estado["controles"].items()}, estado["facetas"]
            )
        return C.resolver(nuevo)

    def actualizar(*_):
        actuales = valores()
        for campo in lista:
            visible = campo.visible(actuales)
            controles[campo.clave].setVisible(visible)
            filas[campo.clave].labelForField(controles[campo.clave]).setVisible(visible)
        es_manual = actuales["mode"] == "manual"
        manuales.setVisible(es_manual)
        cantidad.setVisible(es_manual)
        titulo_manuales.setVisible(es_manual)
        try:
            resuelto = leer()
            medicion = C.medir(resuelto)
            nivel = primero((n for n in catalogo["levels"] if n["id"] == resuelto["level_id"]), "el nivel no figura en el catálogo de niveles")
            esquema.actualizar(resuelto, nivel["elevation"])
            longitudes = medicion.get("longitudes", {})
            orden = ("cumbrera", "limatesa", "limahoya", "alero", "piñon", "medianera", "quiebro")
            remates = "; ".join(
                f"{clave}: {longitudes[clave]:.3f} m"
                for clave in orden
                if longitudes.get(clave, 0.0) > 0.0
            )
            estructura = medicion.get("estructura")
            resumen_estructura = ""
            if estructura:
                resumen_estructura = f"\nSubestructura: {estructura['piezas']} piezas."
                if incluye(perfil_activo(), BIM):
                    resumen_estructura += (
                        f" Madera {estructura['volumen_madera']:.4f} m³; "
                        f"acero {estructura['masa_acero']:.3f} kg."
                    )
            aviso.setText(
                f"Soporte: {medicion['area_soporte']:.3f} m²; "
                f"planta: {medicion['area_planta']:.3f} m²; "
                f"paños: {medicion['area_faldones']:.3f} m²; "
                f"material: {medicion['volumen_material']:.3f} m³"
                + (f"\nLíneas (ml) — {remates}" if remates else "")
                + resumen_estructura
            )
            if actuales.get("rep_pluviales") and not resuelto.get("drainage", {}).get("enabled"):
                aviso.setText(aviso.text() + "\nPluviales sin red configurada: use PLUVIALCUBIERTA.")
            valido = True
        except (ValueError, TypeError, KeyError, IndexError) as error:
            aviso.setText(str(error))
            esquema.actualizar(None, error=str(error))
            valido = False
        botones.button(QDialogButtonBox.Ok).setEnabled(valido)

    def presentar_pendientes(*_):
        from .pendientes import mostrar

        actuales = valores()
        unidad = controles["rep_pendiente_unidad"].currentData()
        for campo in lista:
            if campo.tipo != "pendiente":
                continue
            try:
                pendiente = valor_modelo(actuales[campo.clave])
            except ValueError:
                # Un texto que aún se está escribiendo no se sustituye por otro valor.
                continue
            control = controles[campo.clave]
            bloqueado = control.blockSignals(True)
            control.setText(mostrar(pendiente, unidad))
            control.blockSignals(bloqueado)
            datos[campo.clave] = pendiente
            iniciales[campo.clave] = control.text()

    controles["rep_pendiente_unidad"].currentIndexChanged.connect(presentar_pendientes)
    for control in controles.values():
        if isinstance(control, QComboBox):
            control.currentIndexChanged.connect(actualizar)
        elif isinstance(control, QCheckBox):
            control.toggled.connect(actualizar)
        elif isinstance(control, QLineEdit):
            control.textChanged.connect(actualizar)
        else:
            control.valueChanged.connect(actualizar)
    cantidad.valueChanged.connect(actualizar)
    presentar_pendientes()
    actualizar()
    ficha._arq_cubierta = {
        "campos": controles,
        "manuales": estado,
        "aviso": aviso,
        "cantidad": cantidad,
        "esquema": esquema,
        "pestanas": pestanas,
    }
    return ficha, leer
