# -*- coding: utf-8 -*-
"""Argos (maqueta): genera las páginas HTML estáticas. Uso: python scripts/argos/build_paginas.py"""
import os

ROOT = os.path.join(os.path.dirname(__file__), '..', '..', 'argos')
V = '5'

HEAD = '''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} | Argos</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/argos/assets/shell.css?v={v}">
<link rel="stylesheet" href="/brujula/assets/fonts.css">
<link rel="stylesheet" href="/argos/assets/argos.css?v={v}">
<link rel="stylesheet" href="/brujula/assets/vendor/leaflet/leaflet.css">
<script src="/brujula/assets/vendor/chartjs/chart.umd.min.js"></script>
<script src="/brujula/assets/vendor/leaflet/leaflet.js"></script>
</head>
<body data-page="{page}">
<script src="/argos/assets/shell.js?v={v}"></script>
<header class="top"><h1><em>Argos</em> · {h1}</h1><span class="meta">Maqueta · datos ficticios</span></header>
<div class="maqueta"><b>Maqueta</b><span>Todos los datos son inventados y las ubicaciones de infraestructuras, aproximadas. Sirve para decidir qué paneles construir y con qué fuentes reales.</span></div>
<p id="err" class="note" hidden></p>
'''
TAIL = '''<p class="note">{nota}</p>
<script src="/argos/assets/argos.js?v={v}"></script>
</body>
</html>
'''


def mapa(titulo, em, tabs=True, extra=''):
    return ('<div class="split"><section class="card"><h2><span>%s <em>%s</em></span>%s</h2><div class="mapwrap"><div id="mapa" class="mapa alto" role="img" aria-label="Mapa de %s"></div>'
            '<div class="leyenda" id="ley"></div></div><div class="chips" id="chips"></div></section>' % (titulo, em, '<div class="tabs" id="capas" role="group" aria-label="Capas"></div>' if tabs else '', em)) + extra


def col(*cards):
    return '<div class="col">' + ''.join(cards) + '</div></div>\n'


def card(t, em, inner, tabs=''):
    return '<section class="card"><h2><span>%s <em>%s</em></span>%s</h2>%s</section>' % (t, em, tabs, inner)


def ch(id, h=260, alt=''):
    return '<div class="body"><div class="chart" style="height:%dpx"><canvas id="%s" role="img" aria-label="%s"></canvas></div></div>' % (h, id, alt)


def tb(id, extra=''):
    return '<div class="body scroll"><table class="t" id="%s"%s></table></div>' % (id, extra)


FICHA = '<div class="ficha-mapa" id="det"></div>'
KP = '<div class="kpis" id="kpis" aria-live="polite"></div>\n'
G2 = lambda a, b: '<div class="grid">' + a + b + '</div>\n'
G1 = lambda a: '<div class="grid one">' + a + '</div>\n'

PAGES = []


def page(slug, page_id, title, h1, desc, body, nota):
    PAGES.append((slug, page_id, title, h1, desc, body, nota))


page('', 'centro', 'Centro de mando', 'Centro de mando de operaciones con drones',
     'Maqueta del centro de mando: drones en vuelo, búsquedas, incendios y hallazgos en infraestructuras.',
     KP + mapa('Situación', 'operativa', tabs=False) + col(
         card('Actividad', 'reciente', '<ul class="feed" id="feed"></ul>'),
         card('Misiones', 'por tipo', ch('c1', 250, 'Misiones por tipo'))) +
     G2(card('Horas de vuelo', 'mensuales', ch('c2', 240, 'Horas de vuelo por mes')), card('Estado de la', 'flota', ch('c3', 240, 'Estado de la flota'))),
     'Vista resumen que se alimentaría de todos los demás paneles. En un despliegue real, cada alerta enlazaría con su panel de detalle y con la imagen o el vídeo que la originó.')

page('flota', 'flota', 'Flota y espacio aéreo', 'Flota, telemetría y espacio aéreo',
     'Maqueta de la flota de drones: telemetría, baterías, mantenimiento, meteorología de vuelo y zonas restringidas.',
     KP + mapa('Flota y', 'espacio aéreo', tabs=False) + col(
         card('Estado de la', 'flota', ch('c1', 230, 'Estado de la flota')),
         card('Condiciones de', 'vuelo', '<div class="body scroll" style="max-height:330px"><table class="t" id="meteo"></table></div>')) +
     G1(card('Drones', 'de la flota', '<div class="scroll"><table class="t" id="flota"></table></div>', '<div class="tabs" id="ftabs" role="group" aria-label="Filtrar por estado"></div>')),
     'Fuentes reales posibles: telemetría del propio dron (MAVLink / SDK del fabricante), zonas UAS de ENAIRE, avisos y viento de AEMET, índice Kp de la NOAA para la fiabilidad del GNSS.')

page('recursos', 'recursos', 'Mapa de recursos', 'Mapa de recursos de emergencia y seguridad',
     'Maqueta del mapa con centros 112, UME, bases navales y aéreas, helipuertos, comisarías, Guardia Civil y bomberos.',
     KP + mapa('Recursos', 'de emergencia', tabs=False) + col(
         card('Qué hay', 'cerca', FICHA, ''),
         card('Recursos', 'por tipo', ch('c1', 290, 'Recursos por tipo'))),
     'Ubicaciones aproximadas y nombres de ejemplo. Para el panel real: directorios de 112 autonómicos, Ministerio de Defensa, Interior, AENA, Salvamento Marítimo y OpenStreetMap (amenity=police, aeroway=helipad).')

page('desaparecidos', 'desaparecidos', 'Desaparecidos', 'Búsqueda de personas desaparecidas',
     'Maqueta de la búsqueda de desaparecidos con drones térmicos: cobertura, probabilidad y detecciones.',
     KP + mapa('Operación', 'de búsqueda') + col(
         card('Detección', 'seleccionada', FICHA),
         card('Casos', 'recientes', '<div class="body scroll" style="max-height:340px"><table class="t" id="casos"></table></div>')) +
     G2(card('Localización', 'con y sin dron', ch('c1', 260, 'Probabilidad de localización con y sin dron')), card('Localizados en 24 h', 'por perfil', ch('c2', 260, 'Localizados por perfil'))) +
     G1(card('Detecciones', 'térmicas del caso D-2611-0417', '<div class="scroll"><table class="t" id="dets"></table></div>')) +
     '<div class="warnbox"><b>Privacidad.</b> El panel trabaja con siluetas y firmas térmicas, no con rostros. El Reglamento europeo de IA permite la identificación biométrica a distancia solo en supuestos tasados y con autorización, entre ellos la búsqueda de personas desaparecidas; cualquier uso así exige revisión jurídica previa.</div>',
     'Los casos son ficticios; los perfiles y las curvas de localización, inventados. La parte de probabilidad de presencia seguiría modelos de comportamiento de personas perdidas (distancia recorrida según perfil y terreno).')

page('agro', 'agro', 'Agro y cultivos', 'Agricultura, cultivos y controles',
     'Maqueta de teledetección agraria con drones: NDVI, estrés hídrico, control de la PAC e indicios ilícitos.',
     KP + mapa('Parcelas', 'sobrevoladas') + col(
         card('Parcela', 'seleccionada', FICHA),
         card('Cultivos', 'por superficie', ch('c1', 260, 'Superficie por cultivo'))) +
     G2(card('NDVI', 'semanal', ch('c2', 260, 'NDVI semanal por cultivo')), card('Parcelas', 'con alerta', tb('tabla'))),
     'Sensor multiespectral (verde, rojo, borde rojo, infrarrojo cercano) para NDVI y estrés. El cruce con SIGPAC y el cultivo declarado en la PAC permite priorizar inspecciones sin visitar cada parcela.')

page('vespa', 'vespa', 'Vespa velutina', 'Avispa asiática (Vespa velutina): nidos detectados',
     'Maqueta de detección de nidos de Vespa velutina con drones: mapa, estado, prioridad y evolución estacional.',
     KP + mapa('Nidos de', 'Vespa velutina') + col(
         card('Nido', 'seleccionado', FICHA),
         card('Detección', 'mensual', ch('c1', 260, 'Nidos detectados y retirados por mes'))) +
     G2(card('Evolución', 'anual', ch('c2', 260, 'Nidos retirados por año')), card('Focos de', 'expansión', ch('c3', 260, 'Nidos por zona'))) +
     G1(card('Nidos de', 'prioridad alta', tb('tabla'))),
     'Los nidos secundarios (grandes, en copas de árboles) se ven mejor al caer la hoja, de octubre a diciembre. Un dron con cámara térmica y zoom los localiza a distancia y permite planificar la retirada con pértiga o con dron-pulverizador.')

page('incendios', 'incendios', 'Incendios y medio ambiente', 'Incendios forestales y vigilancia ambiental',
     'Maqueta de incendios, riesgo por provincia y detección de vertederos, vertidos y furtivismo con drones.',
     KP + mapa('Incendios y', 'medio ambiente', tabs=False) + col(
         card('Incendios', 'de la muestra', '<div class="body scroll"><table class="t" id="inc"></table></div>'),
         card('Vigilancia', 'ambiental', ch('c1', 240, 'Indicios medioambientales por tipo'))) +
     G2(card('Hectáreas', 'quemadas por año', ch('c2', 250, 'Hectáreas quemadas por año')), card('Provincias de', 'mayor riesgo', ch('c3', 250, 'Riesgo de incendio por provincia'))),
     'Datos reales posibles: focos NASA FIRMS y EFFIS, perímetros de Copernicus EMS, riesgo de AEMET, viento y humedad del combustible. El dron aporta el detalle a escala de metro que el satélite no ve.')

page('eventos', 'eventos', 'Eventos y multitudes', 'Eventos, aforos y multitudes',
     'Maqueta de conteo de asistentes, densidad y aforo en eventos con drones.',
     KP + mapa('Eventos', 'monitorizados', tabs=False) + col(card('Entradas', 'por hora', ch('c1', 260, 'Flujo de entrada por hora'))) +
     G1(card('Eventos', 'en curso', '<div class="scroll"><table class="t" id="tabla"></table></div>')),
     'El conteo se hace sobre imágenes, sin identificar a nadie. Los umbrales habituales de riesgo rondan las 4 personas por metro cuadrado. Los eventos de la muestra son ficticios aunque lleven nombres de lugares reales.')

page('infraestructuras', 'infra', 'Infraestructuras críticas', 'Inspección de infraestructuras críticas',
     'Maqueta de inspección con drones de líneas eléctricas, presas, puentes, parques eólicos y solares, gasoductos y vías.',
     KP + mapa('Activos', 'inspeccionados') + col(
         card('Activo', 'seleccionado', FICHA),
         card('Hallazgos', 'por tipo', ch('c1', 300, 'Hallazgos por tipo de infraestructura'))) +
     G1(card('Hallazgos críticos y', 'moderados', '<div class="scroll"><table class="t" id="tabla"></table></div>')),
     'Los activos y hallazgos son inventados. En la práctica, la inspección compara imágenes nuevas con las anteriores del mismo punto (detección de cambios) y priorizando por severidad.')

page('movilidad', 'movilidad', 'Movilidad y trenes', 'Movilidad: trenes y tráfico',
     'Maqueta de la posición de los trenes y las retenciones de tráfico en tiempo real.',
     KP + mapa('Trenes y', 'tráfico', tabs=False) + col(
         card('Puntualidad', 'por servicio', ch('c1', 220, 'Puntualidad por tipo de tren')),
         card('Mayores', 'retenciones', '<div class="body scroll" style="max-height:320px"><table class="t" id="ret"></table></div>')) +
     G1(card('Trenes en', 'circulación', '<div class="scroll"><table class="t" id="trenes"></table></div>')),
     'Los trenes se mueven de forma simulada. Renfe publica en datos abiertos las posiciones en tiempo real (GTFS-Realtime) de buena parte de sus servicios, y la DGT publica incidencias y cámaras de tráfico; habría que confirmar cobertura y condiciones de reutilización de cada feed.')

SLIDER = '<div class="slider"><label for="hora">Evolución del perímetro: <b id="horat"></b></label><input type="range" id="hora" min="0" max="4" value="4" step="1"></div>'
page('seguimiento-incendios', 'seguimiento', 'Seguimiento de incendios', 'Seguimiento de incendios en tiempo real',
     'Maqueta del seguimiento de incendios con drones: perímetro, evolución, frentes, previsión, poblaciones y medios.',
     KP + mapa('Seguimiento', 'del incendio').replace('</section>', SLIDER + '</section>', 1) + col(
         card('Incendio', 'seleccionado', FICHA),
         card('Cronología', 'del incendio', '<ul class="feed" id="tl" style="max-height:260px"></ul>')) +
     G2(card('Superficie y', 'contención', ch('c1', 270, 'Superficie y contención por hora')), card('Velocidad de', 'propagación', ch('c2', 270, 'Velocidad de propagación'))) +
     G2(card('Frentes', 'del incendio', '<div class="body scroll"><table class="t" id="frentes"></table></div>'), card('Poblaciones', 'en riesgo', '<div class="body scroll"><table class="t" id="pobl"></table></div>')) +
     G1(card('Medios', 'desplegados', '<div class="body scroll"><table class="t" id="medios"></table></div>')),
     'El perímetro lo dibuja el dron térmico en cada pasada y el modelo de propagación (tipo Rothermel o FARSITE) estima el avance con viento, humedad y combustible. Datos ficticios; los nombres de incendios y poblaciones no corresponden a sucesos reales.')

page('fauna', 'fauna', 'Fauna protegida', 'Seguimiento de fauna amenazada',
     'Maqueta de seguimiento de lince ibérico, lobo ibérico, oso pardo, quebrantahuesos, águila imperial y urogallo con drones y collares GPS.',
     KP + mapa('Fauna', 'amenazada') + col(
         card('Ejemplar', 'seleccionado', FICHA + '<div class="body" style="padding-top:0"><div class="chart" style="height:150px"><canvas id="c3" role="img" aria-label="Actividad en las últimas 24 horas"></canvas></div></div>'),
         card('Evolución de la', 'población', ch('c1', 250, 'Evolución de la población'))) +
     G2(card('Amenazas', 'detectadas', ch('c2', 250, 'Amenazas por tipo')), card('Alertas', 'abiertas', '<div class="body scroll" style="max-height:300px"><table class="t" id="tabla"></table></div>')) +
     '<div class="warnbox"><b>Los drones también molestan.</b> Volar cerca de un nido, una madriguera o un cantadero puede hacer que los animales abandonen la cría. Por eso el panel marca zonas de exclusión de vuelo alrededor de cada refugio activo y el sistema las trataría como zonas restringidas al planificar misiones, con autorización del organismo de conservación.</div>',
     'Cifras, collares, nidos y amenazas ficticios; la ubicación de refugios reales de especies amenazadas es información sensible y un panel real la restringiría por completo. Las categorías de conservación son orientativas: la referencia es el Catálogo Español de Especies Amenazadas.')


def sensor(t, tags, items):
    return '<section class="card"><h2><span>%s</span></h2><div class="body">%s<ul>%s</ul></div></section>' % (t, ''.join('<span class="tag">%s</span>' % x for x in tags), ''.join('<li>%s</li>' % i for i in items))


CATALOGO = KP.replace('id="kpis" aria-live="polite"', 'id="kpis"') .replace('<div class="kpis" id="kpis"></div>', '''<div class="kpis"><div class="kpi"><span>Sensores</span><b>6</b><small>tipos de carga útil</small></div><div class="kpi"><span>Familias de datos</span><b>9</b><small>del vídeo a la telemetría</small></div><div class="kpi"><span>Paneles</span><b>10</b><small>de esta maqueta</small></div></div>''') + '''
<div class="flujo"><span>1 · Captura</span><i>→</i><span>2 · Georreferenciación</span><i>→</i><span>3 · Detección con IA</span><i>→</i><span>4 · Verificación humana</span><i>→</i><span class="f">5 · Panel y alerta</span></div>
<div class="cat">''' + sensor('Cámara visible (RGB)', ['vídeo 4K', 'foto 20-45 MP', 'ortomosaico'], [
    'Fotogrametría: modelos 3D y ortofotos de escenas, parcelas y edificios (centimétrica).', 'Detección de vehículos, embarcaciones, personas, nidos, vertederos y obras ilegales.', 'Cambio entre dos pasadas: qué ha aparecido o desaparecido en un lugar.',
    'Lectura de matrículas solo con base legal y autorización específica.']) + sensor('Cámara térmica (infrarrojo)', ['radiométrica', '640 × 512'], [
    'Personas y animales de noche o bajo la copa: desaparecidos, fauna, cazadores.', 'Focos de incendio y puntos calientes en tendidos, subestaciones, paneles solares y cuadros eléctricos.',
    'Fugas de calor en edificios, nidos de Vespa velutina (la colonia calienta el nido), animales atropellados.']) + sensor('Multiespectral e hiperespectral', ['NDVI', 'borde rojo', 'NIR'], [
    'Vigor de la vegetación (NDVI), estrés hídrico, plagas y enfermedades antes de que se vean.', 'Cultivo real frente al declarado en la PAC; cultivos ilícitos (cannabis) y parcelas abandonadas.', 'Riesgo de incendio por humedad del combustible vegetal.',
    'Calidad del agua: algas, vertidos, turbidez.']) + sensor('LiDAR', ['nube de puntos', '3D'], [
    'Modelo digital del terreno bajo la vegetación: fosas, caminos ocultos, yacimientos, deslizamientos.', 'Altura de árboles y distancia a conductores en líneas eléctricas (poda preventiva).', 'Volumen de acopios, canteras y vertederos.',
    'Cartografía de escenas de accidente o de crimen con precisión de centímetros.']) + sensor('Sensores de gas y atmósfera', ['óptico de gas', 'CH4', 'CO2'], [
    'Fugas de metano en gasoductos y vertederos.', 'Nube tóxica o humo tras un accidente químico o incendio industrial.', 'Calidad del aire sobre núcleos urbanos y polígonos.']) + sensor('Telemetría y comunicaciones', ['GNSS', 'IMU', 'enlace'], [
    'Posición, altura, velocidad, rumbo, batería, señal y satélites: base del panel de flota.', 'Registro de vuelo para trazabilidad legal y análisis posterior.', 'Detección de interferencias de GNSS y de enlace (inhibidores, jamming).',
    'Identificación remota (Remote ID) y estado del espacio aéreo.']) + '''</div>
<div class="grid">''' + card('Datos que se', 'podrían extraer', '''<div class="body"><ul>
<li><b>Personas:</b> siluetas térmicas, trayectorias, conteo de multitudes, densidad. No identidades.</li>
<li><b>Vehículos y embarcaciones:</b> tipo, color, posición y movimiento; matrículas solo con base legal.</li>
<li><b>Territorio:</b> cultivos, vegetación, humedad, quemado, deslizamientos, ocupaciones ilegales.</li>
<li><b>Infraestructuras:</b> defectos, deformaciones, puntos calientes, invasión de la vegetación.</li>
<li><b>Fauna y plagas:</b> nidos de Vespa velutina, fauna en carretera, procesionaria, mortandad.</li>
<li><b>Emergencias:</b> perímetros de incendio, nivel de inundación, daños tras terremoto o DANA.</li>
<li><b>Escenas:</b> modelos 3D de siniestros y de escenas del crimen.</li>
<li><b>Entorno:</b> viento, temperatura, humedad y presión medidos en vuelo.</li>
<li><b>Operación:</b> horas, baterías, mantenimiento, cumplimiento de espacios aéreos.</li></ul></div>''') + card('Más paneles', 'que añadiría', '''<div class="body"><ul>
<li><b>Inundaciones y DANA:</b> cota de agua, cauces desbordados y cortes de carreteras sobre datos de las confederaciones hidrográficas.</li>
<li><b>Costas y mar:</b> vertidos, embarcaciones sin identificar, ocupación de dominio público, búsqueda en el mar con Salvamento Marítimo.</li>
<li><b>Fronteras y puertos:</b> vigilancia perimetral de Ceuta, Melilla y costas, con tráfico marítimo (AIS).</li>
<li><b>Escenas de accidente:</b> cartografiado 3D en 10 minutos para reabrir antes la vía.</li>
<li><b>Antidrón:</b> detección y registro de drones no autorizados cerca de aeropuertos y cárceles.</li>
<li><b>Seguridad vial:</b> puntos negros, adelantamientos peligrosos, aforos de vía.</li>
<li><b>Prisiones y paquetes:</b> vigilancia de perímetros y detección de entrega de objetos por drones.</li>
<li><b>Sismos y volcanes:</b> daños y deformación del terreno (La Palma, Canarias).</li>
<li><b>Alerta temprana:</b> aviso a 112 y Protección Civil a partir de AEMET y de los sensores del dron.</li></ul></div>''') + '</div>\n' + \
    '<div class="warnbox"><b>Marco legal a revisar antes de construir nada real.</b> La operación de drones en España se rige por el Reglamento europeo 2019/947 y el Real Decreto 1036/2017, con AESA y ENAIRE como referentes; las zonas de vuelo restringido se consultan en ENAIRE Drones. El tratamiento de imágenes de personas depende del Reglamento (UE) 2016/679 y de la Ley Orgánica 7/2021 para fines policiales, y el uso de videovigilancia por las Fuerzas y Cuerpos de Seguridad, de la Ley Orgánica 4/1997. El Reglamento europeo de IA limita la identificación biométrica en espacios públicos. Todo esto exige confirmación del área jurídica del organismo que use el sistema.</div>\n'
page('datos', 'datos', 'Qué captura un dron', 'Qué datos se pueden extraer de un dron',
     'Catálogo de sensores de un dron, los datos que producen, los paneles que alimentan y el marco legal en España.',
     CATALOGO, 'Esta página resume las capacidades técnicas habituales de drones profesionales; no describe un producto concreto.')

for slug, pid, title, h1, desc, body, nota in PAGES:
    d = os.path.join(ROOT, slug) if slug else ROOT
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(HEAD.format(title=title, desc=desc, page=pid, h1=h1, v=V) + body + TAIL.format(nota=nota, v=V))
print('páginas:', len(PAGES))
