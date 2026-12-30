# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: controles térmicos de la ficha existente y campos equivalentes de texto.
from .controles import seleccionar_dato
from . import he_huecos

TITULOS = {
    "he_envolvente": "Pertenece a la envolvente térmica",
    "he_uh": "Uh declarada del conjunto (W/m²K)",
    "he_clase_aire": "Clase de aire (con cajón si existe)",
    "he_fraccion_vidrio": "Fracción semitransparente de puerta (0 a 1)",
    "he_g_vidrio": "g del vidrio sin protección (0 a 1)",
    "he_proteccion": "Protección móvil",
    "he_g_protegido": "g conjunto vidrio y protección activa",
    "he_obstaculo": "Obstáculos externos",
    "he_fsh": "Fsh conjunto justificado (0 a 1)",
    "he_voladizo_vuelo": "Voladizo L desde centro del vidrio (m)",
    "he_voladizo_separacion": "Voladizo D sobre el hueco (m)",
    "he_referencia": "Referencia de prestaciones y sombra",
}


def opciones(clave):
    if clave == "he_clase_aire":
        return [("Sin declarar", 0)] + [(str(numero), numero) for numero in range(1, 5)]
    return he_huecos.OPCIONES.get(clave)


def campos_proyecto():
    from .higrotermia import ZONAS
    from .linea_campos import Campo
    from .perfiles import TERMICO, incluye, perfil_activo

    def visible(_datos):
        return incluye(perfil_activo(), TERMICO)

    return [
        Campo(
            "zona_cte",
            "Zona de invierno",
            "opcion",
            tuple([("Sin fijar", "")] + [(zona, zona) for zona in ZONAS]),
            cuando=visible,
        ),
        Campo(
            "severidad_verano",
            "Severidad de verano",
            "opcion",
            tuple([("Sin fijar", None)] + [(str(numero), numero) for numero in range(1, 5)]),
            cuando=visible,
        ),
        Campo(
            "g_objetivo",
            "g objetivo del proyecto (no es el qsol,jul del CTE)",
            "opcional",
            minimo=0,
            maximo=1,
            decimales=None,
            cuando=visible,
        ),
    ]


def campos_texto():
    from .linea_campos import Campo
    from .perfiles import TERMICO, incluye, perfil_activo

    def visible(datos):
        return (
            incluye(perfil_activo(), TERMICO)
            and datos["type"] != "gap"
            and not datos.get("cabinet")
        )

    campos = []
    for clave, titulo in TITULOS.items():
        elecciones = opciones(clave)
        if elecciones:
            campo = Campo(clave, titulo, "opcion", tuple(elecciones), cuando=visible)
        elif clave == "he_referencia":
            campo = Campo(clave, titulo, cuando=visible)
        else:
            maximo = (
                1
                if clave in ("he_fraccion_vidrio", "he_g_vidrio", "he_g_protegido", "he_fsh")
                else None
            )
            campo = Campo(
                clave,
                titulo + " (sin_fijar = desconocido)",
                "opcional",
                minimo=0,
                maximo=maximo,
                cuando=visible,
                decimales=None,
            )
        campos.append(campo)
    return campos


def construir(ctx, registro):
    """Devuelve un panel integrado, sin abrir otra ventana ni copiar la lógica HE."""
    from PySide6.QtWidgets import QComboBox, QFormLayout, QGroupBox, QLabel, QLineEdit

    from . import he_envolvente
    from .compat import require_document
    from .parameters_arq import DEFAULTS, general_options

    general = DEFAULTS["general"]
    modelo = None
    motivo = "No hay dibujo activo"
    try:
        documento = require_document(ctx)
    except (RuntimeError, ValueError, AttributeError):
        documento = None
    if documento is not None:
        general = general_options(documento)
        try:
            from .unidades_exportacion import exigir_metros

            exigir_metros(documento.doc, "Ficha DB-HE")
            modelo = he_envolvente.preparar(documento.doc)
        except ValueError as error:
            motivo = str(error)
    grupo = QGroupBox("DB-HE 1 · Hueco de la envolvente")
    formulario = QFormLayout(grupo)
    controles = {}
    campos = campos_texto()
    for campo in campos:
        if campo.tipo == "opcion":
            control = QComboBox()
            for titulo, valor in campo.opciones:
                control.addItem(titulo, valor)
        else:
            control = QLineEdit()
            if campo.tipo == "opcional":
                control.setPlaceholderText("Sin declarar")
        formulario.addRow(TITULOS[campo.clave], control)
        controles[campo.clave] = control
    resultado = QLabel()
    resultado.setWordWrap(True)
    formulario.addRow(resultado)
    controles["resultado"] = resultado

    def cargar(datos):
        valores = he_huecos.validar(datos)
        for campo in campos:
            control = controles[campo.clave]
            bloqueado = control.blockSignals(True)
            valor = valores[campo.clave]
            if campo.tipo == "opcion":
                seleccionar_dato(control, valor)
            else:
                control.setText("" if valor is None else str(valor))
            control.blockSignals(bloqueado)

    def leer():
        datos = {}
        for campo in campos:
            control = controles[campo.clave]
            if campo.tipo == "opcion":
                valor = control.currentData()
            elif campo.tipo == "opcional" and not control.text().strip():
                valor = None
            else:
                valor = campo.leer(control.text())
            datos[campo.clave] = valor
        return he_huecos.validar(datos)

    def actualizar(datos):
        visibles = {
            "he_fraccion_vidrio": datos.get("type") == "door",
            "he_g_protegido": datos.get("he_proteccion") != "ninguna",
            "he_fsh": datos.get("he_obstaculo") == "declarado",
            "he_voladizo_vuelo": datos.get("he_obstaculo") == "voladizo",
            "he_voladizo_separacion": datos.get("he_obstaculo") == "voladizo",
        }
        for clave, visible in visibles.items():
            controles[clave].setVisible(visible)
            formulario.labelForField(controles[clave]).setVisible(visible)
        try:
            geometria = (
                he_envolvente.contexto(datos, modelo, general) if modelo else {"motivo": motivo}
            )
            salida = he_huecos.comprobar(datos, general, geometria=geometria)
            detalle = ""
            if geometria.get("retranqueo") is not None:
                detalle = (
                    f"\nOrientación {geometria['orientacion']}; "
                    f"R del vidrio = {geometria['retranqueo']:g} m"
                )
            if geometria.get("sombra"):
                sombra = geometria["sombra"]
                detalle += (f"\nCálculo geométrico con el clima {sombra['clima']}: directa {sombra['directa']:.2f}, "
                            f"difusa {sombra['difusa']:.2f}")
                if sombra["por_elemento"]:
                    from .he_envolvente import desglose_capas as _desglose
                    detalle += "\nCada elemento solo: " + _desglose(sombra)
            elif geometria.get("motivo_clima"):
                detalle += f"\nTablas del DA DB-HE/1 ({geometria['motivo_clima']})"
            if geometria.get("voladizo"):
                vuelo = geometria["voladizo"]
                detalle += f"\nVoladizo: {vuelo['nombre']}, L = {vuelo['vuelo']:.2f} m, D = {vuelo['separacion']:.2f} m"
            if salida["solar"].get("Fsh") is not None:
                detalle += f"\nFsh aplicado = {salida['solar']['Fsh']:g}"
                if salida["solar"].get("causa"):
                    partes = ", ".join(f"{c} {v:g}" for c, v in salida["solar"]["sombras"].items())
                    detalle += f" por {salida['solar']['causa']} (el menor de: {partes})"
            resultado.setText(he_huecos.resumen(salida) + detalle)
        except ValueError as error:
            resultado.setText("PENDIENTE · " + str(error))

    cargar(registro)
    return grupo, leer, actualizar, cargar, controles
