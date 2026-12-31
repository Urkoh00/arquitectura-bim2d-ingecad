# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: AYUDAARQ: todas las órdenes del plugin, agrupadas por tema, en un
#   cuadro de diálogo con buscador y detalle; sin ventana, el mismo texto
#   ordenado en la línea de órdenes.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Ayuda de órdenes del plugin.

Una sola tabla, ``SECCIONES``, alimenta el cuadro de diálogo y la versión de
texto. Cada entrada es ``(órdenes, resumen, opciones)``: las órdenes que
comparten ayuda van juntas («PUERTAARQ / VENTANAARQ / HUECOARQ»), el resumen
cabe en una línea y las opciones se muestran en el detalle. Una prueba
comprueba que toda orden registrada por el plugin aparece aquí y que aquí no
hay ninguna orden que no exista, para que la ayuda no se quede atrás.
"""
from __future__ import annotations

import html
import textwrap

from .muebles_catalogo import tipos as tipos_mobiliario
from .muebles_tipos import ANCLAJES

#: aviso general que encabeza la ayuda
INTRODUCCION = (
    "ARQBIM-CTEX: Arquitectura y BIM; CTEX une CTE (Código Técnico de la Edificación) y Extremadura. "
    "Las órdenes de IngeCAD mover, girar, escalar, simetría y copiar valen para los "
    "elementos BIM: sus datos se ajustan al regenerar (cualquier orden del plugin o "
    "UNIONESARQ). El manual completo va en el ZIP como MANUAL_v<versión>.md."
)

_SECCIONES_BASE = (
    ("Muros", (
        (("MURO",), "Muro BIM encadenado", (
            "U: cuatro muros por dos esquinas; tras la primera valen también sus medidas (5x4)",
            "I o F5 cambia la cara de referencia; G toma las propiedades de otro muro",
            "Antes del primer punto, un número es el ESPESOR TOTAL (ofrece los tipos que lo tienen)",
            "T elige un tipo del catálogo (Termoarcilla, PYL, multicapa...; ver TIPOSMURO)",
            "Tab recorre las cotas temporales (longitud, ángulo); un valor escrito y Tab la "
            "fija (verde, entre corchetes); Intro o clic coloca el tramo; Mayús+Tab vuelve",
            "Terminar en la cara próxima de otro muro = encuentro en T; en la alejada = en L "
            "(lo recorta)")),
        (("MUROCURVO",), "Muro curvo por inicio, fin y punto de paso", (
            "Punto inicial, punto final y punto de paso (o flecha en m)",
            "Encadena el siguiente desde el final; E/A/C/R como MURO",
            "O circular: centro y punto (o radio) = dos medias circunferencias")),
        (("CURVAMURO",), "Curva o endereza un muro existente", (
            "Por un punto de paso o una flecha; 0 lo endereza",
            "Sus extremos y encuentros se mantienen (hasta media circunferencia)",
            "Sus carpinterías conservan su ancho real y su posición relativa",
            "En un muro curvo las puertas y ventanas son planas, sobre la cuerda entre sus "
            "jambas radiales; su ancho es el de la carpintería (la cuerda)")),
        (("CUBIERTAARQ", "-CUBIERTAARQ", "CUBEDIT", "-CUBEDIT"), "Cubierta por contorno cerrado", (
            "Designe una polilínea cerrada o una cubierta para editar",
            "Aleros con pendiente y vuelo; piñones sin paño; paños manuales editables",
            "La variante con guion pregunta los mismos datos sin abrir cuadros",
            "Muro: restricción Hasta cubierta, hasta su superficie inferior",
            "El automático admite las referencias convexas y L; rechaza patios y arranques desfasados")),
        (("VENTANATEJADO", "-VENTANATEJADO"), "Ventana de tejado sobre un faldón (VJ)", (
            "Elija las medidas en la ficha y señale su centro; se orienta sola y abre su hueco en la cubierta",
            "Un aspa en el cursor: ahí no cabe; al pulsar se dice el motivo",
            "Mover, Copiar y Borrar de IngeCAD, o su agarre central; doble clic abre su ficha",
            "Sin la U en su ficha, la K del DB-HE 1 queda pendiente")),
        (("BALCON", "-BALCON"), "Balcón o voladizo con su barandilla (BL)", (
            "Elija vuelo, canto y defensa en la ficha; señale dos puntos del frente y el lado hacia el que vuela",
            "Es un forjado de la clase «balcón» y una defensa en sus tres bordes libres, en un solo Deshacer",
            "Sombrea las ventanas de debajo: el cálculo térmico mide su vuelo y su separación")),
        (("OBSTACULOARQ", "-OBSTACULOARQ"), "Obstáculo de sombra: edificio vecino, tapia o arbolado (OB)", (
            "Elija altura y cota en la ficha y designe polilíneas cerradas con su contorno",
            "No es parte del edificio: no mide ni cuenta en superficies; da sombra a los huecos",
            "Se exporta como IfcShadingDevice «Obstáculo remoto»")),
        (("BUHARDILLA", "-BUHARDILLA"), "Buhardilla con su ventana, apoyada en el faldón (BH)", (
            "Señale el centro del frente; cubierta a dos aguas, a un agua o plana",
            "Debe caber entera en un faldón, sin pasar de la cumbrera ni cruzar una lima",
            "Crea paredes, ventana, cubierta y hueco en un solo Deshacer")),
        (("MEDICIONESARQ", "-MEDICIONESARQ"), "Mediciones del modelo y exportación a BC3, sin precios", (
            "Agrupa muros, forjados, carpintería, acabados e instalaciones por tipo y los mide en m², m³, m, ud o kg",
            "Elegir base: su base de precios en .bc3 o .zip; se recuerda para todos los proyectos",
            "Señale elementos, busque la partida y asígnela; un elemento puede llevar varias, y cada una contarse varias veces",
            "Exportar BC3 escribe capítulos, partidas, textos y líneas de medición con el identificador de cada elemento",)),
        (("CUBCSV", "-CUBCSV"), "Cuadro de superficies de cubierta a CSV", (
            "Designe una cubierta y escriba la ruta terminada en .csv",
            "Faldones, pendientes y áreas reales y proyectadas proceden de la solución",
            "La consulta no cambia la cubierta ni añade una marca de Deshacer")),
        (("ESTRUCTURAVERIFICAR", "-ESTRUCTURAVERIFICAR"), "Flexión y flecha de la subestructura", (
            "Verificar / Configurar / Proponer perfiles / Aplicar propuesta / CSV",
            "Esquema par-hilera: pares y limas; cumbrera solo con hastiales o pilares",
            "SIN DATOS si faltan densidades, clase resistente o apoyos",
            "Aplicar propuesta conserva las referencias y usa un único Deshacer")),
        (("ESTRUCTURACUBIERTA", "-ESTRUCTURACUBIERTA"), "Subestructura derivada de la cubierta", (
            "Designe la cubierta o una de sus barras; pares en d y correas en s",
            "Separaciones en planta, vigas de cumbrera y de lima; brochales de patios y de ventanas de tejado y buhardillas",
            "Generar / actualizar, Cuadro en planta o Retirar estructura; un solo Deshacer",
            "En Modelo BIM: material, sección y densidad por papel; CSV con ruta escrita",
            "La variante con guion usa las mismas funciones sin cuadros ni selectores")),
        (("PLUVIALCUBIERTA", "-PLUVIALCUBIERTA"), "Evacuación de pluviales de cubierta", (
            "Designe la cubierta o su red; generar, cuadro, CSV o retirar en un Deshacer",
            "Tributarias en proyección horizontal por máxima pendiente; no se duplican limahoyas",
            "En Modelo BIM: tablas 4.7 y 4.8 del DB-HS 5, material y sección",
            "A–E son preajustes editables, no zonas geográficas del CTE; contraste la intensidad",
            "La variante con guion recibe la ruta escrita sin cuadros ni selectores")),
        (("MUROPARALELO",), "Muro paralelo a una cara", (
            "Distancia, línea base, lado y lado del espesor",
            "Un clic en vacío encadena otro")),
        (("ESTIRAMURO",), "Alarga o acorta un muro", (
            "Hasta un punto, una línea o la cara de otro muro (encuentro en T o en L)",
            "Un muro curvo sigue su circunferencia")),
        (("ESQUINAMURO",), "Cierra dos muros rectos en esquina (L)", (
            "Designe cada muro por la parte que se conserva",
            "Uno se alarga y el otro se recorta; un solo Deshacer")),
        (("PIVOTAMURO",), "Mueve un extremo de un muro", (
            "Un muro curvo conserva su ángulo de arco",)),
        (("DIVIDEMURO",), "Divide un tramo en partes iguales", (
            "N partes con muros perpendiculares",)),
        (("BORRATRAMO",), "Borra el tramo de muro entre cruces", (
            "O hasta su extremo; también en muros curvos",)),
        (("PARTEMURO", "UNIRMURO"), "Abre un vano en un muro / une dos muros alineados", (
            "UNIRMURO une también dos muros curvos de la misma circunferencia",
            "PARTEMURO funciona también en muros curvos")),
        (("DEFENSA",), "Barandilla, balaustrada, de vidrio, antepecho o vallado de malla", (
            "Primer punto y siguientes (o longitud)",
            "Barandilla, baLaustrada, VIdrio, LIstones, antePecho, MAlla (vallado de simple torsión)",
            "ALbardilla del antepecho: Ninguna, Plana, Izquierda o Derecha (hacia dónde vierte); VUelo a cada lado",
            "Altura, Espesor, Huecos (proporción de huecos del alzado), Invertir, Fin")),
        (("ESCALERAARQ", "-ESCALERAARQ"), "Escalera: ficha gráfica o entrada por texto", (
            "Arranque (centro del primer peldaño) y dirección de subida",
            "Tipo, Anchura, Desnivel, Peldaños, Huella, Uso (general o restringido), Giro (izquierda o derecha)",
            "Por su recorrido: señale los puntos; Lado, aJustar el último tramo, Compensar o Meseta, Retroceder",
            "Esquinas con meseta o peldaños compensados; pasamanos o barandilla en cada lado",
            "Abre el hueco en el forjado de arriba, que sigue a la escalera",
            "De caracol: Vuelta (giro total, menos de una vuelta) y núcleo (K), con las reglas de tramo curvo",
            "Al insertarla informa del DB-SUA 1, 4; CUMPLIMIENTOCTE la incluye; se exporta como IfcStair",)),
        (("RAMPAARQ", "-RAMPAARQ"), "Rampa recta, en L, en U o curva: ficha gráfica o entrada por texto", (
            "TIpo: recta, l, u (ojo entre brazos) o curva (radio del eje); giro a la derecha con SIMETRÍA",
            "Arranque del primer tramo (en el eje) y dirección de subida",
            "Anchura, Desnivel, PEndiente (en %), ACcesible (itinerario accesible), Uso (personas o aparcamiento)",
            "Tramo: longitud máxima (0 = 9 m accesible, 15 m en general); parte la rampa en tramos iguales",
            "Mesetas entre tramos y superficies horizontales al principio y al final",
            "PAsamanos en 3D por los bordes, con su altura y prolongación; segundo a 0,70 m si es accesible",
            "Al insertarla informa del DB-SUA 1, 4.3; CUMPLIMIENTOCTE la incluye; se exporta como IfcRamp",)),
        (("GUIA",), "Guías de construcción: rectas infinitas y círculos en capas que no se imprimen", (
            "Dos puntos por defecto; Horizontal, Vertical, Ángulo y PEndiente (en %) por un punto",
            "Simétricas: dos guías a ± un ángulo (30) o una pendiente (8%) de una recta, por un punto",
            "Círculo: centro y radio, por un punto o escrito",
            "PAralelas: serie de distancias acumuladas (3 4 2,5) desde una guía, línea o cara de muro",
            "Normal a una recta por un punto; Dividir un tramo en N partes; Elemento: sobre la cara de un muro",
            "Grupo: General, Estructura, Distribución, Fachadas o Replanteo, cada uno en su capa ARQ-GUIA-*",
            "Un Deshacer por guía o serie; no son elementos BIM: no se exportan ni se miden",)),
        (("GUIAS",), "Muestra, oculta o borra las guías de un grupo o de todos", (
            "Mostrar, Ocultar o Borrar, y luego el grupo o Todas; informa de cuántas hay en cada grupo",
            "Un Deshacer por cambio; ERASE o SUPR borran una guía suelta",)),
        (("PUNTOESCALERA",), "Añade o quita puntos del recorrido de una escalera dibujada", (
            "Designe la escalera y señale sitios: cada uno se añade al lado más cercano",
            "Antes del arranque o más allá de la llegada, la prolonga; Quitar borra el punto más próximo",
            "También con los agarres de punto nuevo, en el centro de cada lado; un Deshacer por cambio",)),
        (("ASCENSORARQ", "-ASCENSORARQ"), "Ascensor: hueco, cabina, puertas y recorrido", (
            "Centro del embarque, en la cara interior del muro del hueco, y dirección hacia dentro",
            "Hueco (ancho y fondo), Cabina, Puerta (paso libre), Embarques (uno, enfrentados o en ángulo), Recorrido",
            "Se dibuja en la planta activa; para en todas las plantas del recorrido y se dibuja en cada una",
            "CUMPLIMIENTOCTE comprueba si es accesible y si hace falta; se exporta como IfcTransportElement",)),
        (("BAJANTEARQ", "-BAJANTEARQ"), "Bajante de aguas residuales", (
            "Señale el centro de cada bajante; sale de la planta activa y llega a la cubierta",
            "Diámetro (nominal, en mm), Altura, Ventilación (sistema, prolongación y cubierta transitable), Nombre",
            "Se dibuja con su rótulo en cada planta que atraviesa y se exporta como IfcPipeSegment",
            "CUMPLIMIENTOCTE reparte los cuartos con aparatos entre las bajantes y comprueba diámetros y distancias",)),
        (("FUEGOARQ",), "Resistencia al fuego de muros, puertas, pilares, forjados y ascensores", (
            "Designe y escriba la clase: EI 60, REI 120, R 90, E 30 o, en puertas, EI2 60-C5",
            "Tipo la guarda en la tipología: vale para todos sus elementos. Quitar la borra",
            "La del elemento prevalece sobre la de su tipología; se exporta como FireRating",)),
        (("FASEARQ",), "Fase de reforma de la selección", (
            "Existente, Demoler (amarillo, trazos), Nuevo (rojo) o Quitar",
            "Muros, carpinterías, pilares, forjados, cubiertas, escaleras y muebles; una carpintería sin fase sigue a su muro",
            "Se exporta como Status (EXISTING, DEMOLISH, NEW) en el Pset común del IFC",)),
        (("VISTAFASESARQ",), "Vista de fases de reforma", (
            "Comparativa (todo), Actual (oculta lo nuevo) o Reformado (oculta lo que se demuele)",
            "Solo enciende o apaga las capas ARQ-FASE-DEMOLER y ARQ-FASE-NUEVO (y las de sus niveles)",)),
        (("PARTICIONVIRTUAL",), "Límite de recinto sin muro", (
            "Dos puntos, en un muro o más allá; separa recintos sin construir nada",)),
        (("TIPOSMURO",), "Catálogo de tipos de muro", (
            "Espesor total y capas de cada tipo; lo usan MURO (opción T) y la ficha del muro",)),
        (("TIPOLOGIAS", "-TIPOLOGIAS"), "Tipologías de elementos constructivos", (
            "Muros, huecos, pilares, forjados y cubiertas: se definen antes de modelar",
            "Desde copia un elemento seleccionado; Asignar vincula la selección a una tipología",
            "Al cambiar una tipología se actualizan sus elementos en un solo Deshacer; "
            "los retocados a mano se respetan salvo que se pida",
            "Exportar e Importar las llevan a su biblioteca de usuario para el próximo proyecto",)),
        (("LINEASAMURO",), "Convierte las líneas de un plano antiguo en muros, puertas, "
                           "ventanas y vanos", (
            "Dos clics enmarcan la zona; E espesores mín./máx., A altura",
            "O líneas de origen: ocultar en capa apagada / borrar / conservar",
            "Dos arcos concéntricos a un espesor de muro = muro curvo",
            "Reconoce las capas por su nombre, también en otros idiomas, o K/L/R las fija",
            "Lee puertas y ventanas aunque el muro esté dibujado sin interrumpir",
            "En la vista previa, un clic cambia un hueco (ventana, puerta, vano, nada) o quita un muro",
            "Lee dentro de los bloques sin cambiarlos; medianeras con una sola cara",
            "P paralelismo de muros antiguos; las líneas sin pareja quedan seleccionadas")),
    )),
    ("Pilares y rejillas", (
        (("PILAR",), "Pilar BIM rectangular, circular o metálico", (
            "S sección (0,30x0,30 · D0,35 · IPE/IPN/HEA/HEB/UPN · 2UPN cajón/empresillado)",
            "E enganche 1-9, G girar 90°, A autorrotación",
            "P a distancia de dos paramentos (o un clic en la esquina exterior), U de un paramento, C recubrimiento")),
        (("EJES", "REJILLA"), "Rejilla estructural", (
            "Origen de la rejilla; X e Y intervalos, Ángulo en grados, Suelto, Fin",)),
        (("EDITAREJE",), "Edita o renumera un eje", (
            "Designe un eje; después nuevo punto medio, Separaciones, Ficha o Renumerar",)),
        (("EDITARCOTA",), "Edita una cota de la rejilla eligiendo el lado", (
            "Designe los dos ejes de la cota; teclee la nueva separación en metros",
            "Siguiente mueve los ejes posteriores, Anterior los previos, Repartir fija los extremos")),
        (("BORRARREJILLA",), "Borra la rejilla completa por su capa", (
            "Con una sola rejilla la borra al instante; con varias, designe un eje o Todas",)),
        (("PILARESENEJES",), "Pilares en las intersecciones de la rejilla", (
            "Primera esquina de la zona, o Todos",)),
        (("ACTUALIZAEJES",), "Actualiza las rejillas", (
            "Actualiza ejes, burbujas, cotas y pilares vinculados",)),
    )),
    ("Puertas, ventanas y armarios", (
        (("CARPINTERIA",), "Puertas, ventanas, huecos y armarios en muros y particiones", (
            "Clic en la cara hacia la que abre",
            "AR o el tipo Armario de la ficha pasan a ARMARIOBIM",
            "En la ficha, la apertura se elige sobre dibujos; la segunda fila añade contraventana, mallorquina o persiana",
            "P/V/H tipo; un número o N = ancho de hoja (puerta; 62/72/82/92 = hojas "
            "normalizadas) o de hueco",
            "Hojas 1/2 (2 0,625), T apertura abatible/corredera/fija/oscilobatiente, I punto de inserción "
            "lateral/medio",
            "M colocación: Libre (2.º clic: sentido) / Distancia d a la esquina / Centrada / "
            "Exterior (centrada en la otra cara) / Máxima",
            "C ajuste interior/medio/exterior, E cerco (ancho y profundidad), "
            "R alféizar/vierteaguas/ventanal",
            "B bisagra y S sentido de la última",
            "Cotas temporales: un número coloca a esa distancia de la cota activa; F6 la "
            "cambia, F4 mide a la jamba o al centro",
            "Tab recorre izquierda, derecha y ancho; un valor y Tab la fija; Intro o clic "
            "coloca (izquierda y derecha fijadas dan el ancho)",
            "Pinchar una carpintería sustituye su modelo (misma identidad)",
            "Al empezar se abre su ficha (modelo, hojas, cerco, remate, identificación); "
            "D la vuelve a abrir")),
        (("PUERTAARQ", "VENTANAARQ", "HUECOARQ"), "Atajos: CARPINTERIA empezando por puerta, "
         "ventana o hueco (no están en el menú)", ()),
        (("MOVERCARP",), "Mueve una puerta, ventana o hueco con cotas temporales", (
            "Un número la coloca a esa distancia de la cota activa; F6 o Tab pasan a la otra",
            "Un valor y Tab la mueve y activa la otra cota")),
        (("ARMARIOBIM",), "Frente en partición, armario adosado o nicho", (
            "Por defecto llena el tramo libre de la cara designada, con hojas iguales",
            "Longitud máxima limita el ancho desde el extremo más próximo al clic",
            "Maletero añade una fila hasta el techo; conserva la planta",
            "Modificar selección cambia apertura y maletero; MEMORIACARP Armarios abre su tabla",
            "-ARMARIOBIM pregunta las mismas opciones sin cuadros; Intro para terminar",
            "Computa en la superficie útil según PARAMETROSARQ")),
    )),
    ("Forjados y niveles", (
        (("FORJADO",), "Forjado horizontal con huecos", (
            "Puntos del contorno; Intro para cerrar",
            "Forjado / Solera / Cubierta; después, los huecos")),
        (("BORDEFORJADO",), "Borde de un lado del forjado: recto, escalonado o con descuelgue", (
            "Designe el forjado cerca del lado; cada lado, un Deshacer",
            "Tipo, eScalones, Retranqueo (por escalón, o ancho del descuelgue), Descuelgue")),
        (("CAZOLETA",), "Cazoletas y formación de pendientes de la cubierta plana", (
            "Cada punto sobre una cubierta plana pone una cazoleta; cada punto, un Deshacer",
            "La cubierta forma paños de poca pendiente hacia sus cazoletas (1,5 % por omisión)",
            "Quitar retira la más cercana; Pendiente cambia el % de las nuevas",
            "PLUVIALCUBIERTA dimensiona las cazoletas y sus bajantes (DB HS 5)")),
        (("PRESELECCIONHE", "-PRESELECCIONHE"), "Soluciones multicapa que pueden cumplir en la zona climática", (
            "Fachadas, cubiertas, suelos, terreno, medianeras o huecos, de las bibliotecas del usuario",
            "Calcula el aislante que necesitan las plantillas del Ministerio y descarta las demás",
            "U frente a U límite, riesgo de mohos y condensaciones con el clima de la provincia",
            "«Crear tipo de muro» convierte la elegida; -PRESELECCIONHE fachada zona D todas")),
        (("EXPEDIENTEARQ", "-EXPEDIENTEARQ"), "Expediente del proyecto para redactar la memoria (.arqexp)", (
            "Junto al dibujo (casa.dxf → casa.arqexp) o en la ruta que se escriba",
            "Datos de partida, niveles, superficies, tipos con sus capas, U de la envolvente y comprobaciones",
            "Lo que el plugin no comprueba va como NO COMPROBADO; no certifica el proyecto",
            "Lo lee MEMORIAS-CTEX; -EXPEDIENTEARQ ruta.arqexp")),
        (("HUECOFORJADO",), "Añade un hueco a un forjado", (
            "Seleccione el forjado y dibuje el perímetro del hueco; Intro para confirmar",)),
        (("NIVELES",), "Niveles del edificio y planta activa", ()),
        (("NIVELASIGNAR",), "Asigna la selección a un nivel", ()),
        (("COPIARPLANTA", "-COPIARPLANTA"), "Copia una planta, o lo seleccionado, a otros niveles (CN)", (
            "Con elementos seleccionados copia solo esos; sin selección, la planta activa entera",
            "Marque las plantas de destino y las clases de elementos; un solo Deshacer",
            "Ajusta la altura de muros, pilares y escaleras si la planta de destino es más alta o más baja",
            "No repite lo que ya está en el destino; no copia cubiertas, ascensores ni bajantes")),
    )),
    ("Recintos y superficies", (
        (("RECINTO",), "Espacio BIM (IfcSpace) con un clic dentro de la estancia", (
            "Sigue a los muros",
            "F falso techo (altura libre bajo él; 0 = hasta el forjado)",
            "T tipo: interior / exterior cubierto (terraza, balcón, porche: 50 %)",
            "Al empezar se abre su ficha; D la vuelve a abrir")),
        (("SUPERFICIES",), "Cuadro de superficies: útil (Decreto 10/2019 de Extremadura) y construida", (
            "Descuenta la escalera interior y los huecos de forjado; da el círculo libre de cada recinto",
            "Lo escribe y lo dibuja en la planta donde se indique",
            "A actualiza el existente; T altura del texto")),
        (("PROYECTOARQ",), "Datos de partida del proyecto", (
            "Provincia y altitud: zona climática por la tabla del Anejo B del DB-HE",
            "O zona fijada a mano (documento reconocido autonómico)",
            "Norte y usos del edificio; al terminar lista lo que falta",)),
        (("USOSARQ",), "Usos del edificio", (
            "Certificado energético, DB-HE y DB-SI, por separado",)),
        (("CARAEXTERIOR",), "Cara exterior de los muros de envolvente", (
            "Lista los muros sin resolver y el motivo",
            "Muro y clic en su lado exterior; Auto la devuelve a automática",
            "Fijar convierte las caras automáticas en fijadas, con un solo Deshacer",)),
        (("HEGLOBAL", "-HEGLOBAL"), "K y qsol,jul del edificio (DB-HE 1)", (
            "Mide la envolvente por la cara interior de los recintos interiores",
            "Puentes térmicos con Ψi del atlas del DA DB-HE/3; sin grupo declarado, el desfavorable",
            "Datos: intervención, grupo de cada encuentro y U de suelos y cubierta sin capas",)),
        (("CLASESSUA",), "Clase de los vidrios y resbaladicidad de los suelos (DB-SUA 1 y 2)", (
            "Designe carpinterías, recintos o escaleras; Intro sin designar: haga clic dentro de los recintos (Todos)",
            "Suelo: de 0 a 3, o el ensayo, como Rd 40. Vidrio: 1(B)1, o barrera si tiene una delante",
            "Tipo guarda el vidrio en la tipología de la carpintería. Quitar borra la clase; Intro la deja como está",)),
        (("ILUMINACIONARQ", "-ILUMINACIONARQ"), "Iluminación de los recintos (DB-HE 3)", (
            "Designe los rótulos de los recintos, o pulse Intro y haga clic dentro de ellos (Todos: los del dibujo)",
            "Uso de la tabla 3.1, potencia en W o por superficie (6/m2), iluminancia en lux, control y luz natural",
            "Lo que sale como (varios) conserva el valor de cada recinto. Las viviendas están excluidas",)),
        (("UNIDADUSO",), "Vivienda o zona común a la que pertenece cada recinto", (
            "Designe los rótulos de los recintos, o pulse Intro y haga clic dentro de ellos (Todos: los del dibujo)",
            "Vivienda, Comun, Otro o Quitar; después, el nombre de la unidad y si debe ser vivienda accesible",
            "Hace falta en bloques de viviendas; en una unifamiliar todo es la misma vivienda",)),
        (("VENTILACIONARQ",), "Caudales de ventilación del DB-HS 3", (
            "Calcula los de cada vivienda (tabla 2.1), iguala admisión y extracción y da las aberturas (tabla 4.1)",
            "Adoptar los guarda en los recintos; Quitar los borra. CUMPLIMIENTOCTE comprueba los guardados",)),
        (("DATOSCTE", "-DATOSCTE"), "Datos del CTE que no están en el dibujo", (
            "Radón: barrera, cámara o despresurización. La zona sale del municipio de PROYECTOARQ (DB-HS 6, apéndice B)",
            "Fachadas: reacción al fuego, cámara ventilada y arranque accesible al público (DB-SI 2)",
            "Instalaciones: las previstas, frente a las que pide la tabla 1.1 del DB-SI 4",
            "Bomberos: vial y espacio de maniobra (DB-SI 5); los huecos de acceso se leen de la fachada",
            "Aparcamiento: plazas, plazas accesibles (DB-SUA 9) y recarga eléctrica (DB-HE 6)",
            "Rayo: Ng, leído en el mapa del DB-SUA 8, y coeficientes; la superficie de captura sale del modelo",
            "Saneamiento: descarga de los inodoros, sifones, red separativa o mixta y colector general (DB-HS 5)",
            "Agua caliente y Fotovoltaica: sistemas, pérdidas, potencia y cubierta no transitable (DB-HE 4 y 5)",)),
        (("CUMPLIMIENTOCTE", "-CUMPLIMIENTOCTE"), "Panel de cumplimiento del CTE", (
            "Una fila por exigencia (HE 1, SUA 1, HS 5…) con valor, límite, apartado y semáforo",
            "Condensaciones con el clima de los doce meses de la provincia (PROYECTOARQ) y balance anual del agua",
            "Ventana no modal: Actualizar tras editar; doble clic en un elemento lo selecciona y encuadra",
            "En texto, el número de un elemento lo selecciona; lo no comprobado sale en gris, nunca en verde",
            "Exportar informe (en texto, opción Informe): justificación en HTML imprimible o en CSV",)),
    )),
    ("Cotas y capas", (
        (("COTACADENA", "-COTACADENA"), "Continuar una cota lineal o alineada", (
            "Designe la cota, pulse los extremos siguientes e Intro para confirmar toda la cadena",
            "Deshacer retira el último punto pendiente; Esc cancela; un Deshacer revierte la cadena confirmada",
            "Nuevas cotas editables con estilo ARQ; no admite cotas angulares")),
        (("COTAPENDIENTE", "-COTAPENDIENTE"), "Pendiente en % desde la superficie real de una cubierta o rampa", (
            "Designe la fuente, un punto interior de la superficie y la situación de la cota",
            "Estado comprueba su vigencia y Actualizar regenera las obsoletas en un Deshacer",
            "Símbolo DIMENSION nativo con texto porcentual; la longitud gráfica no es una longitud del edificio")),
        (("COTAMUROS",), "Cotas automáticas a través de los muros", (
            "Dos clics a través de los muros acotan todas sus caras, pilares y jambas en cadena",
            "Con la cota total (O la quita); T altura del texto",
            "Capa ARQ-COTAS, estilo ARQ (cotas normales de IngeCAD)",
            "Con varias plantas, acota solo la activa y en su capa (ARQ-COTAS@P00)",
            "Siguen a los muros; las que borre no vuelven y las que cambie a mano no se tocan")),
        (("COTAVECINO",), "Distancia de un muro a su vecino paralelo, con candado (VC)", (
            "Al seleccionar un muro recto salen sus cotas a los muros paralelos de cada lado",
            "Escriba otra distancia: el muro se traslada y sus esquinas y muros en T le siguen",
            "El candado junto a la cota hace que el muro siga a ese vecino cuando se mueva",
            "Por texto: designe el muro, elija el lado (A/B) y escriba la distancia, C o Q")),
        (("COTAEXTERIOR",), "Acota de una vez todo el exterior de la planta activa (CX)", (
            "Intro acota todas las fachadas: huecos, quiebros y total, de dentro afuera",
            "D distancia de la primera fila a la fachada; T altura del texto; H con o sin huecos",
            "Sigue a los muros y los huecos; repetir la orden rehace todas las cotas exteriores")),
        (("ETIQUETAARQ",), "Etiqueta una carpintería, un muro o un pilar (ET)", (
            "Designe el elemento y el sitio del texto; T etiqueta todas las carpinterías de la planta",
            "Completa: marca y medidas, capas del muro o marca y sección del pilar; B breve",
            "El texto se lee del elemento: cambia con él, se mueve con él y desaparece si lo borra")),
        (("CAPASARQ",), "Crea las capas ARQ-*", ()),
        (("LEYENDAARQ",), "Leyenda de capas y materiales (LY)", (
            "Dibuja en la planta las capas ARQ con contenido, con su color, y los materiales en uso",
            "A actualiza la existente; T altura del texto; capa ARQ-LEYENDA")),
        (("CAPASAUTO",), "Distribuye lo seleccionado en las capas ARQ-*", ()),
    )),
    ("Datos BIM y comprobación", (
        (("FICHAARQ", "-FICHAARQ"), "Ficha única de la selección: uno, varios o una mezcla (FA)", (
            "Un elemento: su ficha completa, la del doble clic",
            "Varios iguales: la ficha del primero; lo que cambie se aplica a todos, lo demás se conserva",
            "Una mezcla: elija el grupo (Muros, Ventanas, Pilares…) para editarlo o quedarse solo con él",
            "Un solo Deshacer; también en el menú del botón derecho")),
        (("PROPIEDADESARQ",), "Ficha del elemento de ARQBIM-CTEX, incluido mobiliario", (
            "Designe su contorno, su símbolo o su rótulo; doble clic abre la misma ficha",)),
        (("CREARSIMILARARQ",), "Crea otro elemento desde la definición del seleccionado", (
            "Muro recto o curvo, defensa, pilar, puerta, ventana o mueble",
            "Designe un solo propietario o use la selección previa; la fuente no cambia",
            "Sin cuadros: coloque con la herramienta original o cancele con Esc",)),
        (("EDITARARQ",), "Edita una entidad arquitectónica", ()),
        (("UNIONESARQ",), "Regenera las uniones de muros y pilares", (
            "Actualiza los datos BIM después de mover, girar, copiar... con órdenes de IngeCAD",)),
        (("DIAGNOSTICOARQ",), "Cuenta muros, pilares y huecos y muestra los avisos de los encuentros", ()),
        (("ARQVALIDAR",), "Valida la integridad CAD y BIM del dibujo", (
            "Numera las incidencias que señalan un elemento",
            "ARQVALIDAR N va a la incidencia N y la selecciona (IngeCAD la encuadra)",
            "Interferencias: pilares en huecos, muebles en muros o escaleras, forjados sin hueco")),
        (("ARQDIAG", "-ARQDIAG"), "Informe de versiones, dibujo y comprobaciones", (
            "ARQDIAG abre la ficha; Copiar informe lo lleva al portapapeles",
            "-ARQDIAG escribe el mismo informe sin cuadros; -ARQDIAG copiar también lo copia")),
    )),
    ("Intercambio BIM y energía", (
        (("EXPORTARBIM",), "Modelo BIM: .arqbim para IngeTrazo, IFC o los dos", (
            "EXPORTARBIM abre la ficha; EXPORTARBIM ifc ruta (o arqbim, o ambos) escribe sin preguntar",
            "El IFC lleva huecos, capas, tipos y los mismos identificadores que el .arqbim",
            "Opción experimental: EXPORTARBIM ifc energia=si ruta; límites y U del modelo HE",
            "Antes comprueba el dibujo; si hay problemas, los muestra resaltados y usted "
            "decide exportar sin ellos o corregir",)),
        (("FICHAENERGIA", "-FICHAENERGIA"), "Datos del modelo HE en HTML imprimible y CSV", (
            "FICHAENERGIA elige el destino; -FICHAENERGIA ruta lo recibe escrito, sin selector",
            "Conserva áreas, U y origen, puentes, sombras, clima y motivos de datos ausentes",
            "Disponible en el perfil normativo; no calcula ni emite un certificado energético",)),
        (("SINCRONIZARARQ",), "Trae al dibujo los cambios hechos en IngeTrazo", ()),
        (("ARQIMPORTAPLANTAGEN",), "Importar una planta por ejes desde JSON", (
            "Indique una ruta o seleccione el archivo; -ARQIMPORTAPLANTAGEN pide la ruta por texto",
            "Sustituye los elementos de esa procedencia y conserva lo dibujado a mano",
            "Toda la importación se recupera con un solo Deshacer")),
        (("BIBLIOTECAHE",), "Biblioteca térmica del usuario", (
            "importar [ruta]: el BDCatalogo.bdc de la Herramienta Unificada "
            "(no se distribuye con el plugin)",
            "complementar ruta: añade los materiales de otro .bdc que falten "
            "(LibreriaMatCALENERGT.bdc); prevalece el catálogo importado",
            "buscar texto: materiales que lo contienen",
            "u Composición [/ techo|suelo]: transmitancia U (DA DB-HE/1)")),
        (("CATALOGOEC",), "Catálogo de elementos constructivos del usuario", (
            "importar ruta…: los IFC exportados desde la aplicación del catálogo "
            "(no se distribuye con el plugin)",
            "buscar texto · ver CÓDIGO: capas, prestaciones y contraste con la biblioteca "
            "térmica del Ministerio, que prevalece",
            "tipo CÓDIGO [nombre]: tipo de muro desde una fachada (FC) o partición (PT), "
            "o tipología de forjado desde un forjado (FJ)",
            "forjados [biblioteca]: todos los forjados como tipologías del dibujo o de la "
            "biblioteca del usuario")),
    )),
    ("Memoria de carpintería", (
        (("MEMORIACARP",), "Plano derivado de puertas, ventanas, huecos y frentes de armario", (
            "Intro o Ficha: opciones Todo/Tabla/Fichas, Planta, Agrupar, Escala, Huecos, Rótulos y Sección",
            "Actualizar: regenera todos los planos en su sitio, sin preguntas, en un Deshacer")),
        (("-MEMORIACARP",), "El mismo plano por texto, sin cuadros ni selectores", (
            "Acción Actualizar: no pide opciones ni punto; Generar reutiliza la ficha por texto",)),
    )),
    ("Secciones y alzados", (
        (("SECCIONARQ", "-SECCIONARQ"), "Sección del edificio desde el modelo BIM", (
            "Dos puntos de la línea de corte, el lado hacia el que se mira y el punto de inserción",
            "Quebrada: pulse las esquinas de la línea; Retroceder quita la última e Intro termina",
            "cOtas: la vista nace con sus cotas de alturas",
            "Rellena lo cortado, dibuja lo que se ve detrás sin líneas ocultas, los niveles "
            "y la marca en planta",
            "Nombre, Profundidad (lo que se ve detrás) · Actualizar: regenera todas las vistas",
            "Obsoletas: actualiza solo las vistas pendientes, en un Deshacer",
            "Seleccione la guía: extremos, centro, mirada y profundidad; la paleta ofrece cambios frecuentes",
            "Doble clic o PROPIEDADESARQ: editar nombre, línea, mirada y profundidad en un Deshacer",
            "Las variantes con guion usan las mismas preguntas, sin ventanas")),
        (("SELECCIONARQ", "-SELECCIONARQ"), "Seleccionar fuentes BIM por atributos", (
            "Combina clase=, tipo=, categoria=, nivel=, espesor= (del muro, en m) y fase=",
            "Coincidencia de espesores con tolerancia; fase heredada del muro en sus carpinterías",
            "Selección nativa sin cambios en el dibujo ni pasos de Deshacer")),
        (("PROYECCIONESARQ", "-PROYECCIONESARQ"), "Trazos auxiliares de las plantas vecinas", (
            "Forjado superior y sus huecos, aleros y llegada de escalera desde abajo",
            "Actualizar, Eliminar o Estado; nivel=nombre, encima=Sí/No, debajo=Sí/No, imprimible=Sí/No",
            "No imprimibles por defecto; no viajan a IngeTrazo ni al IFC; conservan las notas independientes")),
        (("COTASVISTA",), "Cotas de alturas de alzados y secciones (CV)", (
            "Designe la vista, o toDas; Huecos, Niveles y Total encienden o apagan cada fila; Quitar las retira",
            "Huecos: antepechos y dinteles; Niveles: plantas en un alzado, caras de los forjados en una sección",
            "Se rehacen con Actualizar")),
        (("ISOMETRIAARQ",), "Isometrías NE, NO, SE y SO del edificio, con líneas ocultas quitadas", (
            "Marque dónde empieza la serie; Esquinas elige cuáles (NE NO SE SO o Todas)",
            "Medidas reales en los ejes del edificio; Actualizar las regenera")),
        (("PERSPECTIVAARQ", "-PERSPECTIVAARQ"), "Perspectiva geométrica del modelo, sin escala", (
            "Observador en planta, objetivo e inserción; previsualización sin alterar el modelo",
            "Ojo y Objetivo: altura sobre Planta; Angulo, Alcance y Marco regulan el encuadre",
            "Nombre, Actualizar y Obsoletas comparten transacción con secciones y alzados",
            "La variante con guion pregunta por texto, sin ventanas ni selectores")),
        (("ALZADOARQ", "-ALZADOARQ"), "Alzado desde el modelo BIM, sin cortar", (
            "Línea del alzado, lado hacia el que se mira e inserción; mismas opciones",
            "U: los cuatro alzados del edificio de una vez, con su nombre por orientación (norte del proyecto)",
            "Cara: designe una cara longitudinal recta; Alcance limita desde dónde se mira",
            "El alzado por cara conserva muro y planta; Linea vuelve a los cuatro puntos",
            "Su ficha cambia la distancia; pasar a Por línea desvincula expresamente los extremos",
            "Obsoletas: actualiza solo las vistas pendientes, en un Deshacer")),
        (("ALZADOSRECINTO", "-ALZADOSRECINTO"), "Serie de alzados interiores de un recinto", (
            "Designe el contorno o rótulo, elija los lados numerados y coloque la serie",
            "Usa las caras interiores reales, también en recintos en L; no mide por ejes",
            "Distancia del observador y separación entre dibujos; una serie = un Deshacer",
            "Las caras curvas se señalan no disponibles; no se supone un desarrollo",
            "Con guion: números de tramo separados por ;, distancia, separación e inserción; sin ventanas")),
        (("VISTASARQ", "-VISTASARQ"), "Gestor de vistas del proyecto", (
            "Lista y filtra nombre, tipo, definición y estado; selecciona el dibujo o su guía",
            "Edita la ficha, actualiza o elimina la vista; conserva notas independientes",
            "Con guion: elija el número de una vista y Actualizar, Eliminar, Dibujo o Guia; Intro cancela")),
    )),
    ("Configuración y ayuda", (
        (("PARAMETROSARQ",), "Opciones generales y valores de partida", (
            "General: usos de recinto, cota mínima de COTAMUROS, norte del proyecto, "
            "armarios en la superficie útil",
            "Valores de partida de muros, pilares, puertas y ventanas")),
        (("AYUDAARQ", "-AYUDAARQ"), "Consultar y ejecutar órdenes desde la ayuda", (
            "Doble clic o Ejecutar abre la orden elegida después de cerrar la ayuda",
            "-AYUDAARQ ejecutar ORDEN usa el despachador público y respeta el perfil activo")),
    )),
    ("Amueblado 2D", (
        (("BLOQUE", "-BLOQUE"), "Biblioteca paramétrica de mobiliario", (
            f"{len(tipos_mobiliario())} piezas: vivienda, cocina, baño, lavandería, instalaciones, exterior y ayudas gráficas",
            f"Galería por familias, búsqueda y {len(ANCLAJES)} esquinas de inserción en el suelo; por defecto posterior izquierda",
            "Tipo / Ancho / Fondo / Alto / Giro / Cota / Punto / Sillas / Modulos / Recinto / Ficha",
            "Favoritos y recientes filtran la galería; Repetir permite colocar varias piezas",
            "Ultimo recupera el último tipo, sin copiar su planta o posición anterior",
            "La variante con guion usa el mismo catálogo y motor, sin abrir cuadros",
            "Mueva, gire, escale y copie con las órdenes nativas; una pieza = un bloque",
            "Mesa de comedor: ancho/fondo incluyen sillas; armario exento; empotrados con ARMARIOBIM",
            "Recinto: amuebla según su uso, con los muebles contra la pared y paso libre delante, sin invadir puertas ni otros muebles; un Deshacer. Objetos 3D para alzados y secciones; ayudas solo 2D")),
    )),
    ("Utilidades: parcela, terreno, hojas y solar (sin datos BIM; no se exportan)", (
        (("VERTPOLY", "VERTICES"), "Parcela: vértices, coordenadas y validación gráfica", (
            "Designe la polilínea cerrada de la parcela y, si quiere, las colindantes",
            "Ficha: tabla de vértices editable (X, Y y lado), figura y validación gráfica",
            "Una polilínea cerrada dentro de la parcela es un enclave: se descuenta y va al GML",
            "Comprueba contorno simple, superficie frente a la catastral, solapes y holguras con colindantes",
            "Importa el GML de parcela de la Sede del Catastro y exporta el GML INSPIRE de la parcela",
            "Aceptar cambia los vértices, numera y coloca el cuadro de coordenadas; un Deshacer",
            "Sin ventana informa por la línea de órdenes")),
        (("CURVAS3D",), "Curvas de nivel y perspectiva del terreno", (
            "Designe las polilíneas de las curvas de nivel",
            "Ficha: cota de cada curva (propia o por orden con base y equidistancia)",
            "Perspectiva axonométrica o cónica, azimut, altura de la mirada y exageración vertical",
            "Eleva las curvas, rotula Z= y dibuja la perspectiva en 2D junto al plano; un Deshacer",
            "Vista de alambre: no oculta las curvas que quedan detrás")),
        (("FORMATO",), "Hoja DIN a escala, alias FP (A4 a A0 o personalizada)", (
            "Ficha: escala 1:E, formato, orientación, inserción por esquina o centro",
            "Recuadro de márgenes UNE-EN ISO 5457 (20 mm encuadernación, 10 mm) y rótulo «A3 · E 1:500»",
            "Punto de inserción y giro con el ratón o en grados, con vista previa",
            "Varias hojas seguidas; capa ARQ-FORMATO; cada hoja, un Deshacer",
            "Opciones en la línea: Escala, Formato, Orientación, Referencia, Márgenes, Texto, Diálogo")),
        (("SOLAR",), "Solar: triangulación con cinta métrica, alias SL", (
            "Designe la línea base (A = extremo más próximo) o Nueva: punto, longitud y dirección",
            "Escriba la distancia medida de A y la de B al nuevo vértice; admite operaciones (2,5+3,10)",
            "Elija el lado con el ratón (vista previa) o Izquierda / Derecha",
            "Rotula las medidas y la superficie; avisa si el triángulo es poco fiable (ángulo < 20°)",
            "1 y 2 encadenan el siguiente triángulo sobre los lados nuevos; Deshacer quita el último",
            "Control: compara la distancia entre dos vértices con la medida en obra",
            "Intro: superficie total y, si quiere, su rótulo; capa ARQ-SOLAR")),
    )),
    ("Órdenes punto a punto (sin datos BIM)", (
        (("-CURVAS3D",), "Curvas de nivel punto a punto, sin ficha", ()),
        (("-VERTPOLY", "-VERTICES"), "Parcela punto a punto con listado, sin ficha", ()),
    )),
)


from .linea_archivos import NOMBRES_ARCHIVOS
from .linea_configuracion import NOMBRES_CONFIGURACION
from .linea_conversion import NOMBRES_CONVERSION
from .linea_edicion import NOMBRES_EDICION
from .linea_fichas import CREACION
from .incidencias_ejecucion import ERRORES_ORDEN

SECCIONES = _SECCIONES_BASE + (("Órdenes sin cuadros de diálogo", tuple(
    (("-" + nombre,), "La misma orden sin cuadros de diálogo",
     ("-" + nombre + ": la misma orden sin cuadros de diálogo",
      "Intro acepta el valor entre <>; Anterior vuelve al campo anterior; Esc cancela."))
    for nombre in (*CREACION, *NOMBRES_CONFIGURACION, *NOMBRES_EDICION, *NOMBRES_ARCHIVOS, *NOMBRES_CONVERSION)
)),)


def ordenes():
    """Todas las órdenes que aparecen en la ayuda."""
    return {o for _t, entradas in SECCIONES for nombres, _r, _d in entradas for o in nombres}


def _etiqueta(nombres):
    return " / ".join(nombres)


def texto(version: str) -> list[str]:
    """La ayuda en líneas de texto, ordenada por secciones y con columnas alineadas."""
    lineas = [f"=== Plugin ARQBIM-CTEX {version} — órdenes ===",
              *textwrap.wrap(INTRODUCCION, 100)]
    ancho = 22
    for titulo, entradas in secciones_visibles():
        lineas.append("")
        lineas.append(f"--- {titulo} ---")
        for nombres, resumen, opciones in entradas:
            etiqueta = _etiqueta(nombres)
            if len(etiqueta) > ancho:
                lineas.append(etiqueta)
                lineas.append(" " * ancho + "— " + resumen)
            else:
                lineas.append(f"{etiqueta:<{ancho}}— {resumen}")
            for opcion in opciones:
                lineas.extend(textwrap.wrap(opcion, 100, initial_indent=" " * (ancho + 2) + "· ",
                                            subsequent_indent=" " * (ancho + 4)))
    return lineas


def secciones_visibles():
    """La ayuda ofrece las mismas órdenes que los menús del perfil activo."""
    from .perfiles import disponible

    resultado = []
    for titulo, entradas in SECCIONES:
        visibles = []
        for nombres, resumen, opciones in entradas:
            permitidos = tuple(nombre for nombre in nombres if disponible(nombre))
            if permitidos:
                visibles.append((permitidos, resumen, opciones))
        if visibles:
            resultado.append((titulo, tuple(visibles)))
    return tuple(resultado)


def _detalle_html(titulo, nombres, resumen, opciones):
    partes = [f"<h3>{html.escape(_etiqueta(nombres))}</h3>",
              f"<p><b>{html.escape(resumen)}</b></p>",
              f"<p style='color:gray'>{html.escape(titulo)}</p>"]
    if opciones:
        partes.append("<ul>" + "".join(f"<li>{html.escape(o)}</li>" for o in opciones)
                      + "</ul>")
    return "".join(partes)


def dialogo(ctx, version: str):
    """Cuadro de ayuda: buscador, árbol por secciones y detalle de la orden elegida."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QDialog,
        QDialogButtonBox,
        QLabel,
        QLineEdit,
        QPushButton,
        QSplitter,
        QTextBrowser,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
    )

    from .ayuda_panel import PanelEsquema
    from .compat import dialog_parent

    dlg = QDialog(dialog_parent(ctx))
    dlg.setWindowTitle(f"Ayuda de ARQBIM-CTEX {version}")
    dlg.resize(1100, 760)
    principal = QVBoxLayout(dlg)
    intro = QLabel(INTRODUCCION)
    intro.setWordWrap(True)
    principal.addWidget(intro)
    buscador = QLineEdit()
    buscador.setPlaceholderText("Buscar una orden o una palabra (p. ej. «muro», «hueco», «IFC»)")
    buscador.setClearButtonEnabled(True)
    principal.addWidget(buscador)
    division = QSplitter(Qt.Horizontal)
    arbol = QTreeWidget()
    arbol.setHeaderLabels(["Orden", "Para qué sirve"])
    arbol.setColumnWidth(0, 250)
    detalle = QTextBrowser()
    panel = PanelEsquema()
    derecha = QSplitter(Qt.Vertical)
    derecha.addWidget(detalle)
    derecha.addWidget(panel)
    derecha.setStretchFactor(0, 1)
    derecha.setStretchFactor(1, 2)
    division.addWidget(arbol)
    division.addWidget(derecha)
    division.setStretchFactor(0, 2)
    division.setStretchFactor(1, 3)
    principal.addWidget(division, 1)
    botones = QDialogButtonBox(QDialogButtonBox.Close)
    boton_ejecutar = QPushButton('Ejecutar la orden elegida')
    boton_ejecutar.setEnabled(False)
    botones.addButton(boton_ejecutar, QDialogButtonBox.ActionRole)
    botones.rejected.connect(dlg.reject)
    principal.addWidget(botones)

    elementos = []
    for titulo, entradas in secciones_visibles():
        seccion = QTreeWidgetItem([titulo, ""])
        fuente = seccion.font(0)
        fuente.setBold(True)
        seccion.setFont(0, fuente)
        arbol.addTopLevelItem(seccion)
        for nombres, resumen, opciones in entradas:
            # Compartir el texto no implica compartir el resultado gráfico de dos órdenes.
            for nombre in nombres:
                hijo = QTreeWidgetItem([nombre, resumen])
                hijo.setData(0, Qt.UserRole, _detalle_html(titulo, (nombre,), resumen, opciones))
                hijo.setData(0, Qt.UserRole + 1, nombre)
                hijo.setToolTip(0, _etiqueta(nombres))
                hijo.setToolTip(1, resumen)
                buscable = " ".join((nombre, resumen, *opciones, titulo)).casefold()
                seccion.addChild(hijo)
                elementos.append((seccion, hijo, buscable))
        seccion.setExpanded(True)

    def mostrar(actual, _anterior=None):
        contenido = actual.data(0, Qt.UserRole) if actual is not None else None
        detalle.setHtml(contenido or "<p>Elija una orden para ver sus opciones.</p>")
        orden = actual.data(0, Qt.UserRole + 1) if actual is not None else None
        boton_ejecutar.setEnabled(bool(orden))
        panel.mostrar(orden or '')

    def elegir(*_argumentos):
        actual = arbol.currentItem()
        nombre = actual.data(0, Qt.UserRole + 1) if actual is not None else None
        if nombre:
            dlg.orden_a_ejecutar = nombre
            dlg.accept()

    def filtrar(texto_buscado):
        palabras = texto_buscado.casefold().split()
        visibles = {}
        for seccion, hijo, buscable in elementos:
            ver = all(p in buscable for p in palabras)
            hijo.setHidden(not ver)
            visibles[id(seccion)] = visibles.get(id(seccion), False) or ver
        for i in range(arbol.topLevelItemCount()):
            seccion = arbol.topLevelItem(i)
            seccion.setHidden(not visibles.get(id(seccion), False))
            seccion.setExpanded(True)

    arbol.currentItemChanged.connect(mostrar)
    arbol.itemDoubleClicked.connect(elegir)
    boton_ejecutar.clicked.connect(elegir)
    buscador.textChanged.connect(filtrar)
    mostrar(None)
    dlg.buscador, dlg.arbol, dlg.detalle = buscador, arbol, detalle   # para las pruebas
    dlg.esquema = panel
    dlg.boton_ejecutar = boton_ejecutar
    dlg.orden_a_ejecutar = None
    return dlg


def mostrar_ayuda(ctx, version: str) -> None:
    """Abre el cuadro de ayuda; sin ventana (o si falla), escribe la ayuda ordenada."""
    from .bim_dialogs import available
    if available(ctx):
        try:
            cuadro = dialogo(ctx, version)
            if cuadro.exec() == 1:
                return cuadro.orden_a_ejecutar
            return None
        except ERRORES_ORDEN as exc:  # la ayuda nunca debe dejar sin texto
            ctx.echo(f"AYUDAARQ: no se pudo abrir el cuadro ({type(exc).__name__}); "
                     "se muestra en la línea de órdenes.")
    for linea in texto(version):
        ctx.echo(linea)
    return None


def ejecutar(ctx, nombre):
    """Solo una orden registrada y permitida; se despacha después de cerrar la ayuda."""
    from .perfiles import disponible, mensaje_no_disponible
    orden = str(nombre).strip().upper()
    if orden not in ordenes():
        ctx.echo('AYUDAARQ: orden desconocida: ' + orden)
        return False
    if not disponible(orden):
        ctx.echo(mensaje_no_disponible(orden))
        return False
    ctx.run_command(orden)
    return True


def textual(ctx, *argumentos):
    from . import version_actual
    if len(argumentos) == 2 and str(argumentos[0]).casefold() == 'ejecutar':
        return ejecutar(ctx, argumentos[1])
    if argumentos:
        ctx.echo('-AYUDAARQ: use ejecutar ORDEN, o consulte la lista sin argumentos')
        return False
    for linea in texto(version_actual()):
        ctx.echo(linea)
    return True
