# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: municipios de las zonas I y II de radón (DB-HS 6, apéndice B). Generado: no se edita a mano.
"""Apéndice B del DB-HS 6: municipios por provincia y zona, tal como los escribe el documento.

Lo escribe ``scripts/generar_radon_municipios.py`` desde el PDF oficial. Las provincias llevan el
nombre del Anejo B del DB-HE. Un municipio que no está aquí no figura en el apéndice."""

PDF_SHA256 = "9552bf50f2d0cc7351dd8308e0e1c224d7ce38a95ed559f8a2863ecdcc172d42"
#: {provincia: (zona I, zona II)}
MUNICIPIOS = {
    "Albacete": (
        'Lezuza|Pétrola|Yeste',
        '',
    ),
    "Almería": (
        'Abla|Alcolea|Alcóntar|Almócita|Armuña de Almanzora|Bayarque|Beires|Fiñana|Instinción|Lúcar|'
        'Níjar|Oria|Padules|Rágol|Sorbas|Suflí|Tabernas|Taberno|Tíjola|Turrillas',
        'Abrucena|Alboloduy|Alcudia de Monteagud|Bacares|Bayárcal|Benitagla|Benizalón|Castro de Filabres|'
        'Chercos|Gérgal|Laroya|Las Tres Villas|Lubrín|Nacimiento|Ohanes|Olula de Castro|Paterna del Río|'
        'Senés|Serón|Sierro|Tahal|Uleila del Campo|Velefique',
    ),
    "Araba/Álava": (
        'Aramaio|Arratzua-Ubarrundia|Asparrena|Barrundia|Legutio|Moreda de Álava/Moreda Araba|Oyón-Oion',
        '',
    ),
    "Asturias": (
        'Aller|Belmonte de Miranda|Candamo|Cangas del Narcea|Castrillón|Castropol|Degaña|El Franco|Gijón|'
        'Grado|Grandas de Salime|Ibias|Illano|Illas|Las Regueras|Laviana|Lena|Llanera|Mieres|Oviedo|'
        'Pesoz|Pravia|Ribera de Arriba|Salas|San Martín de Oscos|San Martín del Rey Aurelio|'
        'San Tirso de Abres|Santa Eulalia de Oscos|Santo Adriano|Siero|Somiedo|Soto del Barco|'
        'Tapia de Casariego|Taramundi|Teverga|Vegadeo|Villanueva de Oscos|Villayón',
        'Allande|Amieva|Boal|Coaña|Cudillero|Muros de Nalón|Navia|Ponga|Tineo|Valdés|Yernes y Tameza',
    ),
    "Badajoz": (
        'Alange|Aljucén|Almendralejo|Azuaga|Badajoz|Barcarrota|Benquerencia de la Serena|Berlanga|'
        'Burguillos del Cerro|Cabeza la Vaca|Campillo de Llerena|Carmonita|Cheles|Cordobilla de Lácara|'
        'Corte de Peleas|Cristina|Don Álvaro|Entrín Bajo|Fuente del Maestre|Fuentes de León|Garlitos|'
        'Granja de Torrehermosa|Guadiana del Caudillo|Higuera de Llerena|Hornachos|La Codosera|'
        'La Garrovilla|La Zarza|Lobón|Los Santos de Maimona|Maguilla|Malcocinado|Malpartida de la Serena|'
        'Manchita|Medellín|Montijo|Oliva de la Frontera|Oliva de Mérida|Palomas|Puebla de la Calzada|'
        'Puebla del Prior|Pueblonuevo del Guadiana|Segura de León|Solana de los Barros|Talavera la Real|'
        'Torremayor|Torremejía|Trujillanos|Valdelacalzada|Valencia del Mombuey|Valencia del Ventoso|'
        'Valle de la Serena|Valverde de Burguillos|Villafranca de los Barros|Villagonzalo|'
        'Villanueva del Fresno|Zahínos',
        'Acedera|Ahillones|Alburquerque|Alconchel|Alconera|Almendral|Atalaya|Baterno|Cabeza del Buey|'
        'Calera de León|Calzadilla de los Barros|Campanario|Capilla|Casas de Don Pedro|Casas de Reina|'
        'Castilblanco|Castuera|El Carrascalejo|Esparragalejo|Esparragosa de la Serena|Esparragosa de Lares|'
        'Feria|Fuenlabrada de los Montes|Fuente de Cantos|Garbayuela|Guareña|Helechosa de los Montes|'
        'Herrera del Duque|Higuera de la Serena|Higuera de Vargas|Higuera la Real|Jerez de los Caballeros|'
        'La Coronada|La Haba|La Lapa|La Morera|La Parra|La Roca de la Sierra|Llera|Magacela|'
        'Medina de las Torres|Mérida|Mirandilla|Monesterio|Montemolín|Monterrubio de la Serena|'
        'Navalvillar de Pela|Nogales|Olivenza|Orellana de la Sierra|Orellana la Vieja|Peñalsordo|'
        'Peraleda del Zaucejo|Puebla de Alcocer|Puebla de Obando|Puebla de Sancho Pérez|Puebla del Maestre|'
        'Quintana de la Serena|Reina|Rena|Risco|Salvaleón|Salvatierra de los Barros|San Pedro de Mérida|'
        'San Vicente de Alcántara|Sancti-Spíritus|Santa Marta|Siruela|Talarrubias|Táliga|Tamurejo|'
        'Torre de Miguel Sesmero|Trasierra|Usagre|Valdecaballeros|Valdetorres|Valle de Matamoros|'
        'Valverde de Llerena|Valverde de Mérida|Villanueva de la Serena|Villar de Rena|Villar del Rey|'
        'Villarta de los Montes|Zafra|Zalamea de la Serena|Zarza-Capilla',
    ),
    "Balears, Illes": (
        'Alaró|Artà|Bunyola|Capdepera|Deià|Es Migjorn Gran|Esporles|Felanitx|Ferreries|Fornalutx|'
        'Lloret de Vistalegre|Lloseta|Manacor|Montuïri|Sant Antoni de Portmany|Sant Joan|'
        'Sant Joan de Labritja|Sant Llorenç des Cardassar|Santa Eulària des Riu|Selva|ses Salines|Sineu|'
        'Sóller|Son Servera|Valldemossa',
        '',
    ),
    "Barcelona": (
        'Abrera|Aiguafreda|Artés|Avinyó|Badia del Vallès|Balenyà|Balsareny|Barberà del Vallès|Barcelona|'
        'Calldetenes|Callús|Campins|Canovelles|Cardedeu|Castellar del Vallès|Castellbisbal|'
        'Castellfollit de Riubregós|Castellgalí|Centelles|Cerdanyola del Vallès|Cervelló|'
        'Corbera de Llobregat|Cornellà de Llobregat|El Brull|El Papiol|El Pont de Vilomara i Rocafort|'
        'El Prat de Llobregat|Esparreguera|Esplugues de Llobregat|Fogars de Montclús|Folgueroles|Gelida|'
        'Gisclareny|Granollers|Gurb|La Llagosta|La Palma de Cervelló|La Pobla de Lillet|'
        "Les Franqueses del Vallès|Les Masies de Roda|Les Masies de Voltregà|L'Hospitalet de Llobregat|"
        "Lliçà d'Amunt|Lliçà de Vall|Malla|Manlleu|Manresa|Martorell|Matadepera|Molins de Rei|"
        'Mollet del Vallès|Monistrol de Calders|Montesquiu|Montmeló|Navarcles|Navàs|Olesa de Montserrat|'
        'Orís|Palau-solità i Plegamans|Pallejà|Parets del Vallès|Polinyà|Premià de Mar|Ripollet|'
        'Roda de Ter|Rubí|Sabadell|Saldes|Sallent|Sant Adrià de Besòs|Sant Andreu de la Barca|'
        'Sant Boi de Llobregat|Sant Cugat del Vallès|Sant Esteve de Palautordera|Sant Feliu de Codines|'
        'Sant Feliu de Llobregat|Sant Joan de Vilatorrada|Sant Joan Despí|Sant Julià de Cerdanyola|'
        'Sant Julià de Vilatorta|Sant Just Desvern|Sant Llorenç Savall|Sant Martí de Centelles|'
        'Sant Mateu de Bages|Sant Pere de Torelló|Sant Pere de Vilamajor|Sant Quirze de Besora|'
        'Sant Quirze del Vallès|Sant Vicenç de Castellet|Sant Vicenç de Torelló|Sant Vicenç dels Horts|'
        'Santa Coloma de Cervelló|Santa Eugènia de Berga|Santa Perpètua de Mogoda|Sentmenat|Seva|Súria|'
        'Taradell|Tavèrnoles|Terrassa|Tona|Torelló|Vic|Viladecans|Viladecavalls|Vilassar de Mar',
        'Alella|Arenys de Mar|Arenys de Munt|Argentona|Badalona|Bagà|Bigues i Riells|Cabrera de Mar|'
        "Cabrils|Caldes de Montbui|Caldes d'Estrac|Calella|Canet de Mar|Castellar de n'Hug|Dosrius|"
        'El Masnou|Figaró-Montmany|Fogars de la Selva|Gualba|Guardiola de Berguedà|La Garriga|'
        "La Roca del Vallès|L'Ametlla del Vallès|Llinars del Vallès|Malgrat de Mar|Martorelles|Mataró|"
        'Montcada i Reixac|Montgat|Montornès del Vallès|Òrrius|Palafolls|Pineda de Mar|Premià de Dalt|'
        'Sant Andreu de Llavaneres|Sant Cebrià de Vallalta|Sant Celoni|Sant Fost de Campsentelles|'
        "Sant Iscle de Vallalta|Sant Pol de Mar|Sant Sadurní d'Osormort|Sant Vicenç de Montalt|"
        'Santa Coloma de Gramenet|Santa Eulàlia de Ronçana|Santa Maria de Martorelles|'
        'Santa Maria de Palautordera|Santa Susanna|Teià|Tiana|Tordera|Vallgorguina|Vallromanes|'
        'Vilalba Sasserra|Vilanova de Sau|Vilanova del Vallès|Vilassar de Dalt',
    ),
    "Bizkaia": (
        'Abadiño|Abanto y Ciérvana-Abanto Zierbena|Alonsotegi|Arantzazu|Areatza|Arrigorriaga|Artea|'
        'Artzentales|Atxondo|Balmaseda|Barakaldo|Basauri|Bilbao|Durango|Elorrio|Etxebarri|Galdames|'
        'Gordexola|Güeñes|Izurtza|Karrantza Harana/Valle de Carranza|Mañaria|Muskiz|Otxandio|Sopuerta|'
        'Trucios-Turtzioz|Ubide|Ugao-Miraballes|Zalla|Zaratamo|Zeanuri|Zierbena',
        '',
    ),
    "Burgos": (
        'Alcocero de Mola|Arlanzón|Arraya de Oca|Atapuerca|Bañuelos de Bureba|Barbadillo del Mercado|'
        'Barbadillo del Pez|Barrios de Colina|Bascuñana|Belorado|Brazacorta|Burgos|Cabeza Alta|Campolara|'
        'Carcedo de Burgos|Cardeñajimeno|Cardeñuela Riopico|Carrias|Cascajares de la Sierra|'
        'Castil de Peones|Castrillo del Val|Castrojeriz|Cebrecos|Cerezo de Río Tirón|Cerratón de Juarros|'
        'Contreras|Covarrubias|Cuevas de San Clemente|Espinosa de los Monteros|Espinosa del Camino|'
        'Fresneda de la Sierra Tirón|Fresneña|Fresno de Río Tirón|Fresno de Rodilla|Hortigüela|'
        'Huerta de Arriba|Hurones|Ibeas de Juarros|Jaramillo de la Fuente|Jaramillo Quemado|'
        'Junta de Traslaloma|Jurisdicción de Lara|La Revilla y Ahedo|Los Ausines|Mambrillas de Lara|'
        'Mecerreyes|Medina de Pomar|Merindad de Montija|Monasterio de Rodilla|Monterrubio de la Demanda|'
        'Nebreda|Neila|Orbaneja Riopico|Palazuelos de la Sierra|Pedrosa del Páramo|Pedrosa del Príncipe|'
        'Peñaranda de Duero|Pineda de la Sierra|Pinilla de los Moros|Prádanos de Bureba|Pradoluengo|'
        'Puentedura|Quintanapalla|Quintanavides|Quintanilla del Agua y Tordueles|Quintanilla San García|'
        'Rábanos|Redecilla del Campo|Revilla del Campo|Riocavado de la Sierra|Rubena|Salas de los Infantes|'
        'San Adrián de Juarros|San Millán de Lara|San Vicente del Valle|Santa Cruz del Valle Urbión|'
        'Santa Inés|Santa María del Invierno|Santa Olalla de Bureba|Sasamón|Solarana|Tinieblas de la Sierra|'
        'Torrelara|Tosantos|Vallarta de Bureba|Valle de Mena|Valle de Oca|Valle de Valdelaguna|'
        'Valluércanes|Valmala|Villaescusa la Sombría|Villaespasa|Villafranca Montes de Oca|Villagalijo|'
        'Villambistia|Villamiel de la Sierra|Villasur de Herreros|Villegas|Villoruebo|Viloria de Rioja|'
        'Vizcaínos',
        '',
    ),
    "Cantabria": (
        'Anievas|Arenas de Iguña|Arredondo|Bárcena de Pie de Concha|Cabezón de la Sal|Cabezón de Liébana|'
        'Cabuérniga|Camaleño|Camargo|Castro-Urdiales|Cieza|Cillorigo de Liébana|El Astillero|'
        'Entrambasaguas|Guriezo|Hazas de Cesto|Hermandad de Campoo de Suso|Liendo|Liérganes|'
        'Los Corrales de Buelna|Los Tojos|Marina de Cudeyo|Mazcuerras|Medio Cudeyo|Meruelo|Molledo|'
        'Penagos|Pesaguero|Piélagos|Polaciones|Potes|Rasines|Reocín|Ribamontán al Mar|'
        'Ribamontán al Monte|Riotuerto|Ruente|Ruesga|San Felices de Buelna|San Pedro del Romeral|'
        'Santa Cruz de Bezana|Santander|Solórzano|Tudanca|Udías|Valle de Villaverde|Vega de Liébana|'
        'Vega de Pas|Villaescusa|Voto',
        'San Roque de Riomiera',
    ),
    "Castellón/Castelló": (
        'Alcudia de Veo|Algimia de Almonacid|Almedíjar|Arañuel|Azuébar|Castillo de Villamalefa|Chóvar|'
        'Gaibiel|Higueras|Matet|Pavías|Torralba del Pinar|Vall de Almonacid|Zucaina',
        '',
    ),
    "Ceuta": (
        '',
        'Ceuta',
    ),
    "Ciudad Real": (
        'Abenójar|Albaladejo|Alcoba|Almadén|Almadenejos|Almedina|Almuradiel|Brazatortas|Cabezarados|'
        'Calzada de Calatrava|Castellar de Santiago|Chillón|Cózar|El Robledo|Fernán Caballero|Fuencaliente|'
        'Fuente el Fresno|Guadalmez|Las Labores|Los Cortijos|Malagón|Navas de Estena|Porzuna|'
        'Puebla de Don Rodrigo|Puebla del Príncipe|Puertollano|Retuerta del Bullaque|Saceruela|'
        'Santa Cruz de los Cáñamos|Santa Cruz de Mudela|Solana del Pino|Terrinches|Torre de Juan Abad|'
        'Torrenueva|Valdemanco del Esteras|Villamanrique|Villanueva de los Infantes|Villarrubia de los Ojos|'
        'Villarta de San Juan|Viso del Marqués',
        'Agudo|Alamillo|Almodóvar del Campo|Anchuras|Arroba de los Montes|Cabezarrubias del Puerto|'
        'Fontanarejo|Hinojosas de Calatrava|Horcajo de los Montes|Mestanza|Navalpino|Piedrabuena|'
        'Puerto Lápice|San Lorenzo de Calatrava',
    ),
    "Coruña, A": (
        'Melide|San Sadurniño',
        'A Baña|A Capela|A Coruña|A Laracha|A Pobra do Caramiñal|Abegondo|Ames|Aranga|Ares|Arteixo|'
        'Arzúa|As Pontes de García Rodríguez|Bergondo|Betanzos|Boimorto|Boiro|Boqueixón|Brión|'
        'Cabana de Bergantiños|Cabanas|Camariñas|Cambre|Carballo|Cariño|Carnota|Carral|Cedeira|Cee|'
        'Cerceda|Coirós|Corcubión|Coristanco|Culleredo|Curtis|Dodro|Dumbría|Fene|Ferrol|Fisterra|'
        'Frades|Irixoa|Laxe|Lousame|Malpica de Bergantiños|Mañón|Mazaricos|Mesía|Miño|Moeche|Monfero|'
        'Mugardos|Muros|Muxía|Narón|Neda|Negreira|Noia|O Pino|Oleiros|Ordes|Oroso|Ortigueira|Outes|'
        'Oza-Cesuras|Paderne|Padrón|Ponteceso|Pontedeume|Porto do Son|Rianxo|Ribeira|Rois|Sada|'
        'Santa Comba|Santiago de Compostela|Santiso|Teo|Toques|Tordoia|Touro|Trazo|Val do Dubra|'
        'Valdoviño|Vedra|Vilarmaior|Vilasantar|Vimianzo|Zas',
    ),
    "Cuenca": (
        'Arguisuelas|Beamud|Campillos-Sierra|Carboneras de Guadazaón|Cardenete|Casas de los Pinos|Fuentes|'
        'Graja de Campalbo|Henarejos|Huerta del Marquesado|Laguna del Marquesado|Landete|'
        'Monteagudo de las Salinas|Mota del Cuervo|Osa de la Vega|Reíllo|San Clemente|Santa Cruz de Moya|'
        'Talayuelas|Valdemeca|Valdemoro-Sierra',
        '',
    ),
    "Cáceres": (
        'Alagón del Río|Alcollarín|Almoharín|Coria|Herguijuela|Holguera|Huélaga|La Granja|'
        'Madrigal de la Vera|Madrigalejo|Moraleja|Portezuelo|Pueblonuevo de Miramontes|'
        'Santa Cruz de la Sierra|Talayuela|Valdemorales|Vegaviana|Villamesías|Zarza la Mayor',
        'Abadía|Abertura|Acebo|Acehúche|Aceituna|Ahigal|Albalá|Alcántara|Alcuéscar|Aldea del Cano|'
        'Aldeacentenera|Aldeanueva de la Vera|Aldeanueva del Camino|Alía|Aliseda|Arroyo de la Luz|'
        'Arroyomolinos|Arroyomolinos de la Vera|Baños de Montemayor|Barrado|Belvís de Monroy|Benquerencia|'
        'Berrocalejo|Berzocana|Bohonal de Ibor|Botija|Brozas|Cabañas del Castillo|Cabezabellosa|'
        'Cabezuela del Valle|Cabrero|Cáceres|Cadalso|Calzadilla|Caminomorisco|Campillo de Deleitosa|'
        'Campo Lugar|Cañamero|Cañaveral|Carbajo|Carrascalejo|Casar de Cáceres|Casar de Palomero|'
        'Casares de las Hurdes|Casas de Don Antonio|Casas de Don Gómez|Casas de Millán|Casas de Miravete|'
        'Casas del Castañar|Casas del Monte|Casillas de Coria|Castañar de Ibor|Ceclavín|Cedillo|Cerezo|'
        'Cilleros|Collado de la Vera|Conquista de la Sierra|Cuacos de Yuste|Deleitosa|Descargamaría|'
        'El Torno|Eljas|Escurial|Fresnedoso de Ibor|Garciaz|Garganta la Olla|Gargantilla|Gargüera|'
        'Garrovillas de Alconétar|Garvín|Gata|Guadalupe|Guijo de Coria|Guijo de Galisteo|'
        'Guijo de Granadilla|Guijo de Santa Bárbara|Hernán-Pérez|Herrera de Alcántara|Herreruela|Hervás|'
        'Higuera|Hinojal|Hoyos|Ibahernando|Jaraicejo|Jaraíz de la Vera|Jarandilla de la Vera|Jarilla|'
        'Jerte|La Aldea del Obispo|La Cumbre|La Garganta|La Pesga|Ladrillar|Logrosán|Losar de la Vera|'
        'Madroñera|Malpartida de Cáceres|Malpartida de Plasencia|Marchagaz|Mata de Alcántara|Membrío|'
        'Mesas de Ibor|Miajadas|Millanes|Mirabel|Mohedas de Granadilla|Monroy|Montánchez|Montehermoso|'
        'Navaconcejo|Navalmoral de la Mata|Navalvillar de Ibor|Navas del Madroño|Navezuelas|Nuñomoral|'
        'Oliva de Plasencia|Palomero|Pasarón de la Vera|Pedroso de Acim|Peraleda de San Román|'
        'Perales del Puerto|Pescueza|Piedras Albas|Pinofranqueado|Piornal|Plasencia|Plasenzuela|Portaje|'
        'Pozuelo de Zarzón|Puerto de Santa Cruz|Rebollar|Robledillo de Gata|Robledillo de la Vera|'
        'Robledillo de Trujillo|Robledollano|Romangordo|Ruanes|Salorino|Salvatierra de Santiago|'
        'San Martín de Trevejo|Santa Ana|Santa Cruz de Paniagua|Santa Marta de Magasca|Santiago de Alcántara|'
        'Santiago del Campo|Santibáñez el Alto|Santibáñez el Bajo|Segura de Toro|Serradilla|Serrejón|'
        'Sierra de Fuentes|Talaván|Talaveruela de la Vera|Tejeda de Tiétar|Tornavacas|Torre de Don Miguel|'
        'Torre de Santa María|Torrecilla de los Ángeles|Torrecillas de la Tiesa|Torrejón el Rubio|'
        'Torrejoncillo|Torremenga|Torremocha|Torreorgaz|Torrequemada|Trujillo|Valdastillas|'
        'Valdecañas de Tajo|Valdefuentes|Valdehúncar|Valdelacasa de Tajo|Valdeobispo|Valencia de Alcántara|'
        'Valverde de la Vera|Valverde del Fresno|Viandar de la Vera|Villa del Campo|Villa del Rey|Villamiel|'
        'Villanueva de la Sierra|Villanueva de la Vera|Villar de Plasencia|Villar del Pedroso|'
        'Villasbuenas de Gata|Zarza de Granadilla|Zarza de Montánchez|Zorita',
    ),
    "Córdoba": (
        'Almodóvar del Río|Belmez|Espiel|Hornachuelos|La Granjuela|Los Blázquez|Palma del Río|Peñarroya-'
        'Pueblonuevo|Posadas|Villafranca de Córdoba|Villaharta',
        'Alcaracejos|Añora|Belalcázar|Cardeña|Conquista|Córdoba|Dos Torres|El Guijo|El Viso|'
        'Fuente la Lancha|Fuente Obejuna|Hinojosa del Duque|Obejo|Pedroche|Pozoblanco|Santa Eufemia|'
        'Torrecampo|Valsequillo|Villanueva de Córdoba|Villanueva del Duque|Villanueva del Rey|Villaralto',
    ),
    "Gipuzkoa": (
        'Abaltzisketa|Aia|Aizarnazabal|Albiztur|Alegia|Alkiza|Altzaga|Altzo|Amezketa|Anoeta|Arama|'
        'Aretxabaleta|Arrasate/Mondragón|Asteasu|Ataun|Azkoitia|Azpeitia|Baliarrain|Beasain|Beizama|'
        'Belauntza|Berastegi|Berrobi|Bidania-Goiatz|Deba|Elduain|Errezil|Eskoriatza|Ezkio-Itsaso|'
        'Gabiria|Gaintza|Gaztelu|Hernialde|Hondarribia|Ibarra|Idiazabal|Ikaztegieta|Irun|Irura|'
        'Itsasondo|Larraul|Lazkao|Leaburu|Legazpi|Legorreta|Leintz-Gatzaga|Lezo|Lizartza|Mendaro|'
        'Mutiloa|Mutriku|Oiartzun|Olaberria|Ordizia|Orendain|Orexa|Orio|Ormaiztegi|Segura|Tolosa|'
        'Urretxu|Villabona|Zaldibia|Zarautz|Zegama|Zerain|Zestoa|Zizurkil|Zumaia|Zumarraga',
        '',
    ),
    "Girona": (
        'Agullana|Aiguaviva|Albanyà|Argelaguer|Banyoles|Besalú|Bescanó|Beuda|Boadella i les Escaules|'
        "Bolvir|Bordils|Breda|Cabanelles|Cabanes|Camós|Campdevànol|Campllong|Canet d'Adri|Cantallops|"
        "Capmany|Castelló d'Empúries|Celrà|Cervià de Ter|Cistella|Corçà|Cornellà del Terri|"
        "Cruïlles, Monells i Sant Sadurní de l'Heura|Darnius|El Far d'Empordà|Figueres|Flaçà|Foixà|"
        "Fontcoberta|Forallac|Fortià|Girona|Gombrèn|Isòvol|Juià|La Bisbal d'Empordà|La Cellera de Ter|"
        "La Pera|La Vajol|La Vall de Bianya|La Vall d'en Bas|L'Armentera|Les Llosses|Les Planes d'Hostoles|"
        "Les Preses|L'Escala|Llambilles|Llers|Llívia|Maçanet de Cabrenys|Madremanya|Maià de Montcal|"
        'Masarac|Mieres|Mollet de Peralada|Montagut i Oix|Navata|Olot|Palau-sator|Palau-saverdera|'
        'Palol de Revardit|Pals|Parlavà|Pau|Pedret i Marzà|Peralada|Pont de Molins|Porqueres|Puigcerdà|'
        'Quart|Regencós|Ripoll|Riudaura|Riudellots de la Selva|Riumors|Rupià|Salt|'
        'Sant Aniol de Finestres|Sant Feliu de Pallerols|Sant Ferriol|Sant Gregori|Sant Jaume de Llierca|'
        'Sant Joan de les Abadesses|Sant Joan de Mollet|Sant Jordi Desvalls|Sant Julià de Ramis|'
        'Sant Julià del Llor i Bonmatí|Sant Llorenç de la Muga|Sant Martí de Llémena|Sant Martí Vell|'
        'Sant Miquel de Campmajor|Sant Pau de Segúries|Sant Pere Pescador|Santa Pau|Sarrià de Ter|Serinyà|'
        'Siurana|Torrent|Torroella de Fluvià|Tortellà|Ullastret|Vallfogona de Ripollès|Ventalló|'
        'Vilabertran|Vilablareix|Vilafant|Vilajuïga|Vilamacolum|Vilamalla|Vilanant|Vila-sacra|'
        "Vilobí d'Onyar",
        'Alp|Amer|Anglès|Arbúcies|Begur|Biure|Blanes|Brunyola|Cadaqués|Caldes de Malavella|Calonge|'
        "Campelles|Camprodon|Cassà de la Selva|Castell-Platja d'Aro|Colera|Das|El Port de la Selva|"
        'Espinelves|Espolla|Fontanals de Cerdanya|Garriguella|Ger|Guils de Cerdanya|Hostalric|La Jonquera|'
        'La Selva de Mar|Llagostera|Llanars|Llançà|Lloret de Mar|Maçanet de la Selva|Massanes|Meranges|'
        'Molló|Mont-ras|Ogassa|Osor|Palafrugell|Palamós|Pardines|Planoles|Portbou|Queralbs|Rabós|'
        'Ribes de Freser|Riells i Viabrea|Riudarenes|Roses|Sant Climent Sescebes|Sant Feliu de Buixalleu|'
        "Sant Feliu de Guíxols|Sant Hilari Sacalm|Santa Coloma de Farners|Santa Cristina d'Aro|Setcases|"
        'Sils|Susqueda|Toses|Tossa de Mar|Urús|Vall-llobrega|Vidreres|Viladrau|Vilallonga de Ter|'
        'Vilamaniscle',
    ),
    "Granada": (
        'Albondón|Albuñán|Albuñol|Almegíjar|Almuñécar|Bérchules|Cádiar|Cástaras|Cenes de la Vega|'
        'Cogollos de Guadix|Guadix|Güéjar Sierra|Huéneja|Ítrabo|Jete|Juviles|Lobras|Lújar|Murtas|'
        'Otívar|Pinos Genil|Polopos|Quéntar|Rubite|Salobreña|Sorvilán|Torvizcón|Turón|Ugíjar|'
        'Valle del Zalabí',
        'Aldeire|Alpujarra de la Sierra|Alquife|Baza|Bubión|Busquístar|Caniles|Capileira|Dólar|Ferreira|'
        'Gor|Jerez del Marquesado|La Calahorra|La Taha|Lanteira|Lugros|Monachil|Nevada|Pampaneira|'
        'Pórtugos|Soportújar|Trevélez|Válor',
    ),
    "Guadalajara": (
        'Alcolea del Pinar|Alcoroches|Alovera|Alustante|Angón|Anquela del Pedregal|Arbancón|Argecilla|'
        'Atienza|Azuqueca de Henares|Bañuelos|Cabanillas del Campo|Campillo de Dueñas|Campillo de Ranas|'
        'Campisábalos|Cantalojas|Casa de Uceda|Checa|Chiloeches|Cincovillas|Cogolludo|Congostrina|'
        'El Casar|El Cubillo de Uceda|El Pedregal|El Pobo de Dueñas|Espinosa de Henares|Establés|'
        'Estriégana|Fontanar|Fuentelahiguera de Albatages|Galápagos|Galve de Sorbe|Guadalajara|Henche|'
        'Heras de Ayuso|Hita|Hombrados|Humanes|Jadraque|Jirueque|La Mierla|La Miñosa|'
        'La Olmeda de Jadraque|La Yunta|Ledanca|Majaelrayo|Málaga del Fresno|Malaguilla|Maranchón|'
        'Marchamalo|Matarrubia|Matillas|Medranda|Membrillera|Miedes de Atienza|Mochales|Mohernando|'
        'Monasterio|Morenilla|Orea|Pálmaces de Jadraque|Pinilla de Jadraque|Prádena de Atienza|'
        'Puebla de Beleña|Puebla de Valles|Quer|Rebollosa de Jadraque|Retiendas|Riofrío del Llano|'
        'Robledillo de Mohernando|Robledo de Corpes|San Andrés del Congosto|Saúca|Semillas|Setiles|'
        'Sigüenza|Somolinos|Tartanedo|Tordelrábano|Tordesilos|Torre del Burgo|Torrejón del Rey|'
        'Torremocha del Campo|Torrubia|Tortuero|Uceda|Valdearenas|Valdeaveruelo|Valdenuño Fernández|'
        'Valdepeñas de la Sierra|Valdesotos|Villanueva de la Torre|Villaseca de Henares|Villaseca de Uceda|'
        'Viñuelas|Yunquera de Henares',
        'Arroyo de las Fraguas|Bustares|Condemios de Arriba|El Cardoso de la Sierra|El Ordial|'
        'Gascueña de Bornova|Hiendelaencina|La Bodera|La Huerce|Las Navas de Jadraque|Tamajón|'
        'Valverde de los Arroyos|Villares de Jadraque|Zarzuela de Jadraque',
    ),
    "Huelva": (
        'Alájar|Alosno|Aracena|Aroche|Ayamonte|Berrocal|Cabezas Rubias|Calañas|Cortegana|Cortelazor|'
        'Cumbres de Enmedio|Cumbres de San Bartolomé|El Almendro|El Cerro de Andévalo|Higuera de la Sierra|'
        'Jabugo|La Granada de Río-Tinto|La Nava|Linares de la Sierra|Nerva|Paterna del Campo|'
        'Puebla de Guzmán|Puerto Moral|Santa Ana la Real|Santa Bárbara de Casa|Valdelarco|'
        'Valverde del Camino|Villanueva de los Castillejos|Zalamea la Real|Zufre',
        'Almonaster la Real|Arroyomolinos de León|Cala|Cañaveral de León|Cumbres Mayores|Encinasola|'
        'Hinojales|Rosal de la Frontera',
    ),
    "Huesca": (
        'Albalate de Cinca|Albelda|Alcalá del Obispo|Alcolea de Cinca|Almudévar|Almuniente|Antillón|'
        'Barbuñales|Belver de Cinca|Beranuy|Berbegal|Bielsa|Biescas|Binaced|Bisaurri|Capdesaso|'
        'Casbas de Huesca|Castejón del Puente|Chía|Fraga|Grañén|Huesca|Ilche|Isábena|Laluenga|Lalueza|'
        'Lanaja|Laperdiguera|Lascellas-Ponzano|Loarre|Loporzano|Monflorite-Lascasas|Monzón|Osso de Cinca|'
        'Peralta de Alcofea|Plan|Poleñino|Puente de Montañana|Puente la Reina de Jaca|Pueyo de Santa Cruz|'
        'Quicena|Salillas|San Miguel del Cinca|Sariñena|Seira|Sena|Sesué|Siétamo|Sopeira|Tardienta|'
        'Tella-Sin|Tierz|Torralba de Aragón|Torrente de Cinca|Torres de Alcanadre|Torres de Barbués|Vicién|'
        'Villanova|Villanueva de Sigena',
        'Aisa|Benasque|Canfranc|Castejón de Sos|Gistaín|Hoz de Jaca|Jaca|Laspaúles|Montanuy|Panticosa|'
        'Sahún|Sallent de Gállego|San Juan de Plan',
    ),
    "Jaén": (
        'Aldeaquemada|Arroyo del Ojanco|Baños de la Encina|Cabra del Santo Cristo|Carboneros|'
        'Chiclana de Segura|Cuarto del Madroño|Génave|Ibros|La Puerta de Segura|Lupión|Marmolejo|Montizón|'
        'Navas de San Juan|Pozo Alcón|Puente de Génave|Santiago-Pontones|Torreblascopedro|'
        'Torres de Albánchez|Vilches|Villanueva de la Reina',
        'Andújar|Guarromán|Linares|Santa Elena',
    ),
    "León": (
        'Acebedo|Arganza|Bembibre|Berlanga del Bierzo|Boca de Huérgano|Boñar|Borrenes|Brazuelo|Burón|'
        'Cabañas Raras|Cabrillanes|Cacabelos|Camponaraya|Cármenes|Carracedelo|Carrocera|'
        'Castrillo de Cabrera|Castrillo de la Valduerna|Castrocalbón|Castrocontrigo|Castropodame|Crémenes|'
        'Cuadros|Cubillos del Sil|Destriana|Escobar de Campos|Fabero|Folgoso de la Ribera|'
        'Gordaliza del Pino|Gradefes|Grajal de Campos|Joarilla de las Matas|La Bañeza|La Pola de Gordón|'
        'La Robla|Las Omañas|Lucillo|Luyego|Magaz de Cepeda|Maraña|Matallana de Torío|Molinaseca|'
        'Noceda del Bierzo|Oseja de Sajambre|Palacios de la Valduerna|Posada de Valdeón|Prado de la Guzpeña|'
        'Priaranza del Bierzo|Prioro|Puebla de Lillo|Puente de Domingo Flórez|Quintana del Marco|'
        'Quintana y Congosto|Reyero|Riaño|Riego de la Vega|Riello|Rioseco de Tapia|Sabero|Sahagún|'
        'San Cristóbal de la Polantera|San Emiliano|San Esteban de Nogales|San Justo de la Vega|Sancedo|'
        'Santa Colomba de Somoza|Santa Elena de Jamuz|Santa María de la Isla|Santa María del Monte de Cea|'
        'Santiago Millas|Sena de Luna|Soto y Amío|Toral de los Vados|Toreno|Torre del Bierzo|Trabadelo|'
        'Val de San Lorenzo|Valdelugueros|Valdepiélago|Valdepolo|Valderrey|Valderrueda|Valdesamario|'
        'Vallecillo|Vega de Espinareda|Vegacervera|Vegaquemada|Villablino|Villafranca del Bierzo|'
        'Villamanín|Villamejil|Villamontán de la Valduerna|Villaobispo de Otero',
        'Astorga|Balboa|Barjas|Benuza|Candín|Carucedo|Congosto|Corullón|Encinedo|Igüeña|'
        'Los Barrios de Luna|Murias de Paredes|Oencia|Palacios del Sil|Páramo del Sil|Peranzanes|'
        'Ponferrada|Quintana del Castillo|Santa María de Ordás|Sobrado|Truchas|Vega de Valcarce|Villagatón',
    ),
    "Lleida": (
        'Agramunt|Aitona|Albatàrrec|Albesa|Alcanó|Alcarràs|Alcoletge|Alguaire|Almacelles|Alpicat|'
        "Anglesola|Balaguer|Barbens|Bellcaire d'Urgell|Bell-lloc d'Urgell|Bellpuig|Biosca|Bossòst|Cabó|"
        'Castellnou de Seana|Castellserà|Cervera|Corbins|El Poal|Els Plans de Sió|Espot|Estaràs|'
        "Fígols i Alinyà|Gimenells i el Pla de la Font|Ivars d'Urgell|Josa i Tuixén|La Fuliola|La Portella|"
        'La Sentiu de Sió|La Vansa i Fórnols|Les Oluges|Lleida|Massalcoreig|Menàrguens|Montgai|'
        'Montoliu de Lleida|Montoliu de Segarra|Montornès de Segarra|Organyà|Ossó de Sió|Penelles|Ponts|'
        "Prats i Sansor|Preixens|Puigverd d'Agramunt|Puigverd de Lleida|Ribera d'Ondara|Sanaüja|Senterada|"
        'Soses|Sudanell|Talavera|Tàrrega|Tarroja de Segarra|Térmens|Torà|Tornabous|Torrefeta i Florejacs|'
        'Torrelameu|Torres de Segre|Vallfogona de Balaguer|Vilagrassa|Vilanova de la Barca|'
        "Vilanova de l'Aguda|Vilanova de Segrià|Vila-sana",
        'Alàs i Cerc|Alins|Alt Àneu|Arres|Arsèguel|Baix Pallars|Bausen|Bellver de Cerdanya|Canejan|Cava|'
        "El Pont de Bar|El Pont de Suert|Es Bòrdes|Estamariu|Esterri d'Àneu|Esterri de Cardós|Farrera|"
        "La Guingueta d'Àneu|La Seu d'Urgell|La Torre de Cabdella|La Vall de Boí|Les|Les Valls d'Aguilar|"
        'Les Valls de Valira|Lladorre|Llavorsí|Lles de Cerdanya|Montellà i Martinet|Montferrer i Castellbò|'
        "Naut Aran|Prullans|Rialp|Ribera d'Urgellet|Riu de Cerdanya|Sarroca de Bellera|Soriguera|Sort|"
        'Tírvia|Vall de Cardós|Vielha e Mijaran|Vilaller|Vilamòs',
    ),
    "Lugo": (
        'A Fonsagrada|A Pobra do Brollón|Cervantes|Cospeito|Folgoso do Courel|Lourenzá|Navia de Suarna|'
        'Pol|Ribadeo|Ribeira de Piquín|Trabada',
        'A Pastoriza|A Pontenova|Abadín|Alfoz|Antas de Ulla|As Nogais|Baleira|Baralla|Barreiros|'
        'Becerreá|Begonte|Bóveda|Burela|Carballedo|Castro de Rei|Castroverde|Cervo|Chantada|Foz|Friol|'
        'Guitiriz|Guntín|Láncara|Lugo|Meira|Mondoñedo|Monforte de Lemos|Monterroso|Muras|'
        'Negueira de Muñiz|O Corgo|O Incio|O Páramo|O Saviñao|O Valadouro|O Vicedo|Ourol|Outeiro de Rei|'
        'Palas de Rei|Pantón|Paradela|Pedrafita do Cebreiro|Portomarín|Quiroga|Rábade|Ribas de Sil|'
        'Riotorto|Samos|Sarria|Sober|Taboada|Triacastela|Vilalba|Viveiro|Xermade|Xove',
    ),
    "Madrid": (
        'Ajalvir|Alameda del Valle|Alcalá de Henares|Alcobendas|Alcorcón|Algete|Aranjuez|Arganda del Rey|'
        'Batres|Camarma de Esteruelas|Casarrubuelos|Cobeña|Colmenar de Oreja|Coslada|Cubas de la Sagra|'
        'Daganzo de Arriba|El Atazar|Fresno de Torote|Fuenlabrada|Fuente el Saz de Jarama|'
        'Fuentidueña de Tajo|Getafe|Griñón|Leganés|Loeches|Los Santos de la Humosa|Meco|'
        'Mejorada del Campo|Morata de Tajuña|Paracuellos de Jarama|Patones|Perales de Tajuña|'
        'Pinilla del Valle|Pinto|Quijorna|Redueña|San Agustín del Guadalix|San Fernando de Henares|'
        'San Martín de la Vega|San Sebastián de los Reyes|Talamanca de Jarama|Tielmes|Titulcia|'
        'Torrejón de Ardoz|Torrejón de Velasco|Torremocha de Jarama|Torres de la Alameda|Valdeavero|'
        'Valdeolmos-Alalpardo|Valdepiélagos|Valdetorres de Jarama|Valverde de Alcalá|Velilla de San Antonio|'
        'Villaconejos|Villalbilla|Villamanrique de Tajo|Villanueva de la Cañada|Villanueva del Pardillo|'
        'Villaviciosa de Odón',
        'Aldea del Fresno|Alpedrete|Becerril de la Sierra|Berzosa del Lozoya|Braojos|Brunete|'
        'Buitrago del Lozoya|Bustarviejo|Cabanillas de la Sierra|Cadalso de los Vidrios|Canencia|'
        'Cenicientos|Cercedilla|Cervera de Buitrago|Chapinería|Collado Mediano|Collado Villalba|'
        'Colmenar del Arroyo|Colmenar Viejo|Colmenarejo|El Álamo|El Berrueco|El Boalo|El Escorial|'
        'El Molar|El Vellón|Fresnedillas de la Oliva|Galapagar|Garganta de los Montes|'
        'Gargantilla del Lozoya y Pinilla de Buitrago|Gascones|Guadalix de la Sierra|Guadarrama|'
        'Horcajo de la Sierra-Aoslos|Horcajuelo de la Sierra|Hoyo de Manzanares|La Acebeda|La Cabrera|'
        'La Hiruela|La Serna del Monte|Las Rozas de Madrid|Los Baldios|Los Molinos|Lozoya|Lozoyuela-Navas-'
        'Sieteiglesias|Madarcos|Manzanares el Real|Miraflores de la Sierra|Montejo de la Sierra|Moralzarzal|'
        'Navacerrada|Navalafuente|Navalagamella|Navalcarnero|Navarredonda y San Mamés|Navas del Rey|'
        'Pedrezuela|Pelayos de la Presa|Piñuécar-Gandullas|Prádena del Rincón|Puebla de la Sierra|'
        'Puentes Viejas|Rascafría|Robledillo de la Jara|Robledo de Chavela|Robregordo|Rozas de Puerto Real|'
        'San Lorenzo de El Escorial|San Martín de Valdeiglesias|Santa María de la Alameda|Sevilla la Nueva|'
        'Somosierra|Soto del Real|Torrelaguna|Torrelodones|Tres Cantos|Valdemanco|Valdemaqueda|'
        'Valdemorillo|Venturada|Villa del Prado|Villamanta|Villamantilla|Villanueva de Perales|'
        'Villavieja del Lozoya|Zarzalejo',
    ),
    "Murcia": (
        'Águilas|Cartagena|Puerto Lumbreras',
        '',
    ),
    "Málaga": (
        'Algarrobo|Almáchar|Benamargosa|Benamocarra|Benarrabá|Coín|Colmenar|Comares|El Borge|'
        'Genalguacil|Guaro|Istán|Jubrique|Macharaviaya|Málaga|Monda|Ojén|Sayalonga|Tolox|Torrox|Vélez-'
        'Málaga',
        '',
    ),
    "Navarra": (
        'Aberin|Aibar/Oibar|Allín/Allin|Allo|Araitz|Arakil|Areso|Atez/Atetz|Auritz/Burguete|'
        'Ayegui/Aiegi|Basaburua|Baztan|Beintza-Labaien|Berbinzana|Bertizarana|Cadreita|Castejón|'
        'Cintruénigo|Corella|Desojo|Donamaria|Doneztebe/Santesteban|El Busto|Elgorriaga|Eratsun|Erro|'
        'Estella-Lizarra|Ezkurra|Ezprogui|Falces|Fitero|Igúzquiza|Imotz|Irurtzun|Iza/Itza|Juslapeña|'
        'Larraun|Lazagurría|Leitza|Liédena|Los Arcos|Lumbier|Mendavia|Mendigorría|Milagro|Mirafuentes|'
        'Miranda de Arga|Mues|Nazar|Odieta|Oiz|Orreaga/Roncesvalles|Saldías|Sangüesa/Zangoza|Sesma|'
        'Sierra de Aralar|Torres del Río|Ultzama|Urroz|Valle de Yerri/Deierri|Valtierra|Viana|Villafranca|'
        'Villatuerta|Ziordia|Zugarramurdi',
        'Arano|Arantza|Bera|Etxalar|Goizueta|Igantzi|Ituren|Lesaka|Luzaide/Valcarlos|Sunbilla|'
        'Urdazubi/Urdax|Zubieta',
    ),
    "Ourense": (
        'A Rúa|Castrelo do Val|Laza|O Barco de Valdeorras|Oímbra|Rairiz de Veiga|Rubiá|Verín|'
        'Viana do Bolo|Vilamartín de Valdeorras',
        'A Arnoia|A Bola|A Gudiña|A Merca|A Mezquita|A Peroxa|A Pobra de Trives|A Teixeira|A Veiga|'
        'Allariz|Amoeiro|Avión|Baltar|Bande|Baños de Molgas|Barbadás|Beade|Beariz|Boborás|'
        'Calvos de Randín|Carballeda de Avia|Carballeda de Valdeorras|Cartelle|Castrelo de Miño|'
        'Castro Caldelas|Celanova|Cenlle|Chandrexa de Queixa|Coles|Cortegada|Cualedro|Entrimo|Esgos|'
        'Gomesende|Larouco|Leiro|Lobeira|Lobios|Maceda|Manzaneda|Maside|Melón|Montederramo|Monterrei|'
        'Muíños|Nogueira de Ramuín|O Bolo|O Carballiño|O Irixo|O Pereiro de Aguiar|Os Blancos|Ourense|'
        'Paderne de Allariz|Padrenda|Parada de Sil|Petín|Piñor|Pontedeva|Porqueira|Punxín|'
        'Quintela de Leirado|Ramirás|Ribadavia|Riós|San Amaro|San Cibrao das Viñas|San Cristovo de Cea|'
        'San Xoán de Río|Sandiás|Sarreaus|Taboadela|Toén|Trasmiras|Verea|Vilamarín|Vilar de Barrio|'
        'Vilar de Santos|Vilardevós|Vilariño de Conso|Xinzo de Limia|Xunqueira de Ambía|'
        'Xunqueira de Espadanedo',
    ),
    "Palencia": (
        'Abarca de Campos|Autillo de Campos|Barruelo de Santullán|Becerril de Campos|Boadilla de Rioseco|'
        'Bustillo de la Vega|Bustillo del Páramo de Carrión|Calzada de los Molinos|Capillas|'
        'Cardeñosa de Volpejera|Carrión de los Condes|Castromocho|Cervatos de la Cueza|Cervera de Pisuerga|'
        'Cisneros|Dehesa de Montejo|Frechilla|Fuentes de Nava|Guaza de Campos|La Pernía|La Serna|Lagartos|'
        'Ledigos|Lomas|Mazariegos|Mazuecos de Valdeginate|Moratinos|Nogal de las Huertas|Paredes de Nava|'
        'Pedrosa de la Vega|Población de Arroyo|Población de Campos|Pozo de Urama|Quintanilla de Onsoña|'
        'Renedo de la Vega|Revenga de Campos|Riberos de la Cueza|Salinas de Pisuerga|San Mamés de Campos|'
        'San Román de la Cuba|Triollo|Valle del Retortillo|Velilla del Río Carrión|Villacidaler|Villada|'
        'Villalcázar de Sirga|Villalcón|Villamartín de Campos|Villamoronta|Villamuera de la Cueza|'
        'Villanueva del Rebollar|Villarmentero de Campos|Villarrabé|Villarramiel|Villaturde|Villaumbrales|'
        'Villoldo',
        '',
    ),
    "Palmas, Las": (
        '',
        'Agaete|Agüimes|Artenara|Arucas|Firgas|Gáldar|Ingenio|La Aldea de San Nicolás|'
        'Las Palmas de Gran Canaria|Mogán|Moya|San Bartolomé de Tirajana|Santa Brígida|'
        'Santa Lucía de Tirajana|Santa María de Guía de Gran Canaria|Tejeda|Telde|Teror|Valleseco|'
        'Valsequillo de Gran Canaria|Vega de San Mateo',
    ),
    "Pontevedra": (
        'O Rosal|Salvaterra de Miño',
        'A Cañiza|A Estrada|A Guarda|A Illa de Arousa|Agolada|Arbo|As Neves|Baiona|Barro|Bueu|'
        'Caldas de Reis|Cambados|Campo Lameiro|Cangas|Catoira|Cerdedo|Cotobade|Covelo|Crecente|Cuntis|'
        'Dozón|Forcarei|Fornelos de Montes|Gondomar|Lalín|Marín|Meaño|Meis|Moaña|Mondariz|Mondariz-'
        'Balneario|Moraña|Mos|Nigrán|O Grove|O Porriño|Oia|Pazos de Borbén|Poio|Ponte Caldelas|'
        'Ponteareas|Pontecesures|Pontevedra|Portas|Redondela|Ribadumia|Rodeiro|Salceda de Caselas|'
        'Sanxenxo|Silleda|Soutomaior|Tomiño|Tui|Valga|Vigo|Vila de Cruces|Vilaboa|Vilagarcía de Arousa|'
        'Vilanova de Arousa',
    ),
    "Rioja, La": (
        'Agoncillo|Ajamil de Cameros|Aldeanueva de Ebro|Alfaro|Anguciana|Anguiano|Arnedillo|Arnedo|'
        'Arrúbal|Autol|Badarán|Bañares|Baños de Río Tobía|Baños de Rioja|Berceo|Bergasa|Bobadilla|'
        'Brieva de Cameros|Calahorra|Canales de la Sierra|Cañas|Cárdenas|Casalarreina|Castañares de Rioja|'
        'Cervera del Río Alhama|Cidamón|Cirueña|Cornago|El Rasillo de Cameros|Enciso|Estollo|Ezcaray|'
        'Grávalos|Haro|Herce|Hervías|Hornillos de Cameros|Igea|Lagunilla del Jubera|Leza de Río Leza|'
        'Mansilla de la Sierra|Manzanares de Rioja|Matute|Munilla|Murillo de Río Leza|Ocón|'
        'Ortigosa de Cameros|Pazuengos|Quel|Rincón de Soto|Robres del Castillo|Rodezno|'
        'San Millán de la Cogolla|San Román de Cameros|San Torcuato|Santa Engracia del Jubera|'
        'Santa Eulalia Bajera|Santo Domingo de la Calzada|Santurdejo|Torrecilla sobre Alesanco|Valgañón|'
        'Ventrosa|Villalobar de Rioja|Villar de Torre|Villavelayo|Viniegra de Abajo|Viniegra de Arriba|'
        'Zarratón|Zarzosa|Zorraquín',
        '',
    ),
    "Salamanca": (
        'Abusejo|Alaraz|Alba de Yeltes|Alconada|Aldealengua|Aldeanueva de Figueroa|Aldeanueva de la Sierra|'
        'Aldearrodrigo|Aldearrubia|Aldeaseca de Alba|Aldeaseca de la Frontera|Aldehuela de la Bóveda|'
        'Aldehuela de Yeltes|Almenara de Tormes|Anaya de Alba|Arabayona de Mógica|Arcediano|Babilafuente|'
        'Barbadillo|Bóveda del Río Almar|Cabezabellosa de la Calzada|Cabrerizos|Cabrillas|'
        'Calvarrasa de Abajo|Calvarrasa de Arriba|Calzada de Don Diego|Calzada de Valdunciel|'
        'Canillas de Abajo|Cantalapiedra|Cantalpino|Cantaracillo|Carbajosa de la Sagrada|'
        'Carrascal de Barregas|Castellanos de Moriscos|Castellanos de Villiquera|Castraz|'
        'Cilleros de la Bastida|Coca de Alba|Cordovilla|Coto Mancomunado|Dios le Guarde|'
        'Doñinos de Salamanca|Ejeme|El Arco|El Campo de Peñaranda|El Cubo de Don Sancho|'
        'El Pedroso de la Armuña|El Pino de Tormes|Encinas de Abajo|Encinas de Arriba|Espino de la Orbada|'
        'Fresno Alhándiga|Gajates|Galindo y Perahuy|Galisancho|Garcihernández|Golpejas|Gomecello|Huerta|'
        'La Bastida|La Maya|La Orbada|La Sagrada|La Vellés|Larrodrigo|Machacón|Macotera|Malpartida|'
        'Mancera de Abajo|Matilla de los Caños del Río|Monterrubio de Armuña|Morasverdes|Morille|Moríñigo|'
        'Moriscos|Nava de Sotrobal|Navales|Negrilla de Palencia|Pajares de la Laguna|Palaciosrubios|'
        'Palencia de Negrilla|Parada de Arriba|Parada de Rubiales|Paradinas de San Juan|Pedraza de Alba|'
        'Pedrosillo de Alba|Pedrosillo el Ralo|Pelabravo|Peñaranda de Bracamonte|Peñarandilla|Pitiegua|'
        'Poveda de las Cintas|Puebla de Yeltes|Rágama|Retortillo|Robliza de Cojos|Rollán|Salmoral|'
        'San Cristóbal de la Cuesta|San Morales|Santa Marta de Tormes|Santiago de la Puebla|Santiz|Sepulcro-'
        'Hilario|Sieteiglesias de Tormes|Tarazona de Guareña|Tardáguila|Topas|Tordillos|Torresmenudas|'
        'Valdecarros|Valdehijaderos|Valdelosa|Valdunciel|Valero|Ventosa del Río Almar|Villaflores|'
        'Villalba de los Llanos|Villamayor|Villar de Gallimazo|Villares de la Reina|Villarmayor|'
        'Villaverde de Guareña|Villoria|Villoruela|Zarapicos|Zorita de la Frontera',
        'Agallas|Ahigal de los Aceiteros|Ahigal de Villarino|Alba de Tormes|Aldea del Obispo|Aldeacipreste|'
        'Aldeadávila de la Ribera|Aldeatejada|Aldeavieja de Tormes|Almendra|Añover de Tormes|Arapiles|'
        'Armenteros|Bañobárez|Barbalos|Barceo|Barruecopardo|Béjar|Beleña|Bermellar|Berrocal de Huebra|'
        'Berrocal de Salvatierra|Boada|Bogajo|Brincones|Buenamadre|Buenavista|Cabeza del Caballo|'
        'Campillo de Azaba|Candelario|Cantagallo|Carpio de Azaba|Carrascal del Obispo|Casafranca|'
        'Casillas de Flores|Castillejo de Martín Viejo|Cepeda|Cereceda de la Sierra|Cerezal de Peñahorcada|'
        'Cerralbo|Cespedosa de Tormes|Chagarcía Medianero|Cipérez|Ciudad Rodrigo|Colmenar de Montemayor|'
        'Cristóbal|Doñinos de Ledesma|El Bodón|El Cabaco|El Cerro|El Maíllo|El Manzano|El Milano|El Payo|'
        'El Sahugo|El Tejado|El Tornadizo|Encina de San Silvestre|Encinasola de los Comendadores|Endrinal|'
        'Escurial de la Sierra|Espadaña|Espeja|Frades de la Sierra|Fresnedoso|Fuenteguinaldo|Fuenteliante|'
        'Fuenterroble de Salvatierra|Fuentes de Béjar|Fuentes de Oñoro|Galinduste|Gallegos de Argañán|'
        'Gallegos de Solmirón|Garcibuey|Garcirrey|Gejuelo del Barro|Guadramiro|Guijo de Ávila|Guijuelo|'
        'Herguijuela de Ciudad Rodrigo|Herguijuela de la Sierra|Herguijuela del Campo|Hinojosa de Duero|'
        'Horcajo de Montemayor|Horcajo Medianero|Iruelos|Ituero de Azaba|Juzbado|La Alameda de Gardón|'
        'La Alamedilla|La Alberca|La Alberguería de Argañán|La Atalaya|La Bouza|La Cabeza de Béjar|'
        'La Calzada de Béjar|La Encina|La Fregeneda|La Fuente de San Esteban|La Hoya|La Mata de Ledesma|'
        'La Peña|La Redonda|La Rinconada de la Sierra|La Sierpe|La Tala|La Vídola|La Zarza de Pumareda|'
        'Lagunilla|Las Casas del Conde|Las Veguillas|Ledesma|Ledrada|Linares de Riofrío|Los Santos|'
        'Lumbrales|Madroñal|Martiago|Martín de Yeltes|Martinamor|Masueco|Membribe de la Sierra|Mieza|'
        'Miranda de Azán|Miranda del Castañar|Mogarraz|Molinillo|Monforte de la Sierra|Monleón|Monleras|'
        'Monsagro|Montejo|Montemayor del Río|Monterrubio de la Sierra|Moronta|Mozárbez|'
        'Narros de Matalayegua|Nava de Béjar|Nava de Francia|Navacarros|Navalmoral de Béjar|Navamorales|'
        'Navarredonda de la Rinconada|Navasfrías|Olmedo de Camaces|Palacios del Arzobispo|Pastores|'
        'Pedrosillo de los Aires|Pelarrodríguez|Pelayos|Peñacaballera|Peñaparda|Peralejos de Abajo|'
        'Peralejos de Arriba|Pereña de la Ribera|Peromingo|Pinedas|Pizarral|Pozos de Hinojo|'
        'Puebla de Azaba|Puebla de San Medel|Puente del Congosto|Puertas|Puerto de Béjar|Puerto Seguro|'
        'Robleda|Saelices el Chico|Salamanca|Saldeana|Salvatierra de Tormes|San Esteban de la Sierra|'
        'San Felices de los Gallegos|San Martín del Castañar|San Miguel de Valero|San Miguel del Robledo|'
        'San Muñoz|San Pedro de Rozados|San Pedro del Valle|San Pelayo de Guareña|Sanchón de la Ribera|'
        'Sanchón de la Sagrada|Sanchotello|Sancti-Spíritus|Sando|Santa María de Sando|Santibáñez de Béjar|'
        'Santibáñez de la Sierra|Sardón de los Frailes|Saucelle|Sequeros|Serradilla del Arroyo|'
        'Serradilla del Llano|Sobradillo|Sorihuela|Sotoserrano|Tabera de Abajo|Tamames|Tejeda y Segoyuela|'
        'Tenebrón|Terradillos|Trabanca|Tremedal de Tormes|Valdefuentes de Sangusín|Valdelacasa|Valdelageve|'
        'Valdemierque|Valderrodrigo|Vallejera de Riofrío|Valsalabroso|Valverde de Valdelacasa|Vecinos|'
        'Vega de Tirados|Villagonzalo de Tormes|Villanueva del Conde|Villar de Argañán|Villar de Ciervo|'
        'Villar de la Yegua|Villar de Peralonso|Villar de Samaniego|Villares de Yeltes|'
        'Villarino de los Aires|Villarmuerto|Villasbuenas|Villasdardo|Villaseco de los Gamitos|'
        'Villaseco de los Reyes|Villasrubias|Villavieja de Yeltes|Vilvestre|Vitigudino|Yecla de Yeltes|'
        'Zamarra|Zamayón',
    ),
    "Santa Cruz de Tenerife": (
        '',
        'Adeje|Arafo|Arico|Arona|Buenavista del Norte|Candelaria|El Rosario|El Sauzal|El Tanque|Fasnia|'
        'Garachico|Granadilla de Abona|Guía de Isora|Güímar|Icod de los Vinos|La Matanza de Acentejo|'
        'La Orotava|La Victoria de Acentejo|Los Realejos|Los Silos|Puerto de la Cruz|'
        'San Cristóbal de La Laguna|San Miguel de Abona|Santa Cruz de Tenerife|Santa Úrsula|'
        'Santiago del Teide|Tacoronte|Tegueste|Vilaflor de Chasna',
    ),
    "Segovia": (
        'Abades|Aguilafuente|Aldea Real|Aldealcorvo|Aldeanueva del Codonal|Aldeasoña|Aldehuela del Codonal|'
        'Aldeonte|Anaya|Añe|Ayllón|Barbolla|Bercial|Bercimuel|Bernardos|Boceguillas|Caballar|Cabezuela|'
        'Calabazas de Fuentidueña|Campo de San Pedro|Cantalejo|Cantimpalos|Carbonero el Mayor|Casla|'
        'Castillejo de Mesleón|Castroserna de Abajo|Cedillo de la Torre|Chañe|Cilleruelo de San Mamés|Coca|'
        'Codorniz|Condado de Castilnovo|Corral de Ayllón|Cuéllar|Cuevas de Provanco|Domingo García|'
        'Donhierro|Duruelo|Encinillas|Escalona del Prado|Escarabajosa de Cabezas|Escobar de Polendos|'
        'Fresno de Cantespino|Fuente de Santa Cruz|Fuentepelayo|Fuentesaúco de Fuentidueña|Fuentidueña|'
        'Garcillán|Gomezserracín|Grajera|Hontanares de Eresma|Juarros de Riomoros|Juarros de Voltoya|'
        'La Matilla|Labajos|Laguna de Contreras|Lastras del Pozo|Los Huertos|Marazoleja|Marazuela|'
        'Martín Miguel|Martín Muñoz de la Dehesa|Martín Muñoz de las Posadas|Marugán|Melque de Cercos|'
        'Membibre de la Hoz|Migueláñez|Montejo de Arévalo|Monterrubio|Mozoncillo|Muñopedro|Muñoveros|'
        'Nava de la Asunción|Navalmanzano|Navas de Oro|Nieva|Ortigosa de Pestaño|Pajarejos|Pinarejos|'
        'Pinarnegrillo|Prádena|Puebla de Pedraza|Rapariegos|Rebollo|Riaguas de San Bartolomé|Riaza|Ribota|'
        'Roda de Eresma|Sacramenia|Samboal|San Cristóbal de la Vega|San Martín y Mudrián|'
        'San Pedro de Gaíllos|Sanchonuño|Sangarcía|Santa Marta del Cerro|Santiuste de San Juan Bautista|'
        'Sauquillo de Cabezas|Sebúlcor|Sepúlveda|Sequera de Fresno|Sotillo|Tabanera la Luenga|Tolocirio|'
        'Valleruela de Pedraza|Valleruela de Sepúlveda|Valseca|Valtiendas|Valverde del Majano|Veganzones|'
        'Villeguillo|Yanguas de Eresma',
        'Adrada de Pirón|Aldealengua de Pedraza|Arahuetes|Arcones|Arevalillo de Cega|Armuña|Basardilla|'
        'Bernuy de Porreros|Brieva|Cabañas de Polendos|Cerezo de Abajo|Cerezo de Arriba|Collado Hermoso|'
        'Cubillo|El Espinar|Espirdo|Gallegos|Ituero y Lama|La Lastrilla|La Losa|Matabuena|Navafría|'
        'Navas de Riofrío|Navas de San Antonio|Orejana|Ortigosa del Monte|Otero de Herreros|'
        'Palazuelos de Eresma|Pedraza|Pelayos del Arroyo|Real Sitio de San Ildefonso|Riofrío de Riaza|'
        'San Cristóbal de Segovia|Santa María la Real de Nieva|Santiuste de Pedraza|Santo Domingo de Pirón|'
        'Santo Tomé del Puerto|Segovia|Sotosalbos|Torre Val de San Pedro|Torrecaballeros|Torreiglesias|'
        'Trescasas|Turégano|Valdeprados|Valdevacas y Guijar|Vegas de Matute|Ventosilla y Tejadilla|'
        'Villacastín|Zarzuela del Monte|Zarzuela del Pinar',
    ),
    "Sevilla": (
        'Alanís|Alcolea del Río|Aznalcóllar|Brenes|Cantillana|El Madroño|El Real de la Jara|El Ronquillo|'
        'Guadalcanal|Lora del Río|San Nicolás del Puerto|Tocina|Villanueva del Río y Minas|'
        'Villaverde del Río',
        'Almadén de la Plata|Castilblanco de los Arroyos|Cazalla de la Sierra|Constantina|'
        'El Castillo de las Guardas|El Garrobo|El Pedroso|Guillena|La Puebla de los Infantes',
    ),
    "Soria": (
        'Ágreda|Alcubilla de Avellaneda|Aldealafuente|Aldealices|Aldealpozo|Aldealseñor|Almajano|Almarza|'
        'Arancón|Arcos de Jalón|Arévalo de la Sierra|Ausejo de la Sierra|Beratón|Bliecos|Borjabad|Borobia|'
        'Carrascosa de la Sierra|Castilfrío de la Sierra|Cerbón|Cidones|Cihuela|Cirujales del Río|'
        'Coscurita|Cubo de la Solana|Cueva de Ágreda|Deza|Escobosa de Almazán|Estepa de San Juan|'
        'Frechilla de Almazán|Fuentearmegil|Fuentes de Magaña|Fuentestrún|Golmayo|Gómara|'
        'Hinojosa del Campo|La Losilla|La Póveda de Soria|Langa de Duero|Las Aldehuelas|'
        'Los Villares de Soria|Magaña|Matalebreras|Medinaceli|Miño de Medinaceli|Montejo de Tiermes|Narros|'
        'Nepas|Nolay|Noviercas|Ólvega|Oncala|Pinilla del Campo|Pozalmuro|Quintana Redonda|'
        'San Esteban de Gormaz|San Pedro Manrique|Santa Cruz de Yanguas|Soliedra|Suellacabras|Tajahuerce|'
        'Tejado|Trévago|Valdegeña|Valdelagua del Cerro|Valdemaluque|Valtajeros|Villaciervos|'
        'Villar del Campo|Villar del Río|Vizmanos|Vozmediano|Yanguas',
        '',
    ),
    "Tarragona": (
        'Arnes|Cambrils|Capafonts|Caseres|Colldejou|Constantí|Duesaigües|El Catllar|El Morell|'
        'Els Pallaresos|La Canonja|La Pobla de Mafumet|La Selva del Camp|La Torre de Fontaubella|'
        "L'Ametlla de Mar|L'Argentera|Llorac|Montbrió del Camp|Mont-ral|Mont-roig del Camp|Perafort|"
        'Poboleda|Pradell de la Teixeta|Pratdip|Reus|Riudoms|Salou|Tarragona|Vallfogona de Riucorb|'
        "Vandellòs i l'Hospitalet de l'Infant|Vila-seca|Vinyols i els Arcs",
        "Alforja|Almoster|Botarell|Castellvell del Camp|L'Aleixar|Les Borges del Camp|Maspujols|"
        "Riudecanyes|Riudecols|Vilanova d'Escornalbou|Vilaplana",
    ),
    "Teruel": (
        'Ababuj|Alcañiz|Alfambra|Aliaga|Allepuz|Alpeñés|Anadón|Andorra|Arens de Lledó|Argente|Ariño|'
        'Bádenas|Báguena|Beceite|Bello|Bezas|Blancas|Bronchales|Bueña|Burbáguena|Cabra de Mora|'
        'Calamocha|Calanda|Calomarde|Camañas|Caminreal|Castejón de Tornos|Castel de Cabra|Cedrillas|'
        'Celadas|Cucalón|Cuevas Labradas|El Castellar|Escorihuela|Escucha|Estercuel|Formiche Alto|'
        'Fuentes Claras|Gea de Albarracín|Griegos|Gúdar|Huesa del Común|Lagueruela|Lanzuela|Lidón|'
        'Linares de Mora|Lledó|Loscos|Martín del Río|Monforte de Moyuela|Monreal del Campo|Montalbán|'
        'Monteagudo del Castillo|Monterde de Albarracín|Noguera de Albarracín|Nogueras|Obón|Ojos Negros|'
        'Orihuela del Tremedal|Orrios|Palomar de Arroyos|Pancrudo|Peralejos|Pozondón|Pozuel del Campo|'
        'Rillo|Rubielos de la Cérida|San Martín del Río|Santa Cruz de Nogueras|Teruel|Tornos|'
        'Torralba de los Sisones|Torre de las Arcas|Torre los Negros|Torres de Albarracín|Torrijo del Campo|'
        'Tramacastiel|Tramacastilla|Utrillas|Valbona|Valdelinares|Valderrobres|Villahermosa del Campo|'
        'Villanueva del Rebollar de la Sierra|Villar del Cobo|Villarquemado|Villastar|Villel|Visiedo|'
        'Vivel del Río Martín',
        '',
    ),
    "Toledo": (
        'Alcabón|Alcaudete de la Jara|Añover de Tajo|Arcicóllar|Barcience|Bargas|Belvís de la Jara|Borox|'
        'Calera y Chozas|Camarenilla|Cardiel de los Montes|Carmena|Carriches|Cazalegas|Cebolla|'
        'Cedillo del Condado|Cobeja|Domingo Pérez|El Casar de Escalona|El Viso de San Juan|Erustes|'
        'Esquivias|Gerindote|Hormigos|Illescas|La Puebla de Almoradiel|Las Herencias|Los Cerralbos|'
        'Los Yébenes|Lucillos|Madridejos|Magán|Malpica de Tajo|Manzaneque|Marjaliza|Miguel Esteban|'
        'Mocejón|Numancia de la Sagra|Olías del Rey|Ontígola|Otero|Pantoja|Quintanar de la Orden|Rielves|'
        'San Román de los Montes|Santa Olalla|Santo Domingo-Caudilla|Seseña|Torralba de Oropesa|Ugena|'
        'Villamiel de Toledo|Yeles|Yuncler',
        'Ajofrín|Albarreal de Tajo|Aldea en Cabo|Aldeanueva de Barbarroya|Aldeanueva de San Bartolomé|'
        'Almendral de la Cañada|Almonacid de Toledo|Almorox|Argés|Buenaventura|Burguillos de Toledo|'
        'Burujón|Camarena|Casarrubios del Monte|Casasbuenas|Castillo de Bayuela|Cervera de los Montes|'
        'Chueca|Cobisa|Cuerva|El Campillo de la Jara|El Carpio de Tajo|El Puente del Arzobispo|'
        'El Real de San Vicente|Escalona|Espinoso del Rey|Fuensalida|Gálvez|Guadamur|'
        'Hinojosa de San Vicente|Hontanar|Huecas|La Estrella|La Iglesuela|La Nava de Ricomalillo|'
        'La Puebla de Montalbán|Lagartera|Las Ventas con Peña Aguilera|Las Ventas de Retamosa|Layos|'
        'Los Navalmorales|Los Navalucillos|Marrupe|Mascaraque|Mazarambroz|Mejorada|Menasalbas|Méntrida|'
        'Mesegar de Tajo|Mohedas de la Jara|Montearagón|Montesclaros|Mora|Nambroca|Navahermosa|Navalcán|'
        'Navalmoralejo|Navamorcuende|Noez|Nombela|Novés|Nuño Gómez|Orgaz|Oropesa|Paredes de Escalona|'
        'Parrillas|Pelahustán|Pepino|Polán|Portillo de Toledo|Puerto de San Vicente|Pulgar|'
        'Retamoso de la Jara|Robledo del Mazo|San Martín de Montalbán|San Martín de Pusa|'
        'San Pablo de los Montes|Santa Ana de Pusa|Santa Cruz del Retamar|Sartajada|Segurilla|'
        'Sevilleja de la Jara|Sonseca|Sotillo de las Palomas|Talavera de la Reina|Toledo|'
        'Torrecilla de la Jara|Torrico|Torrijos|Totanés|Valdeverdeja|Valmojado|Velada|Villaminaya|'
        'Villamuelas|Villanueva de Bogas|Villarejo de Montalbán|Villaseca de la Sagra|Villasequilla',
    ),
    "Valencia/València": (
        'Chera|el Puig de Santa Maria|Gilet|Puçol|Sagunto/Sagunt',
        '',
    ),
    "Valladolid": (
        'Aguasal|Alaejos|Alcazarén|Almenara de Adaja|Ataquines|Bahabón|Becilla de Valderaduey|'
        'Bobadilla del Campo|Bocigas|Bocos de Duero|Boecillo|Brahojos de Medina|Bustillo de Chaves|'
        'Cabezón de Valderaduey|Canalejas de Peñafiel|Carpio|Casasola de Arión|Castrejón de Trabancos|'
        'Castrillo de Duero|Castronuño|Castroponce|Ceinos de Campos|Cervillego de la Cruz|Cogeces del Monte|'
        'Cuenca de Campos|Curiel de Duero|El Campillo|Fompedraza|Fontihoyuelo|Fresno el Viejo|'
        'Fuente el Sol|Fuente-Olmedo|Gatón de Campos|Herrín de Campos|Hornillos de Eresma|La Seca|La Zarza|'
        'Langayo|Llano de Olmedo|Lomoviejo|Matapozuelos|Medina de Rioseco|Medina del Campo|'
        'Melgar de Arriba|Mojados|Moraleja de las Panaderas|Muriel|Nava del Rey|Nueva Villa de las Torres|'
        'Olivares de Duero|Olmedo|Olmos de Peñafiel|Pedrosa del Rey|Peñafiel|Pesquera de Duero|'
        'Piñel de Abajo|Piñel de Arriba|Pollos|Pozal de Gallinas|Pozaldez|Puras|Quintanilla de Onésimo|'
        'Rábano|Ramiro|Roturas|Rubí de Bracamonte|Rueda|Salvador de Zapardiel|San Miguel del Pino|'
        'San Pablo de la Moraleja|San Román de Hornija|San Vicente del Palacio|Santervás de Campos|'
        'Santibáñez de Valcorba|Sardón de Duero|Serrada|Siete Iglesias de Trabancos|Simancas|Tordesillas|'
        'Torre de Peñafiel|Torrecilla de la Abadesa|Torrecilla de la Orden|Torrescárcela|Traspinedo|'
        'Valdearcos de la Vega|Valdenebro de los Valles|Valdestillas|Vega de Ruiponce|Velascálvaro|'
        'Ventosa de la Cuesta|Viana de Cega|Villabaruz de Campos|Villacarralón|Villacid de Campos|'
        'Villafrades de Campos|Villafranca de Duero|Villagómez la Nueva|Villalba de la Loma|'
        'Villalón de Campos|Villanueva de Duero|Villanueva de la Condesa|Villaverde de Medina',
        '',
    ),
    "Zamora": (
        'Abezames|Alcubilla de Nogales|Algodre|Andavías|Arcenillas|Arcos de la Polvorosa|Argujillo|'
        'Arquillinos|Arrabalde|Aspariegos|Ayoó de Vidriales|Barcial del Barco|Belver de los Montes|'
        'Benavente|Benegiles|Bretó|Bretocino|Brime de Sog|Brime de Urz|Burganes de Valverde|'
        'Bustillo del Oro|Cabañas de Sayago|Calzadilla de Tera|Camarzana de Tera|Cañizal|Cañizo|'
        'Carbajales de Alba|Casaseca de Campeán|Casaseca de las Chanas|Castrillo de la Guareña|Castrogonzalo|'
        'Castronuevo|Cazurra|Cerecinos de Campos|Cerecinos del Carrizal|Coreses|Corrales del Vino|Cubillos|'
        'Cubo de Benavente|Cuelgamures|El Cubo de Tierra del Vino|El Maderal|El Pego|El Perdigón|El Piñero|'
        'Entrala|Faramontanos de Tábara|Ferreras de Abajo|Ferreruela|Fresno de la Ribera|Friera de Valverde|'
        'Fuente Encalada|Fuentelapeña|Fuentes de Ropel|Fuentesaúco|Fuentesecas|Fuentespreadas|'
        'Gallegos del Pan|Gallegos del Río|Gema|Granja de Moreruela|Granucillo|Guarrate|Jambrina|'
        'La Bóveda de Toro|La Hiniesta|Losacino|Losacio|Madridanos|Mahide|Malva|'
        'Manganeses de la Lampreana|Manzanal del Barco|Matilla la Seca|Mayalde|Melgar de Tera|'
        'Micereces de Tera|Milles de la Polvorosa|Molacillos|Molezuelas de la Carballeda|Monfarracinos|'
        'Montamarta|Moraleja del Vino|Morales de Toro|Morales de Valverde|Morales del Vino|'
        'Moreruela de los Infanzones|Moreruela de Tábara|Navianos de Valverde|Olmillos de Castro|'
        'Pajares de la Lampreana|Palacios del Pan|Peleagonzalo|Peleas de Abajo|Peque|Perilla de Castro|'
        'Piedrahita de Castro|Pinilla de Toro|Pobladura de Valderaduey|Pozoantiguo|Pozuelo de Tábara|'
        'Pueblica de Valverde|Quintanilla de Urz|Quintanilla del Olmo|Quiruelas de Vidriales|Revellinos|'
        'Riofrío de Aliste|Roales|San Agustín del Pozo|San Cebrián de Castro|San Cristóbal de Entreviñas|'
        'San Esteban del Molar|San Martín de Valderaduey|San Miguel de la Ribera|San Pedro de Ceque|'
        'San Pedro de la Nave-Almendra|San Vicente de la Cabeza|Santa Clara de Avedillo|'
        'Santa Colomba de las Monjas|Santa Cristina de la Polvorosa|Santa Croya de Tera|'
        'Santa Eufemia del Barco|Santa María de Valverde|Santibáñez de Tera|Santibáñez de Vidriales|'
        'Santovenia|Sanzoles|Tábara|Tapioles|Toro|Torres del Carrizal|Uña de Quintana|'
        'Vadillo de la Guareña|Valcabado|Valdefinjas|Vallesa de la Guareña|Vega de Tera|Vegalatrave|'
        'Venialbo|Vezdemarbán|Vidayanes|Villabuena del Puente|Villaescusa|Villafáfila|Villageriz|'
        'Villalazán|Villalba de la Lampreana|Villalobos|Villalonso|Villalpando|Villalube|'
        'Villamor de los Escuderos|Villanázar|Villanueva de Azoague|Villanueva de Campeán|'
        'Villanueva de las Peras|Villaralbo|Villárdiga|Villardondiego|Villarrín de Campos|Villavendimio|'
        'Villaveza de Valverde|Villaveza del Agua|Zamora',
        'Alcañices|Alfaraz de Sayago|Almaraz de Duero|Almeida de Sayago|Argañín|Asturianos|'
        'Bermillo de Sayago|Carbellino|Cernadilla|Cobreros|Espadañedo|Fariza|Fermoselle|'
        'Ferreras de Arriba|Figueruela de Arriba|Fonfría|Fresno de Sayago|Galende|Gamones|Hermisende|'
        'Justel|Lubián|Luelmo|Manzanal de Arriba|Manzanal de los Infantes|Mombuey|Moral de Sayago|'
        'Moraleja de Sayago|Moralina|Muelas de los Caballeros|Muelas del Pan|Muga de Sayago|Otero de Bodas|'
        'Palacios de Sanabria|Pedralba de la Pradería|Peñausende|Pereruela|Pías|Pino del Oro|Porto|'
        'Puebla de Sanabria|Rabanales|Rábano de Aliste|Requejo|Rionegro del Puente|Robleda-Cervantes|'
        'Roelos de Sayago|Rosinos de la Requejada|Salce|Samir de los Caños|San Justo|San Vitero|'
        'Torregamones|Trabazos|Trefacio|Videmala|Villadepera|Villalcampo|Villar del Buey|Villardeciervos|'
        'Villardiegua de la Ribera|Villaseco del Pan|Viñas',
    ),
    "Zaragoza": (
        'Abanto|Acered|Aguarón|Aladrén|Alcalá de Moncayo|Alfamén|Almonacid de la Sierra|Alpartir|Ambel|'
        'Aniñón|Añón de Moncayo|Aranda de Moncayo|Ariza|Ateca|Badules|Belmonte de Gracián|Berrueco|Biel|'
        'Boquiñeni|Bordalba|Brea de Aragón|Bubierca|Bulbuente|Calatayud|Calcena|Carenas|Cariñena|'
        'Castejón de Alarba|Castejón de las Armas|Cerveruela|Codos|Cosuenda|Cubel|Daroca|El Frasno|'
        'Embid de Ariza|Fuentes de Jiloca|Gallocanta|Gallur|Gotor|Herrera de los Navarros|Illueca|Jarque|'
        'La Vilueña|Las Cuerlas|Litago|Longares|Longás|Los Fayos|Los Pintanos|Luceni|Luesma|Maella|'
        'Mainar|Malanquilla|Maluenda|Manchones|Mezalocha|Miedes de Aragón|Monterde|Montón|'
        'Morata de Jiloca|Morés|Moros|Moyuela|Muel|Munébrega|Murero|Navardún|Nonaspe|Orera|Oseja|'
        'Paniza|Paracuellos de Jiloca|Paracuellos de la Ribera|Pina de Ebro|Pomer|Pradilla de Ebro|'
        'Purujosa|Quinto|Romanos|Ruesca|Sabiñán|San Martín de la Virgen de Moncayo|Santa Cruz de Grío|'
        'Santed|Sediles|Sestrica|Sigüés|Tarazona|Tauste|Terrer|Torrijo de la Cañada|Trasmoz|Trasobares|'
        'Used|Val de San Martín|Valdehorna|Valtorres|Velilla de Jiloca|Vera de Moncayo|Vierlas|Villadoz|'
        'Villafeliche|Villalengua|Villanueva de Jiloca|Villarroya de la Sierra|Villarroya del Campo|'
        'Vistabella',
        '',
    ),
    "Ávila": (
        'Adanero|Albornos|Aldeaseca|Arévalo|Aveinte|Barromán|Bercial de Zapardiel|Bernuy-Zapardiel|'
        'Blascomillán|Blasconuño de Matacabras|Blascosancho|Brabos|Cabezas de Alambre|Cabezas del Pozo|'
        'Cabizuela|Canales|Cantiveros|Castellanos de Zapardiel|Cisla|Collado de Contreras|Constanzana|'
        'Crespos|Donjimeno|Donvidas|El Bohodón|El Fresno|El Oso|El Parral|Espinosa de los Caballeros|'
        'Flores de Ávila|Fontiveros|Fuente el Saúz|Fuentes de Año|Gemuño|Gimialcón|Gotarrendura|Gutierre-'
        'Muñoz|Hernansancho|Herreros de Suso|Horcajo de las Torres|Junciana|Langa|Las Berlanas|'
        'Madrigal de las Altas Torres|Maello|Mamblas|Mancera de Arriba|Monsalupe|Moraleja de Matacabras|'
        'Muñico|Muñogalindo|Muñogrande|Muñomer del Peco|Muñosancho|Narros de Saldueña|Narros del Castillo|'
        'Nava de Arévalo|Niharra|Orbita|Padiernos|Pajares de Adaja|Palacios de Goda|Papatrigo|Pedro-'
        'Rodríguez|Peñalba de Ávila|Pozanco|Rasueros|Riocabado|Rivilla de Barajas|Salobral|Salvadiós|'
        'San Esteban de Zapardiel|San Juan de la Encinilla|San Pascual|San Pedro del Arroyo|'
        'San Vicente de Arévalo|Sanchidrián|Santa María del Arroyo|Santa María del Berrocal|'
        'Santo Domingo de las Posadas|Santo Tomé de Zabarcos|Sigeres|Sinlabajos|Tiñosillos|'
        'Vega de Santa María|Velayos|Villaflor|Villanueva de Gómez|Villanueva del Aceral|Viñegra de Moraña|'
        'Vita',
        'Aldeanueva de Santa Cruz|Amavida|Arenas de San Pedro|Arevalillo|Avellaneda|Ávila|Becedas|'
        'Becedillas|Berrocalejo de Aragona|Bohoyo|Bonilla de la Sierra|Bularros|Burgohondo|'
        'Cabezas del Villar|Candeleda|Cardeñosa|Casas del Puerto|Casasola|Casavieja|Casillas|Cebreros|'
        'Cepeda la Mora|Chamartín|Cillán|Collado del Mirón|Cuevas del Valle|Diego del Carpio|El Arenal|'
        'El Barco de Ávila|El Barraco|El Hornillo|El Hoyo de Pinares|El Losar del Barco|El Mirón|'
        'El Tiemblo|Fresnedilla|Gallegos de Altamiros|Gallegos de Sobrinos|Gavilanes|Gil García|Gilbuena|'
        'Grandes y San Martín|Guisando|Herradón de Pinares|Higuera de las Dueñas|Hoyocasero|Hoyorredondo|'
        'Hoyos de Miguel Muñoz|Hoyos del Collado|Hoyos del Espino|Hurtumpascual|La Adrada|La Aldehuela|'
        'La Carrera|La Colilla|La Hija de Dios|La Horcajada|La Serrada|La Torre|Lanzahíta|'
        'Las Navas del Marqués|Los Llanos de Tormes|Manjabálago y Ortigosa de Rioalmar|Marlín|Martiherrero|'
        'Martínez|Mediana de Voltoya|Medinilla|Mengamuñoz|Mijares|Mingorría|Mironcillo|'
        'Mirueña de los Infanzones|Mombeltrán|Muñana|Muñopepe|Muñotello|Narrillos del Álamo|'
        'Narrillos del Rebollar|Narros del Puerto|Nava del Barco|Navacepedilla de Corneja|Navadijos|'
        'Navaescurial|Navahondilla|Navalacruz|Navalmoral|Navalonguilla|Navalosa|Navalperal de Pinares|'
        'Navalperal de Tormes|Navaluenga|Navaquesera|Navarredonda de Gredos|Navarredondilla|Navarrevisca|'
        'Navatalgordo|Navatejares|Neila de San Miguel|Ojos-Albos|Pascualcobo|Pedro Bernardo|Peguerinos|'
        'Piedrahíta|Piedralaves|Poveda|Poyales del Hoyo|Pradosegar|Puerto Castilla|Riofrío|'
        'San Bartolomé de Béjar|San Bartolomé de Pinares|San Esteban de los Patos|San Esteban del Valle|'
        'San García de Ingelmos|San Juan de Gredos|San Juan de la Nava|San Juan del Molinillo|'
        'San Juan del Olmo|San Lorenzo de Tormes|San Martín de la Vega del Alberche|San Martín del Pimpollar|'
        'San Miguel de Serrezuela|Sanchorreja|Santa Cruz de Pinares|Santa Cruz del Valle|'
        'Santa María de los Caballeros|Santa María del Cubillo|Santa María del Tiétar|Santiago del Collado|'
        'Santiago del Tormes|Serranillos|Solana de Ávila|Solana de Rioalmar|Solosancho|Sotalbo|'
        'Sotillo de la Adrada|Tolbaños|Tormellas|Tornadizos de Ávila|Tórtoles|Umbrías|Vadillo de la Sierra|'
        'Valdecasa|Villafranca de la Sierra|Villanueva de Ávila|Villanueva del Campillo|Villarejo del Valle|'
        'Villatoro|Zapardiel de la Cañada|Zapardiel de la Ribera',
    ),
}
