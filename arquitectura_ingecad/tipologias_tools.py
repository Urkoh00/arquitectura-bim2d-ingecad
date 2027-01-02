# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: TIPOLOGIAS y -TIPOLOGIAS: definir, asignar y reutilizar tipologías de elementos constructivos.
"""Órdenes TIPOLOGIAS (ficha) y -TIPOLOGIAS (línea de órdenes).

Las tipologías se definen antes de modelar y se asignan a los elementos; al
cambiar una tipología, sus elementos se actualizan en el mismo Deshacer que
los parámetros (``transaccion``). Los elementos retocados a mano se respetan
salvo que se pida lo contrario. «Importar» y «Exportar» llevan las tipologías
entre el dibujo y la biblioteca de usuario (``tipologias.ruta_biblioteca``).

La lógica (campos, transacción e informe) no usa Qt; la ficha y la línea de
órdenes solo la presentan.
"""
from .controles import seleccionar_dato
from copy import deepcopy

from tools.base import Tool

from . import tipologias as T
from .compat import require_document
from .linea_campos import (
    Campo,
    ContextoLinea,
    ErrorValidacionCampo,
    PreguntasTexto,
    numero,
)

LISTA_MAXIMA = 40
#: Orden de aplicación: los muros antes que los huecos que alojan.
ORDEN_FAMILIAS = ("muro", "pilar", "forjado", "cubierta", "hueco")


# --- Campos de cada familia ---------------------------------------------------

def capas_texto(capas):
    """«0,115 Ladrillo; 0,06 XPS» a partir de [[espesor, material], ...]."""
    return "; ".join(f"{repr(float(e)).replace('.', ',')} {m}" for e, m in capas or [])


def leer_capas(texto):
    """[[espesor, material], ...] desde «espesor material; …» (vacío: sin capas)."""
    capas = []
    for parte in str(texto or "").split(";"):
        parte = parte.strip()
        if not parte:
            continue
        espesor, _, material = parte.partition(" ")
        unidad, _, resto = material.strip().partition(" ")
        if unidad.casefold() in ("mm", "cm", "m"):
            # «6 cm XPS»: la unidad separada del número.
            espesor, material = espesor + unidad, resto
        if not material.strip():
            raise ErrorValidacionCampo("Cada capa: espesor y material (p. ej. 0,115 Ladrillo)", clave="capas")
        valor = numero(espesor)
        if valor <= 0:
            raise ErrorValidacionCampo("El espesor de cada capa debe ser positivo", clave="capas")
        capas.append([valor, material.strip()])
    return capas


def _sin_capas(planos):
    return not str(planos.get("capas") or "").strip()


def campos_familia(familia):
    """Campos de la ficha y de la línea de órdenes de una tipología."""
    lista = [Campo("name", "Nombre"), Campo("descripcion", "Descripción")]
    texto_capas = "Capas (espesor material; …)"
    if familia == "muro":
        from .wall_categories import CATEGORIES

        lista += [Campo("wall_category", "Categoría", "opcion", CATEGORIES),
                  Campo("capas", texto_capas + " desde la cara exterior")]
    elif familia == "hueco":
        lista += [Campo("type", "Clase", "opcion", T.TIPOS_HUECO),
                  Campo("width", "Anchura (m; Sin_fijar)", "opcional", minimo=0.05),
                  Campo("height", "Altura (m; Sin_fijar)", "opcional", minimo=0.05),
                  Campo("sill", "Altura de alféizar (m; Sin_fijar)", "opcional", minimo=0.0),
                  Campo("frame_material", "Material del marco"),
                  Campo("glass_material", "Vidrio"),
                  Campo("he_uh", "Uh del hueco (W/m²K; Sin_fijar)", "opcional", minimo=0.1, maximo=10.0)]
    elif familia == "pilar":
        from .recubrimientos_pilar import MODOS_AISLAMIENTO


        def circular(planos):
            return planos.get("shape") == "circ"

        lista += [Campo("shape", "Sección", "opcion", T.FORMAS_PILAR),
                  Campo("width", "Anchura (m)", "numero", minimo=0.05, cuando=lambda v: not circular(v)),
                  Campo("depth", "Canto (m)", "numero", minimo=0.05, cuando=lambda v: not circular(v)),
                  Campo("radius", "Radio (m)", "numero", minimo=0.025, cuando=circular),
                  Campo("material", "Material"),
                  Campo("cover", "Recubrimiento de partición (m)", "numero", minimo=0.0),
                  Campo("insulation_mode", "Aislamiento", "opcion", MODOS_AISLAMIENTO),
                  Campo("insulation_thickness", "Espesor de aislamiento (m)", "numero", minimo=0.0,
                        cuando=lambda v: v.get("insulation_mode") != "sin")]
    else:
        if familia == "forjado":
            from .slabs import KINDS

            lista.append(Campo("slab_kind", "Clase", "opcion",
                               tuple((datos[0], clave) for clave, datos in KINDS.items())))
        lista += [Campo("capas", texto_capas + " de arriba abajo"),
                  Campo("thickness", "Espesor (m), sin capas", "numero", minimo=0.01, cuando=_sin_capas),
                  Campo("material", "Material, sin capas", cuando=_sin_capas)]
    if familia != "cubierta":
        ejemplo = {"hueco": "EI2 60-C5", "pilar": "R 90", "forjado": "REI 60"}.get(familia, "EI 60")
        lista.append(Campo("resistencia_fuego", f"Resistencia al fuego (p. ej. {ejemplo}; vacío: sin declarar)"))
    if familia == "hueco":
        lista.append(Campo("clase_vidrio", "Clase del vidrio frente a impacto (p. ej. 1(B)1; vacío: sin declarar)",
                           cuando=lambda v: v.get("type") != "gap"))
    if familia == "muro":
        fachada = lambda v: v.get("wall_category") == "fachada"
        lista += [Campo("reaccion_fuego", "Reacción al fuego de la fachada (p. ej. B-s3,d0; vacío: sin declarar)",
                        cuando=fachada),
                  Campo("reaccion_camara", "Reacción al fuego del aislamiento de la cámara ventilada (vacío: sin cámara)",
                        cuando=fachada)]
    lista += campos_acusticos(familia)
    return lista


AC_TEXTO = ("sistema", "referencia", "condicion_fachada", "trasdosado_una_cara", "entrevigado_eps")


def campos_acusticos(familia):
    """Datos acústicos de la tipología (DB-HR), con la clave «ac_» en la ficha y en la línea de órdenes.

    Solo se preguntan si se marca «ac_declarar»; desmarcarlo los oculta, pero no los borra."""
    from . import acustica as AC

    if not AC.CAMPOS.get(familia):
        return []
    lista = [Campo("ac_declarar", "Declarar datos acústicos (DB-HR)", "logico")]
    declarar = lambda v: bool(v.get("ac_declarar"))   # noqa: E731
    for clave in AC.CAMPOS.get(familia, ()):
        if familia == "hueco" and clave == "RA_tr_dBA":
            titulo = "RA,tr de la ventana con su caja de persiana y aireador (dBA; Sin_fijar: sin declarar)"
        elif familia == "hueco" and clave == "RA_dBA":
            titulo = "RA de la puerta (dBA; Sin_fijar: sin declarar)"
        else:
            titulo = AC.TITULOS[clave]
        if clave in AC.OPCIONES:
            lista.append(Campo("ac_" + clave, titulo, "opcion", AC.OPCIONES[clave], cuando=declarar))
        elif clave == "referencia":
            lista.append(Campo("ac_" + clave, titulo, cuando=declarar))
        else:
            minimo, maximo = AC.NUMERICAS[clave]
            lista.append(Campo("ac_" + clave, titulo, "opcional", minimo=minimo, maximo=maximo, cuando=declarar))
    return lista


def planos_de(familia, tipo):
    """Valores planos de la ficha para una tipología (o los de una nueva)."""
    planos = {"name": tipo.get("name", ""), "descripcion": tipo.get("descripcion", "")}
    from .acustica import CAMPOS

    acustica = tipo.get("acustica") or {}
    if CAMPOS.get(familia):
        planos["ac_declarar"] = bool(acustica)
    for clave in CAMPOS.get(familia, ()):
        planos["ac_" + clave] = acustica.get(clave, "" if clave in AC_TEXTO else None)
    if familia != "cubierta":
        planos["resistencia_fuego"] = tipo.get("resistencia_fuego", "")
    if familia == "muro":
        planos.update(wall_category=tipo.get("wall_category", "fachada"), capas=capas_texto(tipo.get("layers")),
                      reaccion_fuego=tipo.get("reaccion_fuego", ""), reaccion_camara=tipo.get("reaccion_camara", ""))
    elif familia == "hueco":
        valores = tipo.get("values") or {}
        planos["type"] = tipo.get("type", "window")
        planos["clase_vidrio"] = tipo.get("clase_vidrio", "")
        for clave in ("width", "height", "sill", "he_uh"):
            planos[clave] = valores.get(clave)
        for clave in ("frame_material", "glass_material"):
            planos[clave] = valores.get(clave, "")
    elif familia == "pilar":
        base = T.normalizar("pilar", {"name": "—", **tipo})
        planos.update({k: base[k] for k in ("shape", "width", "depth", "radius", "material", "cover",
                                             "insulation_mode", "insulation_thickness")})
    else:
        planos.update(capas=capas_texto(tipo.get("layers")), thickness=tipo.get("thickness", 0.30),
                      material=tipo.get("material", "Sin definir"))
        if familia == "forjado":
            planos["slab_kind"] = tipo.get("slab_kind", "forjado")
    return planos


def tipo_de(familia, planos, base=None):
    """Tipología validada desde los valores de la ficha; conserva id y campos no editados de ``base``."""
    tipo = deepcopy(base or {})
    tipo.update(name=str(planos.get("name") or "").strip(), descripcion=str(planos.get("descripcion") or ""))
    if familia == "muro":
        tipo.update(wall_category=planos["wall_category"], layers=leer_capas(planos.get("capas")))
        tipo.pop("thickness", None)
    elif familia == "hueco":
        tipo["type"] = planos["type"]
        valores = tipo.setdefault("values", {})
        for clave in ("width", "height", "sill", "he_uh"):
            if planos.get(clave) is None:
                valores.pop(clave, None)
            else:
                valores[clave] = planos[clave]
        for clave in ("frame_material", "glass_material"):
            if planos.get(clave):
                valores[clave] = planos[clave]
            else:
                valores.pop(clave, None)
    elif familia == "pilar":
        tipo.update({k: planos[k] for k in ("shape", "width", "depth", "radius", "material", "cover",
                                            "insulation_mode", "insulation_thickness") if k in planos})
    else:
        capas = leer_capas(planos.get("capas"))
        tipo["layers"] = capas
        if capas:
            tipo.pop("thickness", None)
            tipo.pop("material", None)
        else:
            tipo.update(thickness=planos["thickness"], material=planos.get("material") or "Sin definir")
        if familia == "forjado":
            tipo["slab_kind"] = planos["slab_kind"]
    if not tipo.get("descripcion"):
        tipo.pop("descripcion", None)
    from .acustica import CAMPOS

    if planos.get("ac_declarar") and any("ac_" + c in planos for c in CAMPOS.get(familia, ())):
        acustica = dict(tipo.get("acustica") or {})
        for clave in CAMPOS.get(familia, ()):
            if "ac_" + clave in planos:
                acustica[clave] = planos["ac_" + clave]
        tipo["acustica"] = {k: v for k, v in acustica.items() if v not in (None, "")}
    for clave in ("resistencia_fuego", "reaccion_fuego", "reaccion_camara", "clase_vidrio"):
        if clave in planos:
            tipo[clave] = str(planos[clave] or "").strip()
        if not tipo.get(clave):
            tipo.pop(clave, None)
    try:
        return T.normalizar(familia, tipo)
    except ValueError as error:
        raise ErrorValidacionCampo(str(error)) from error


# --- Transacción e informe ------------------------------------------------------

def transaccion(valores, dibujo, familias, *, actualizar=True, incluir_modificados=False, asignaciones=()):
    """(parámetros nuevos, órdenes de edición, avisos) de guardar ``familias``.

    ``valores`` son los parámetros actuales del dibujo. Con ``actualizar``, cada
    tipología cuyo contenido cambia se lleva a sus elementos (los retocados a
    mano solo con ``incluir_modificados``). ``asignaciones`` son pares
    (entidad, id de tipología) que vinculan elementos concretos; prevalecen
    sobre la actualización del mismo elemento.
    """
    nuevos = T.a_proyecto(valores, familias)
    ordenes, avisos, tocadas = [], [], set()
    asignadas = {}
    for entidad, ident in asignaciones:
        asignadas[entidad.dxf.handle] = (entidad, ident)
    for familia in ORDEN_FAMILIAS:
        anteriores = {t["id"]: t for t in T.lista(valores, familia)}
        actuales = {t["id"]: t for t in T.lista(nuevos, familia)}
        for entidad, ident in [a for a in asignadas.values()
                               if T.FAMILIA_DE_KIND.get((_meta(a[0]) or {}).get("kind")) == familia]:
            tipo = actuales.get(ident)
            if tipo is None:
                avisos.append(f"{T.FAMILIAS[familia][0]}: tipología no encontrada para asignar")
                continue
            try:
                ordenes.append(T.cambio_elemento(familia, entidad, tipo))
                tocadas.add(entidad.dxf.handle)
            except ValueError as error:
                avisos.append(f"{tipo['name']}: {error}")
        if not actualizar:
            continue
        for ident, tipo in actuales.items():
            anterior = anteriores.get(ident)
            if anterior is None or T.valores_de(familia, anterior) == T.valores_de(familia, tipo):
                continue
            cambios, problemas = T.cambios_propagar(valores, dibujo, familia, {**tipo, "id": ident},
                                                    solo_vinculados=not incluir_modificados)
            avisos += problemas
            for orden in cambios:
                manejador = _manejador(orden)
                if manejador not in tocadas:
                    ordenes.append(orden)
                    tocadas.add(manejador)
    return nuevos, ordenes, avisos


def _meta(entidad):
    from .architectural import metadata

    return metadata(entidad)


def _manejador(orden):
    entidad = getattr(orden, "entity", None)
    return entidad.dxf.handle if entidad is not None else getattr(orden, "handle", id(orden))


def aplicar(ctx, nuevos, ordenes):
    """Parámetros y ediciones en un solo Deshacer."""
    from .parameters_arq import SetArchitecturalDefaults, guardar_parametros

    if not ordenes:
        guardar_parametros(ctx, nuevos)
        return
    from core.commands import CompositeCommand

    from .transactions import apply_architectural_change

    apply_architectural_change(ctx, CompositeCommand("ARQ TIPOLOGIAS", [SetArchitecturalDefaults(nuevos), *ordenes]))


def informe(valores, dibujo):
    """Líneas del resumen de tipologías del dibujo."""
    cuenta, huerfanos = T.recuento(valores, dibujo)
    sin = {}
    for familia, _entidad, registro in T.elementos(dibujo):
        if T.estado(valores, familia, registro)["estado"] == "sin":
            sin[familia] = sin.get(familia, 0) + 1
    lineas = []
    for familia, (titulo, _clave, _kind) in T.FAMILIAS.items():
        tipos = T.lista(valores, familia)
        extra = []
        if sin.get(familia):
            extra.append(f"{sin[familia]} sin tipología")
        if huerfanos.get(familia):
            extra.append(f"{huerfanos[familia]} con tipología borrada")
        lineas.append(f"{titulo}: {len(tipos)} tipologías" + (f" ({'; '.join(extra)})" if extra else ""))
        for tipo in tipos[:LISTA_MAXIMA]:
            celda = cuenta.get((familia, tipo["id"]), {"vinculado": 0, "modificado": 0})
            retocados = f", {celda['modificado']} retocados" if celda["modificado"] else ""
            lineas.append(f"  · {tipo['name']}: {T.resumen(familia, tipo)} — "
                          f"{celda['vinculado'] + celda['modificado']} elementos{retocados}")
    return lineas


def seleccion_actual(ctx):
    """Entidades seleccionadas en IngeCAD (``ToolController.selected_entities``); [] sin ventana."""
    servicios = getattr(ctx, "services", None)
    seleccionadas = getattr(servicios, "selected_entities", None)
    return list(seleccionadas()) if callable(seleccionadas) else []


def familia_de_seleccion(seleccion, documento):
    """(familia, [entidades BIM]) de una selección homogénea; ValueError si no lo es."""
    from .arq_properties import resolve_arch_entity

    fuentes = {}
    for entidad in seleccion or ():
        fuente, _motivo = resolve_arch_entity(documento, entidad)
        familia = T.FAMILIA_DE_KIND.get((_meta(fuente) or {}).get("kind")) if fuente is not None else None
        if familia is not None and not (_meta(fuente) or {}).get("cabinet"):
            fuentes[fuente.dxf.handle] = (familia, fuente)
    familias = {f for f, _e in fuentes.values()}
    if not fuentes:
        raise ValueError("la selección no tiene muros, huecos, pilares, forjados ni cubiertas")
    if len(familias) != 1:
        raise ValueError("la selección mezcla familias; seleccione elementos de una sola")
    return familias.pop(), [e for _f, e in fuentes.values()]


def desfasados_de(valores, dibujo):
    """[(familia, entidad, tipología)] de los elementos que difieren de su tipología, muros primero."""
    salida = []
    for familia, entidad, registro in T.elementos(dibujo):
        info = T.estado(valores, familia, registro)
        if info["estado"] == "modificado":
            salida.append((familia, entidad, info["tipologia"]))
    return sorted(salida, key=lambda f: ORDEN_FAMILIAS.index(f[0]))


def exportar(valores, ruta=None):
    """Guarda las tipologías del dibujo en la biblioteca de usuario (sustituye por nombre)."""
    combinada, informe_ = T.combinar(T.leer_biblioteca(ruta), T.de_proyecto(valores), sustituir=True)
    return T.escribir_biblioteca(combinada, ruta), informe_


def importar(valores, ruta=None, *, sustituir=False):
    """(parámetros nuevos, informe) con las tipologías de la biblioteca de usuario añadidas."""
    combinada, informe_ = T.combinar(T.de_proyecto(valores), T.leer_biblioteca(ruta), sustituir=sustituir)
    return T.a_proyecto(valores, combinada), informe_


def _texto_informe(informe_):
    partes = [f"{informe_['añadidas']} añadidas"]
    if informe_["sustituidas"]:
        partes.append(f"{informe_['sustituidas']} sustituidas")
    if informe_["conservadas"]:
        partes.append(f"{len(informe_['conservadas'])} ya existían y se conservan")
    return ", ".join(partes)


# --- Ficha ----------------------------------------------------------------------

def _formulario_tipo(padre, familia, planos):
    """Subficha de una tipología: devuelve el dict normalizado o None si se cancela."""
    from PySide6.QtWidgets import (
        QCheckBox,
        QComboBox,
        QDialog,
        QDialogButtonBox,
        QFormLayout,
        QLineEdit,
        QMessageBox,
        QVBoxLayout,
    )

    cuadro = QDialog(padre)
    cuadro.setWindowTitle(f"Tipología — {T.FAMILIAS[familia][0]}")
    disposicion = QVBoxLayout(cuadro)
    forma = QFormLayout()
    disposicion.addLayout(forma)
    controles = {}
    lista = campos_familia(familia)
    for campo in lista:
        if campo.tipo == "opcion":
            control = QComboBox()
            for etiqueta, valor in campo.opciones_de(planos):
                control.addItem(etiqueta, valor)
            control.setCurrentIndex(max(0, control.findData(planos.get(campo.clave))))
        elif campo.tipo == "logico":
            control = QCheckBox()
            control.setChecked(bool(planos.get(campo.clave)))
        else:
            control = QLineEdit(campo.mostrar(planos.get(campo.clave), planos))
            if campo.tipo == "opcional":
                control.setPlaceholderText("Sin fijar")
        controles[campo.clave] = control
        forma.addRow(campo.titulo, control)

    def visibles(*_):
        """Muestra los datos acústicos solo con la casilla marcada; los demás campos, siempre."""
        marcada = "ac_declarar" in controles and controles["ac_declarar"].isChecked()
        for campo in lista:
            if campo.clave.startswith("ac_") and campo.clave != "ac_declarar":
                forma.setRowVisible(controles[campo.clave], marcada)
    for campo in lista:
        if campo.tipo == "logico":
            controles[campo.clave].toggled.connect(visibles)
    visibles()
    botones = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    botones.accepted.connect(cuadro.accept)
    botones.rejected.connect(cuadro.reject)
    disposicion.addWidget(botones)
    while cuadro.exec() == QDialog.Accepted:
        salida = dict(planos)
        try:
            for campo in lista:
                control = controles[campo.clave]
                if campo.tipo == "opcion":
                    salida[campo.clave] = control.currentData()
                    continue
                if campo.tipo == "logico":
                    salida[campo.clave] = control.isChecked()
                    continue
                texto = control.text().strip()
                if campo.tipo == "texto":
                    salida[campo.clave] = texto
                elif not texto and campo.tipo == "opcional":
                    salida[campo.clave] = None
                elif texto or campo.visible(salida):
                    salida[campo.clave] = campo.leer(texto, salida)
            return salida
        except ValueError as error:
            QMessageBox.warning(cuadro, "TIPOLOGIAS", str(error))
    return None


def ficha(ctx, valores, documento):
    """Ficha TIPOLOGIAS; devuelve (familias, opciones) o None si se cancela."""
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QCheckBox,
        QComboBox,
        QDialog,
        QHBoxLayout,
        QInputDialog,
        QMessageBox,
        QPushButton,
        QTableWidget,
        QTableWidgetItem,
    )

    from .bim_dialogs import crear_dialogo as _dialog

    cuadro, disposicion, botones = _dialog(
        ctx, "ARQBIM-CTEX — Tipologías",
        "Defina las tipologías antes de modelar y asígnelas a los elementos. "
        "«Exportar» las guarda en su biblioteca para el próximo proyecto.")
    familias = T.de_proyecto(valores)
    asignaciones = []
    selector = QComboBox()
    for familia, (titulo, _c, _k) in T.FAMILIAS.items():
        selector.addItem(titulo, familia)
    disposicion.addWidget(selector)
    tabla = QTableWidget(0, 4)
    tabla.setHorizontalHeaderLabels(["Nombre", "Resumen", "Elementos", "Retocados"])
    tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
    tabla.setSelectionMode(QAbstractItemView.SingleSelection)
    tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tabla.horizontalHeader().setStretchLastSection(True)
    disposicion.addWidget(tabla)
    fila_botones = QHBoxLayout()
    disposicion.addLayout(fila_botones)
    acciones = {}
    for clave, texto in (("nueva", "Nueva…"), ("editar", "Editar…"), ("duplicar", "Duplicar"),
                         ("eliminar", "Eliminar"), ("desde", "Desde la selección…"),
                         ("asignar", "Asignar a la selección"), ("importar", "Importar de mi biblioteca"),
                         ("exportar", "Exportar a mi biblioteca")):
        acciones[clave] = QPushButton(texto)
        if clave not in ("importar", "exportar"):
            fila_botones.addWidget(acciones[clave])
    fila_biblioteca = QHBoxLayout()
    fila_biblioteca.addWidget(acciones["importar"])
    fila_biblioteca.addWidget(acciones["exportar"])
    disposicion.addLayout(fila_biblioteca)
    actualizar = QCheckBox("Al aceptar, actualizar los elementos de las tipologías modificadas")
    actualizar.setChecked(True)
    retocados = QCheckBox("Incluir los elementos retocados a mano")
    disposicion.addWidget(actualizar)
    disposicion.addWidget(retocados)
    disposicion.addWidget(botones)

    def familia():
        return selector.currentData()

    def actual():
        fila = tabla.currentRow()
        tipos = familias[familia()]
        return fila if 0 <= fila < len(tipos) else None

    def refrescar():
        cuenta, _huerfanos = T.recuento(valores, documento.doc)
        tipos = familias[familia()]
        tabla.setRowCount(len(tipos))
        for fila, tipo in enumerate(tipos):
            celda = cuenta.get((familia(), tipo["id"]), {"vinculado": 0, "modificado": 0})
            textos = (tipo["name"], T.resumen(familia(), tipo),
                      str(celda["vinculado"] + celda["modificado"]), str(celda["modificado"]))
            for columna, texto in enumerate(textos):
                tabla.setItem(fila, columna, QTableWidgetItem(texto))
        tabla.resizeColumnsToContents()

    def guardar_tipo(tipo, fila=None):
        tipos = familias[familia()]
        resto = [t for i, t in enumerate(tipos) if i != fila]
        try:
            T.validar_familia(familia(), resto + [tipo])
        except ValueError as error:
            QMessageBox.warning(cuadro, "TIPOLOGIAS", str(error))
            return False
        if fila is None:
            tipos.append(tipo)
        else:
            tipos[fila] = tipo
        refrescar()
        return True

    def nueva():
        planos = _formulario_tipo(cuadro, familia(), planos_de(familia(), {}))
        if planos is not None:
            try:
                guardar_tipo(tipo_de(familia(), planos))
            except ValueError as error:
                QMessageBox.warning(cuadro, "TIPOLOGIAS", str(error))

    def editar():
        fila = actual()
        if fila is None:
            return
        base = familias[familia()][fila]
        planos = _formulario_tipo(cuadro, familia(), planos_de(familia(), base))
        if planos is not None:
            try:
                guardar_tipo(tipo_de(familia(), planos, base), fila)
            except ValueError as error:
                QMessageBox.warning(cuadro, "TIPOLOGIAS", str(error))

    def duplicar():
        import uuid

        fila = actual()
        if fila is None:
            return
        copia = {**deepcopy(familias[familia()][fila]), "id": uuid.uuid4().hex}
        nombre = copia['name']
        nombres = {tipo['name'].strip().casefold() for tipo in familias[familia()]}
        numero = 1
        while True:
            copia['name'] = nombre + (' (copia)' if numero == 1 else f' (copia {numero})')
            if copia['name'].casefold() not in nombres:
                break
            numero += 1
        guardar_tipo(T.normalizar(familia(), copia))

    def eliminar():
        fila = actual()
        if fila is None:
            return
        tipo = familias[familia()][fila]
        celda = T.recuento(valores, documento.doc)[0].get((familia(), tipo["id"]))
        if celda and QMessageBox.question(
                cuadro, "TIPOLOGIAS",
                f"«{tipo['name']}» tiene {sum(celda.values())} elementos: quedarán con la tipología "
                "borrada (sus valores no cambian). ¿Eliminarla?") != QMessageBox.Yes:
            return
        del familias[familia()][fila]
        refrescar()

    def desde():
        try:
            fam, entidades = familia_de_seleccion(seleccion_actual(ctx), documento)
        except ValueError as error:
            QMessageBox.information(cuadro, "TIPOLOGIAS", f"Desde la selección: {error}.")
            return
        if len(entidades) != 1:
            QMessageBox.information(cuadro, "TIPOLOGIAS", "Desde la selección: seleccione un solo elemento.")
            return
        nombre, aceptado = QInputDialog.getText(cuadro, "TIPOLOGIAS", "Nombre de la nueva tipología:")
        if not aceptado:
            return
        seleccionar_dato(selector, fam)
        try:
            tipo = T.desde_elemento(fam, _meta(entidades[0]), nombre)
        except (ValueError, KeyError) as error:
            QMessageBox.warning(cuadro, "TIPOLOGIAS", str(error))
            return
        if guardar_tipo(tipo):
            asignaciones.append((entidades[0], tipo["id"]))

    def asignar():
        fila = actual()
        if fila is None:
            return
        try:
            fam, entidades = familia_de_seleccion(seleccion_actual(ctx), documento)
        except ValueError as error:
            QMessageBox.information(cuadro, "TIPOLOGIAS", f"Asignar: {error}.")
            return
        if fam != familia():
            QMessageBox.information(cuadro, "TIPOLOGIAS", "Asignar: la selección es de otra familia.")
            return
        ident = familias[fam][fila]["id"]
        asignaciones.extend((e, ident) for e in entidades)
        QMessageBox.information(cuadro, "TIPOLOGIAS",
                                f"Se asignará a {len(entidades)} elementos al aceptar.")

    def importar_():
        nonlocal familias
        try:
            combinada, informe_ = T.combinar(familias, T.leer_biblioteca())
        except ValueError as error:
            QMessageBox.warning(cuadro, "TIPOLOGIAS", str(error))
            return
        familias = combinada
        refrescar()
        QMessageBox.information(cuadro, "TIPOLOGIAS", "Importar: " + _texto_informe(informe_) + ".")

    def exportar_():
        try:
            combinada, informe_ = T.combinar(T.leer_biblioteca(), familias, sustituir=True)
            ruta = T.escribir_biblioteca(combinada)
        except (ValueError, OSError) as error:
            QMessageBox.warning(cuadro, "TIPOLOGIAS", str(error))
            return
        QMessageBox.information(cuadro, "TIPOLOGIAS", f"Exportar a {ruta}: {_texto_informe(informe_)}.")

    for clave, funcion in (("nueva", nueva), ("editar", editar), ("duplicar", duplicar),
                           ("eliminar", eliminar), ("desde", desde), ("asignar", asignar),
                           ("importar", importar_), ("exportar", exportar_)):
        acciones[clave].clicked.connect(funcion)
    tabla.doubleClicked.connect(editar)
    selector.currentIndexChanged.connect(refrescar)
    refrescar()
    if cuadro.exec() != QDialog.Accepted:
        return None
    return familias, {"actualizar": actualizar.isChecked(), "incluir_modificados": retocados.isChecked(),
                      "asignaciones": asignaciones}


# --- Órdenes --------------------------------------------------------------------

OPCIONES = ("Lista", "Nueva", "Editar", "Borrar", "Desde", "Asignar", "Actualizar", "Importar", "Exportar")


class TipologiasTool(PreguntasTexto, Tool):
    name = "TIPOLOGIAS"
    solo_texto = False

    def start(self):
        self.name = type(self).name
        self._campos_texto = None
        if self.solo_texto:
            self.ctx = ContextoLinea(self.ctx)
        from .bim_dialogs import available

        if not self.solo_texto and available(self.ctx):
            self._ficha()
            return
        self._informe()
        self._preguntar()

    # comunes
    def _documento(self):
        return require_document(self.ctx)

    def _valores(self):
        from .parameters_arq import load_defaults

        return load_defaults(self._documento())

    def _informe(self):
        try:
            for linea in informe(self._valores(), self._documento().doc):
                self.ctx.echo(f"{self.name}: {linea}" if not linea.startswith("  ") else linea)
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")

    def _preguntar(self):
        self.prompt(f"{self.name} [{'/'.join(OPCIONES)}] <Salir>:")

    def _guardar(self, familias, **opciones):
        valores = self._valores()
        nuevos, ordenes, avisos = transaccion(valores, self._documento().doc, familias, **opciones)
        aplicar(self.ctx, nuevos, ordenes)
        if ordenes:
            self.ctx.echo(f"{self.name}: tipologías guardadas; {len(ordenes)} elementos actualizados.")
        for aviso in avisos:
            self.ctx.echo(f"  · sin cambiar {aviso}")

    def _ficha(self):
        from PySide6.QtWidgets import QMessageBox

        documento = self._documento()
        valores = self._valores()
        resultado = ficha(self.ctx, valores, documento)
        if resultado is not None:
            familias, opciones = resultado
            try:
                self._guardar(familias, **opciones)
            except ValueError as error:
                QMessageBox.warning(None, self.name, str(error))
        self.ctx.finish()

    # línea de órdenes
    def on_enter(self):
        if self._campos_texto is not None:
            return super().on_enter()
        self.ctx.finish()
        return True

    def on_option(self, texto):
        if self._campos_texto is not None:
            return super().on_option(texto)
        palabra = str(texto).strip().casefold()
        opcion = next((o for o in OPCIONES if o.casefold() == palabra or o.casefold().startswith(palabra)), None)
        if not palabra or opcion is None:
            return False
        try:
            getattr(self, "_op_" + opcion.casefold())()
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self._preguntar()
        return True

    def _volver(self):
        self._campos_texto = None
        self._preguntar()

    def _op_lista(self):
        self._informe()
        self._preguntar()

    def _elegir(self, siguiente, *, con_tipo=True):
        """Pregunta la familia (y la tipología) y llama a ``siguiente(familia, tipo)``."""
        valores = self._valores()
        campos = [Campo("familia", "Familia", "opcion",
                        tuple((titulo, f) for f, (titulo, _c, _k) in T.FAMILIAS.items()))]
        if con_tipo:
            campos.append(Campo("tipo", "Tipología", "opcion",
                                lambda v: tuple((t["name"], t["id"]) for t in T.lista(valores, v["familia"]))))

        def cambiar(clave, valor, candidata):
            if clave == "familia" and con_tipo:
                tipos = T.lista(valores, valor)
                if not tipos:
                    raise ErrorValidacionCampo(f"{T.FAMILIAS[valor][0]}: sin tipologías", clave="familia")
                candidata["tipo"] = tipos[0]["id"]

        def aceptar(planos):
            tipo = next((t for t in T.lista(valores, planos["familia"]) if t["id"] == planos.get("tipo")), None)
            siguiente(planos["familia"], tipo)

        inicial = {"familia": "muro"}
        if con_tipo:
            inicial["tipo"] = next(iter(T.lista(valores, "muro")), {}).get("id")
        self.preguntar(campos, inicial, aceptar, cambiar)

    def _op_nueva(self):
        def campos_de(familia, _tipo):
            def aceptar(planos):
                familias = T.de_proyecto(self._valores())
                familias[familia] = familias[familia] + [tipo_de(familia, planos)]
                self._validar(familia, familias)
                self._guardar(familias, actualizar=False)
                self._volver()

            self.preguntar(campos_familia(familia), planos_de(familia, {}), aceptar)

        self._elegir(campos_de, con_tipo=False)

    def _op_editar(self):
        def campos_de(familia, tipo):
            def aceptar(planos):
                familias = T.de_proyecto(self._valores())
                familias[familia] = [tipo_de(familia, planos, tipo) if t["id"] == tipo["id"] else t
                                     for t in familias[familia]]
                self._validar(familia, familias)
                self._guardar(familias)
                self._volver()

            self.preguntar(campos_familia(familia), planos_de(familia, tipo), aceptar)

        self._elegir(campos_de)

    def _op_borrar(self):
        def borrar(familia, tipo):
            familias = T.de_proyecto(self._valores())
            familias[familia] = [t for t in familias[familia] if t["id"] != tipo["id"]]
            self._guardar(familias, actualizar=False)
            self.ctx.echo(f"{self.name}: «{tipo['name']}» borrada; sus elementos conservan los valores.")
            self._volver()

        self._elegir(borrar)

    def _validar(self, familia, familias):
        try:
            T.validar_familia(familia, familias[familia])
        except ValueError as error:
            raise ErrorValidacionCampo(str(error), clave="name") from error

    def selection_prompt(self):
        return f"{self.name}: designe los elementos de una sola familia:"

    def _con_seleccion(self, accion):
        """Usa la selección previa o pide «designe» a IngeCAD y sigue en ``on_selection``."""
        entidades = seleccion_actual(self.ctx)
        if entidades:
            accion(entidades)
            return
        pedir = getattr(getattr(self.ctx, "services", None), "request_selection", None)
        if not callable(pedir):
            raise ValueError("seleccione antes los elementos")
        self._tras_seleccion = accion
        pedir()

    def on_selection(self, entidades):
        accion, self._tras_seleccion = getattr(self, "_tras_seleccion", None), None
        if accion is None:
            return
        try:
            accion(list(entidades))
        except ValueError as error:
            self.ctx.echo(f"{self.name}: {error}")
            self._preguntar()

    def _op_desde(self):
        self._con_seleccion(self._desde)

    def _desde(self, seleccion):
        familia, entidades = familia_de_seleccion(seleccion, self._documento())
        if len(entidades) != 1:
            raise ValueError("Desde: designe un solo elemento")

        def aceptar(planos):
            familias = T.de_proyecto(self._valores())
            tipo = T.desde_elemento(familia, _meta(entidades[0]), planos["name"])
            familias[familia] = familias[familia] + [tipo]
            self._validar(familia, familias)
            self._guardar(familias, actualizar=False, asignaciones=[(entidades[0], tipo["id"])])
            self._volver()

        self.preguntar([Campo("name", "Nombre de la nueva tipología")], {"name": ""}, aceptar)

    def _op_asignar(self):
        self._con_seleccion(self._asignar)

    def _asignar(self, seleccion):
        familia, entidades = familia_de_seleccion(seleccion, self._documento())
        valores = self._valores()
        tipos = T.lista(valores, familia)
        if not tipos:
            raise ValueError(f"{T.FAMILIAS[familia][0]}: defina antes una tipología")

        def aceptar(planos):
            self._guardar(T.de_proyecto(valores), actualizar=False,
                          asignaciones=[(e, planos["tipo"]) for e in entidades])
            self._volver()

        self.preguntar([Campo("tipo", f"Tipología para {len(entidades)} elementos", "opcion",
                              tuple((t["name"], t["id"]) for t in tipos))],
                       {"tipo": tipos[0]["id"]}, aceptar)

    def _op_actualizar(self):
        valores = self._valores()
        desfasados = desfasados_de(valores, self._documento().doc)
        if not desfasados:
            self.ctx.echo(f"{self.name}: todos los elementos coinciden con su tipología.")
            self._preguntar()
            return

        def aceptar(planos):
            if not planos["aplicar"]:
                self._volver()
                return
            ordenes, avisos = [], []
            for familia, entidad, tipo in desfasados:
                try:
                    ordenes.append(T.cambio_elemento(familia, entidad, tipo))
                except ValueError as error:
                    avisos.append(f"{tipo['name']}: {error}")
            aplicar(self.ctx, valores, ordenes)
            self.ctx.echo(f"{self.name}: {len(ordenes)} elementos puestos al día con su tipología.")
            for aviso in avisos:
                self.ctx.echo(f"  · sin cambiar {aviso}")
            self._volver()

        self.preguntar([Campo("aplicar", f"{len(desfasados)} elementos difieren de su tipología. ¿Aplicarla?",
                              "logico")], {"aplicar": True}, aceptar)

    def _op_importar(self):
        nuevos, informe_ = importar(self._valores())
        from .parameters_arq import guardar_parametros

        guardar_parametros(self.ctx, nuevos)
        self.ctx.echo(f"{self.name}: importadas de {T.ruta_biblioteca()}: {_texto_informe(informe_)}.")
        for nombre in informe_["conservadas"][:LISTA_MAXIMA]:
            self.ctx.echo(f"  · se conserva la del dibujo: {nombre}")
        self._preguntar()

    def _op_exportar(self):
        ruta, informe_ = exportar(self._valores())
        self.ctx.echo(f"{self.name}: guardadas en {ruta}: {_texto_informe(informe_)}.")
        self._preguntar()


class TipologiasTexto(TipologiasTool):
    name = "-TIPOLOGIAS"
    solo_texto = True
