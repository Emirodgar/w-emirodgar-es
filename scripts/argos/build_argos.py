# -*- coding: utf-8 -*-
"""Argos (maqueta): genera datos FICTICIOS en argos/data/*.json.
Las ubicaciones de infraestructuras son aproximadas y las cifras operativas inventadas.
Uso: python scripts/argos/build_argos.py
"""
import json, math, random, os

R = random.Random(20261129)
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'argos', 'data')
os.makedirs(OUT, exist_ok=True)


def save(name, obj):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def jit(lat, lon, km=3):
    d = km / 111.0
    return round(lat + R.uniform(-d, d), 4), round(lon + R.uniform(-d, d) / max(.3, math.cos(math.radians(lat))), 4)


# (nombre, lat, lon, ccaa)
CAP = [
    ('A Coruña', 43.3623, -8.4115, 'Galicia'), ('Vitoria-Gasteiz', 42.8467, -2.6716, 'País Vasco'), ('Albacete', 38.9943, -1.8585, 'Castilla-La Mancha'),
    ('Alicante', 38.3452, -0.4810, 'C. Valenciana'), ('Almería', 36.8340, -2.4637, 'Andalucía'), ('Oviedo', 43.3614, -5.8494, 'Asturias'),
    ('Ávila', 40.6564, -4.7001, 'Castilla y León'), ('Badajoz', 38.8794, -6.9707, 'Extremadura'), ('Palma', 39.5696, 2.6502, 'Baleares'),
    ('Barcelona', 41.3874, 2.1686, 'Cataluña'), ('Burgos', 42.3439, -3.6969, 'Castilla y León'), ('Cáceres', 39.4753, -6.3724, 'Extremadura'),
    ('Cádiz', 36.5271, -6.2886, 'Andalucía'), ('Santander', 43.4623, -3.8099, 'Cantabria'), ('Castellón', 39.9864, -0.0513, 'C. Valenciana'),
    ('Ciudad Real', 38.9848, -3.9274, 'Castilla-La Mancha'), ('Córdoba', 37.8882, -4.7794, 'Andalucía'), ('Cuenca', 40.0704, -2.1374, 'Castilla-La Mancha'),
    ('Girona', 41.9794, 2.8214, 'Cataluña'), ('Granada', 37.1773, -3.5986, 'Andalucía'), ('Guadalajara', 40.6333, -3.1667, 'Castilla-La Mancha'),
    ('San Sebastián', 43.3183, -1.9812, 'País Vasco'), ('Huelva', 37.2614, -6.9447, 'Andalucía'), ('Huesca', 42.1401, -0.4089, 'Aragón'),
    ('Jaén', 37.7796, -3.7849, 'Andalucía'), ('León', 42.5987, -5.5671, 'Castilla y León'), ('Lleida', 41.6176, 0.6200, 'Cataluña'),
    ('Logroño', 42.4627, -2.4449, 'La Rioja'), ('Lugo', 43.0121, -7.5558, 'Galicia'), ('Madrid', 40.4168, -3.7038, 'Madrid'),
    ('Málaga', 36.7213, -4.4214, 'Andalucía'), ('Murcia', 37.9922, -1.1307, 'Murcia'), ('Pamplona', 42.8125, -1.6458, 'Navarra'),
    ('Ourense', 42.3358, -7.8639, 'Galicia'), ('Palencia', 42.0096, -4.5288, 'Castilla y León'), ('Las Palmas', 28.1235, -15.4363, 'Canarias'),
    ('Pontevedra', 42.4310, -8.6444, 'Galicia'), ('Salamanca', 40.9701, -5.6635, 'Castilla y León'), ('Santa Cruz de Tenerife', 28.4636, -16.2518, 'Canarias'),
    ('Segovia', 40.9429, -4.1088, 'Castilla y León'), ('Sevilla', 37.3891, -5.9845, 'Andalucía'), ('Soria', 41.7636, -2.4649, 'Castilla y León'),
    ('Tarragona', 41.1189, 1.2445, 'Cataluña'), ('Teruel', 40.3456, -1.1065, 'Aragón'), ('Toledo', 39.8628, -4.0273, 'Castilla-La Mancha'),
    ('Valencia', 39.4699, -0.3763, 'C. Valenciana'), ('Valladolid', 41.6523, -4.7245, 'Castilla y León'), ('Bilbao', 43.2630, -2.9350, 'País Vasco'),
    ('Zamora', 41.5034, -5.7467, 'Castilla y León'), ('Zaragoza', 41.6488, -0.8891, 'Aragón'), ('Ceuta', 35.8894, -5.3213, 'Ceuta'), ('Melilla', 35.2923, -2.9381, 'Melilla'),
]
CAPD = {c[0]: c for c in CAP}

# ---------------------------------------------------------------- recursos
rec = []


def add(tipo, nombre, lat, lon, **kw):
    d = {'t': tipo, 'n': nombre, 'lat': round(lat, 4), 'lon': round(lon, 4)}
    d.update(kw)
    rec.append(d)


# 112 (un centro por comunidad; ubicaciones aproximadas)
for n, lat, lon in [('Andalucía', 37.3891, -5.9845), ('Aragón', 41.6488, -0.8891), ('Asturias', 43.4300, -5.8700), ('Baleares', 39.5696, 2.6502),
                    ('Canarias', 28.1235, -15.4363), ('Cantabria', 43.4623, -3.8099), ('Castilla y León', 41.6523, -4.7245), ('Castilla-La Mancha', 39.8628, -4.0273),
                    ('Cataluña', 41.1561, 1.1069), ('C. Valenciana', 39.4699, -0.3763), ('Extremadura', 38.9161, -6.3437), ('Galicia', 42.8800, -8.5500),
                    ('Madrid', 40.4168, -3.7038), ('Murcia', 37.9922, -1.1307), ('Navarra', 42.8125, -1.6458), ('País Vasco', 42.8467, -2.6716),
                    ('La Rioja', 42.4627, -2.4449), ('Ceuta', 35.8894, -5.3213), ('Melilla', 35.2923, -2.9381)]:
    add('112', 'Centro 112 · ' + n, lat, lon, llamadas_dia=R.randint(900, 14000), tiempo_resp_s=R.randint(5, 14), turnos=R.choice([3, 4]))

for n, lat, lon in [('Cuartel General y BIEM I · Torrejón de Ardoz', 40.4967, -3.4457), ('BIEM II · Morón de la Frontera', 37.1747, -5.6156),
                    ('BIEM III · Bétera', 39.5900, -0.4600), ('BIEM IV · Zaragoza', 41.6489, -0.8333), ('BIEM V · León', 42.5890, -5.6100),
                    ('Destacamento Canarias · Gran Canaria', 28.0100, -15.4200)]:
    add('UME', 'UME ' + n, lat, lon, efectivos=R.randint(450, 900), preaviso_h=R.choice([1, 2, 4]))

for n, lat, lon in [('Rota', 36.6450, -6.3500), ('Arsenal de Ferrol', 43.4800, -8.2400), ('Arsenal de Cartagena', 37.5850, -0.9770),
                    ('Arsenal de San Fernando (La Carraca)', 36.4740, -6.1960), ('Base Naval de Las Palmas', 28.1450, -15.4150), ('Estación Naval de Mahón', 39.8870, 4.2680),
                    ('Escuela Naval de Marín', 42.3950, -8.7000)]:
    add('naval', 'Base naval · ' + n, lat, lon)

for n, lat, lon in [('Torrejón', 40.4967, -3.4457), ('Getafe', 40.2944, -3.7234), ('Cuatro Vientos', 40.3700, -3.7860), ('Zaragoza', 41.6667, -1.0414),
                    ('Morón', 37.1747, -5.6156), ('Los Llanos (Albacete)', 38.9486, -1.8636), ('Talavera la Real', 38.8908, -6.8133), ('Armilla (Granada)', 37.1333, -3.6333),
                    ('León', 42.5890, -5.6556), ('Matacán (Salamanca)', 40.9519, -5.5019), ('Gando (Gran Canaria)', 27.9319, -15.3866)]:
    add('aerea', 'Base aérea · ' + n, lat, lon)

# helipuertos hospitalarios y pistas
for n, lat, lon in [('H. 12 de Octubre (Madrid)', 40.3753, -3.6993), ('H. La Paz (Madrid)', 40.4812, -3.6870), ('H. Gregorio Marañón (Madrid)', 40.4189, -3.6711),
                    ('H. Vall d\'Hebron (Barcelona)', 41.4281, 2.1400), ('H. Virgen del Rocío (Sevilla)', 37.3592, -5.9784), ('H. La Fe (Valencia)', 39.4440, -0.3760),
                    ('H. de Cruces (Barakaldo)', 43.2820, -2.9860), ('H. Valdecilla (Santander)', 43.4570, -3.8310), ('H. Central de Asturias (Oviedo)', 43.3680, -5.8190),
                    ('CHUS (Santiago)', 42.8710, -8.5640), ('H. Dr. Negrín (Las Palmas)', 28.1270, -15.4250), ('H. Reina Sofía (Córdoba)', 37.8760, -4.8000),
                    ('H. Miguel Servet (Zaragoza)', 41.6330, -0.9070), ('H. Clínico (Valladolid)', 41.6590, -4.7090), ('H. Virgen de la Arrixaca (Murcia)', 37.9400, -1.1700)]:
    add('helipuerto', 'Helipuerto ' + n, lat, lon, operador=R.choice(['SAMU / 112', 'SUMMA 112', 'Hospital']), nocturno=R.random() > .3)
for n, lat, lon in [('Salvamento Marítimo · Base Helimer Santander', 43.4270, -3.8200), ('Salvamento Marítimo · Base Helimer A Coruña', 43.3020, -8.3770),
                    ('Salvamento Marítimo · Base Helimer Almería', 36.8440, -2.3700), ('Salvamento Marítimo · Base Helimer Valencia', 39.4890, -0.4700),
                    ('Salvamento Marítimo · Base Helimer Palma', 39.5517, 2.7388), ('Guardia Civil · Servicio Aéreo (Madrid)', 40.3500, -3.8400),
                    ('Policía Nacional · Unidad de Helicópteros', 40.3700, -3.7900), ('Pista helicóptero forestal · Sierra de Gredos', 40.2400, -5.2200),
                    ('Pista helicóptero forestal · El Bierzo', 42.6000, -6.6000), ('Pista helicóptero forestal · Sierra Nevada', 37.0900, -3.2800),
                    ('Pista helicóptero forestal · Cazorla', 37.9200, -2.9000), ('Pista helicóptero forestal · Doñana', 37.0000, -6.4400)]:
    add('pista', n, lat, lon, clase=('base' if 'Base' in n or 'Servicio' in n or 'Unidad' in n else 'pista'))

# comisarías, comandancias y bomberos
for n, lat, lon, cc in CAP:
    la, lo = jit(lat, lon, 1.2)
    add('policia', 'Jefatura / Comisaría Provincial · ' + n, la, lo, ccaa=cc, plantilla=R.randint(180, 2600))
    la, lo = jit(lat, lon, 2.5)
    add('gc', 'Comandancia Guardia Civil · ' + n, la, lo, ccaa=cc, plantilla=R.randint(350, 1900))
    la, lo = jit(lat, lon, 2.0)
    add('bomberos', 'Parque de bomberos · ' + n, la, lo, ccaa=cc)
for n, lat, lon in [('Gijón', 43.5322, -5.6611), ('Vigo', 42.2406, -8.7207), ('Jerez de la Frontera', 36.6850, -6.1260), ('Marbella', 36.5100, -4.8860), ('Elche', 38.2699, -0.7126),
                    ('Cartagena', 37.6257, -0.9966), ('Móstoles', 40.3223, -3.8650), ('Alcalá de Henares', 40.4820, -3.3635), ('Getafe', 40.3057, -3.7329), ('Badalona', 41.4500, 2.2474),
                    ('L\'Hospitalet', 41.3596, 2.1002), ('Sabadell', 41.5433, 2.1094), ('Terrassa', 41.5630, 2.0089), ('Algeciras', 36.1408, -5.4562), ('Torremolinos', 36.6200, -4.4990),
                    ('Benidorm', 38.5411, -0.1225), ('Ibiza', 38.9067, 1.4206), ('Santiago', 42.8782, -8.5448), ('Ferrol', 43.4844, -8.2328), ('Talavera de la Reina', 39.9635, -4.8308),
                    ('Ponferrada', 42.5466, -6.5963), ('Fuengirola', 36.5400, -4.6250), ('San Fernando', 36.4630, -6.1990), ('Irun', 43.3380, -1.7890)]:
    add('policia', 'Comisaría Local · ' + n, lat, lon, ccaa='', plantilla=R.randint(60, 420))

save('recursos.json', {'recursos': rec})

# ---------------------------------------------------------------- flota
MODELOS = [('DJI Matrice 350 RTK', 'multirrotor', 55, 'térmica + zoom + LiDAR'), ('DJI Matrice 30T', 'multirrotor', 41, 'térmica + zoom'),
           ('DJI Mavic 3 Thermal', 'multirrotor', 45, 'térmica compacta'), ('Parrot Anafi USA', 'multirrotor', 32, 'térmica + zoom 32x'),
           ('WingtraOne Gen II', 'ala fija VTOL', 59, 'mapeo RGB 42 MP'), ('Delair UX11', 'ala fija', 56, 'multiespectral'),
           ('Aerovironment Puma', 'ala fija', 150, 'EO/IR gimbal'), ('Drone jaula (interior)', 'multirrotor', 12, 'inspección confinada')]
UNIDADES = ['GRS Madrid', 'GRS Barcelona', 'GEAS Galicia', 'GEAS Andalucía', 'SEPRONA Castilla y León', 'UME Torrejón', 'UME Morón', 'Policía Nacional · UIP',
            'Guardia Civil · Servicio Aéreo', 'Policía Local Salamanca', 'Ertzaintza · Unidad Aérea', 'Mossos · Unitat Drons', 'Salvamento Marítimo', 'SAR Aragón', 'Bomberos Valencia']
MISIONES = ['Búsqueda de persona', 'Vigilancia de evento', 'Inspección de infraestructura', 'Foco de incendio', 'Detección de nido', 'Control de cultivo', 'Atestado de tráfico', 'Vigilancia perimetral', 'Cartografiado 3D de escena']
fl = []
for i in range(36):
    m = R.choice(MODELOS)
    u = R.choice(UNIDADES)
    c = R.choice(CAP)
    estado = R.choices(['En vuelo', 'En base', 'Cargando', 'Mantenimiento', 'En ruta'], [34, 30, 14, 8, 14])[0]
    la, lo = jit(c[1], c[2], 25)
    fl.append({'id': 'ARG-%03d' % (i + 11), 'modelo': m[0], 'tipo': m[1], 'autonomia_min': m[2], 'sensores': m[3], 'unidad': u, 'base': c[0],
               'estado': estado, 'bateria': R.randint(14, 100) if estado != 'Mantenimiento' else 0, 'lat': la, 'lon': lo,
               'altura_m': R.randint(30, 120) if estado == 'En vuelo' else 0, 'vel_kmh': R.randint(8, 62) if estado == 'En vuelo' else 0,
               'senal_dbm': -R.randint(48, 92), 'gnss_sats': R.randint(14, 28), 'horas_total': round(R.uniform(40, 1900), 1),
               'mision': R.choice(MISIONES) if estado in ('En vuelo', 'En ruta') else '', 'piloto': 'Piloto %s%d' % (R.choice('ABCDEFGH'), R.randint(1, 9)),
               'mant_en_dias': R.randint(-6, 120)})

# meteo go/no-go por base
meteo = []
for c in R.sample(CAP, 18):
    v = round(R.uniform(3, 42), 0)
    ra = round(v * R.uniform(1.2, 1.8), 0)
    vis = round(R.uniform(1.5, 20), 1)
    ll = round(max(0, R.gauss(.2, 1.2)), 1)
    kp = round(R.uniform(0, 5.5), 1)
    ok = 'apto' if v < 25 and ra < 38 and vis > 5 and ll < 1.5 and kp < 5 else ('limitado' if v < 35 and vis > 3 and ll < 4 else 'no apto')
    meteo.append({'base': c[0], 'viento_kmh': v, 'racha_kmh': ra, 'vis_km': vis, 'lluvia_mmh': ll, 'kp': kp, 'temp': R.randint(2, 21), 'estado': ok})
meteo.sort(key=lambda x: {'apto': 0, 'limitado': 1, 'no apto': 2}[x['estado']])

# zonas de espacio aéreo restringido (círculos alrededor de aeropuertos; radios orientativos)
AER = [('Madrid-Barajas', 40.4983, -3.5676, 8), ('Barcelona-El Prat', 41.2971, 2.0785, 8), ('Palma de Mallorca', 39.5517, 2.7388, 8), ('Málaga-Costa del Sol', 36.6749, -4.4991, 8),
       ('Alicante-Elche', 38.2822, -0.5582, 8), ('Sevilla', 37.4180, -5.8931, 8), ('Valencia', 39.4893, -0.4816, 8), ('Bilbao', 43.3011, -2.9106, 8), ('Gran Canaria', 27.9319, -15.3866, 8),
       ('Tenerife Sur', 28.0445, -16.5725, 8), ('Santiago', 42.8963, -8.4151, 8), ('Zaragoza', 41.6662, -1.0415, 8), ('Girona', 41.9010, 2.7605, 8), ('Asturias', 43.5636, -6.0346, 8),
       ('Vigo', 42.2318, -8.6268, 8), ('Granada', 37.1887, -3.7774, 8), ('Almería', 36.8439, -2.3701, 8), ('Reus', 41.1474, 1.1672, 8), ('Santander', 43.4271, -3.8200, 8), ('Salamanca', 40.9519, -5.5019, 8)]
zonas = [{'n': a[0], 'lat': a[1], 'lon': a[2], 'r_km': a[3], 'tipo': 'Aeropuerto'} for a in AER]
zonas += [{'n': 'Central nuclear de Almaraz', 'lat': 39.8081, 'lon': -5.6975, 'r_km': 3, 'tipo': 'Infraestructura crítica'},
          {'n': 'Central nuclear de Ascó', 'lat': 41.2000, 'lon': 0.5700, 'r_km': 3, 'tipo': 'Infraestructura crítica'},
          {'n': 'Parque Nacional de Doñana', 'lat': 37.0000, 'lon': -6.4400, 'r_km': 12, 'tipo': 'Espacio protegido'},
          {'n': 'Zona militar · Base de Rota', 'lat': 36.6450, 'lon': -6.3500, 'r_km': 4, 'tipo': 'Zona militar'}]
save('flota.json', {'flota': fl, 'meteo': meteo, 'zonas': zonas,
                    'horas_mes': [{'mes': m, 'horas': R.randint(380, 1100) + (180 if m in ('jul', 'ago') else 0)} for m in ['dic', 'ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov']],
                    'misiones_tipo': [{'tipo': t, 'n': R.randint(40, 640)} for t in MISIONES]})

# ---------------------------------------------------------------- desaparecidos
CEN = (40.2500, -5.2200)  # Sierra de Gredos (ficticio)
celdas = []
for i in range(14):
    for j in range(14):
        lat = CEN[0] + (i - 7) * .0042
        lon = CEN[1] + (j - 7) * .0055
        d = math.hypot(i - 7 + .5, j - 7 + .5)
        cob = max(0, min(100, int(100 - d * 9 + R.gauss(0, 14))))
        prob = max(0, round(math.exp(-((i - 5.2) ** 2 + (j - 8.1) ** 2) / 14) * 100 + R.gauss(0, 4)))
        celdas.append({'lat': round(lat, 5), 'lon': round(lon, 5), 'cob': cob, 'prob': prob})
det = []
tipos = [('Persona (firma térmica)', .92), ('Persona (firma térmica)', .74), ('Persona (firma térmica)', .41), ('Jabalí', .88), ('Jabalí', .81), ('Corzo', .85), ('Ciervo', .90),
         ('Vaca', .95), ('Roca calentada', .62), ('Hoguera residual', .55), ('Mochila / objeto', .48), ('Persona (firma térmica)', .66)]
for k, (t, c) in enumerate(tipos):
    la, lo = jit(CEN[0] + .006, CEN[1] + .016, 0.9 if k < 4 else 1.6)
    det.append({'id': 'D%02d' % (k + 1), 'tipo': t, 'conf': c, 'lat': la, 'lon': lo, 'temp_c': round(R.uniform(26, 36) if 'Persona' in t else R.uniform(18, 38), 1),
                'hora': '%02d:%02d' % (R.randint(7, 12), R.randint(0, 59)), 'estado': R.choice(['Pendiente de verificar', 'Descartada', 'Verificada por equipo terrestre']) if 'Persona' in t else 'Descartada automáticamente'})
det[0]['estado'] = 'Pendiente de verificar'
det[1]['estado'] = 'Pendiente de verificar'
CASOS = [
    ('D-2611-0417', 'Varón, 78 años · deterioro cognitivo', 'Candeleda (Ávila)', 'Búsqueda activa', 31, CAP[6]),
    ('D-2611-0409', 'Mujer, 34 años · senderista', 'Cercedilla (Madrid)', 'Búsqueda activa', 19, CAP[29]),
    ('D-2611-0398', 'Menor, 9 años · fuga de domicilio', 'Salamanca', 'Localizado', 3, CAP[37]),
    ('D-2611-0391', 'Varón, 61 años · cazador', 'Sierra de Cazorla (Jaén)', 'Búsqueda activa', 47, CAP[24]),
    ('D-2611-0388', 'Mujer, 82 años · deterioro cognitivo', 'Ourense', 'Localizada', 11, CAP[33]),
    ('D-2611-0372', 'Varón, 27 años · montañero', 'Picos de Europa (Asturias)', 'Búsqueda suspendida (meteo)', 62, CAP[5]),
    ('D-2611-0366', 'Varón, 15 años · riesgo vulnerable', 'Valencia', 'Localizado', 8, CAP[44]),
    ('D-2611-0350', 'Mujer, 52 años · bañista', 'Costa de Almería', 'Búsqueda activa', 26, CAP[4]),
]
casos = [{'id': c[0], 'perfil': c[1], 'lugar': c[2], 'estado': c[3], 'horas': c[4], 'drones': R.randint(1, 5) if 'activa' in c[3] else 0,
          'km2': round(R.uniform(.8, 14), 1), 'lat': jit(c[5][1], c[5][2], 40)[0], 'lon': jit(c[5][1], c[5][2], 40)[1]} for c in CASOS]
casos[0].update({'lat': CEN[0], 'lon': CEN[1]})
curva = []
for h in [1, 3, 6, 12, 24, 48, 72, 96]:
    curva.append({'h': h, 'sin': round(100 * (1 - math.exp(-h / 52)) * .62, 1), 'con': round(100 * (1 - math.exp(-h / 14)) * .91, 1)})
perfiles = [{'perfil': p, 'casos': R.randint(30, 420), 'loc_24h': R.randint(55, 96)} for p in ['Deterioro cognitivo', 'Menor', 'Senderista / montañero', 'Cazador', 'Bañista / mar', 'Riesgo vulnerable', 'Persona con salud mental']]
save('desaparecidos.json', {'centro': CEN, 'celdas': celdas, 'detecciones': det, 'casos': casos, 'curva': curva, 'perfiles': perfiles,
                            'ultima_posicion': {'lat': CEN[0] + .0063, 'lon': CEN[1] - .0108, 'hora': 'Sáb 07:40'},
                            'rutas_vuelo': [[[CEN[0] + (-6 + k) * .0042, CEN[1] + (-6.5 if k % 2 == 0 else 6.5) * .0055] for k in range(13)]]})

# ---------------------------------------------------------------- agro
CULT = [('Cereal de invierno', '#d9b44a'), ('Girasol', '#f5b942'), ('Olivar', '#7aa35a'), ('Viñedo', '#a78bfa'), ('Maíz', '#34d399'), ('Barbecho', '#8e9ab3'), ('Cítricos', '#fb923c'), ('Frutal', '#f472b6')]
ZONAS_AGRO = [('Ribera del Duero (Burgos)', 41.65, -3.70), ('La Mancha (Ciudad Real)', 39.20, -3.20), ('Campiña de Jaén', 37.80, -3.80), ('Valle del Ebro (Zaragoza)', 41.60, -1.10),
              ('Huerta de Murcia', 37.95, -1.15), ('Campo de Cartagena', 37.70, -1.00), ('Poniente de Almería', 36.78, -2.75), ('Vega de Granada', 37.20, -3.70),
              ('Tierra de Campos (Palencia)', 42.10, -4.80), ('Ribera del Guadiana (Badajoz)', 38.90, -6.50), ('La Plana (Castellón)', 39.90, -0.10), ('Penedès (Barcelona)', 41.35, 1.70)]
parc = []
pid = 1
for zn, lat, lon in ZONAS_AGRO:
    for k in range(R.randint(6, 9)):
        la, lo = jit(lat, lon, 9)
        cult, col = R.choice(CULT)
        ha = round(R.uniform(2, 75), 1)
        ndvi = round(max(.12, min(.92, R.gauss(.62, .17))), 2)
        decl = cult if R.random() > .12 else R.choice(CULT)[0]
        parc.append({'id': 'P%04d' % pid, 'zona': zn, 'lat': la, 'lon': lo, 'ha': ha, 'cultivo': cult, 'declarado': decl, 'color': col, 'ndvi': ndvi,
                     'estres': round(max(0, min(100, 100 - ndvi * 100 + R.gauss(0, 12))), 0), 'humedad': R.randint(9, 38), 'alerta': R.choice(['', '', '', 'Estrés hídrico', 'Posible plaga', 'Helada', 'Incongruencia PAC'])})
        pid += 1
for p in parc:
    if p['cultivo'] != p['declarado']:
        p['alerta'] = 'Incongruencia PAC'
ilic = []
for t, n_, col in [('Plantación de cannabis exterior', 14, '#f87171'), ('Invernadero no autorizado (interior)', 26, '#fb923c'), ('Pozo / captación ilegal de agua', 31, '#60a5fa'), ('Vertido agrícola / balsa', 9, '#a78bfa')]:
    for _ in range(n_):
        c = R.choice(ZONAS_AGRO)
        la, lo = jit(c[1], c[2], 14)
        ilic.append({'tipo': t, 'lat': la, 'lon': lo, 'conf': round(R.uniform(.55, .97), 2), 'color': col, 'estado': R.choice(['Nuevo', 'Remitido a SEPRONA', 'Inspeccionado', 'Descartado'])})
ndvi_sem = []
for w in range(1, 27):
    base = .30 + .42 * math.sin(math.pi * (w - 3) / 22) if w > 3 else .28
    ndvi_sem.append({'sem': 'S%02d' % w, 'cereal': round(max(.2, base + R.gauss(0, .03)), 2), 'olivar': round(.52 + R.gauss(0, .015), 2), 'maiz': round(max(.15, .15 + .7 * math.sin(math.pi * (w - 10) / 14) if 10 < w < 24 else .18), 2)})
save('agro.json', {'parcelas': parc, 'ilicitos': ilic, 'ndvi': ndvi_sem, 'cultivos': [{'c': c[0], 'color': c[1]} for c in CULT],
                   'zonas': [{'n': z[0], 'lat': z[1], 'lon': z[2]} for z in ZONAS_AGRO]})

# ---------------------------------------------------------------- vespa velutina
FOCOS = [('Galicia · Pontevedra', 42.43, -8.64, 70, 9), ('Galicia · A Coruña', 43.20, -8.40, 55, 8), ('Asturias · Gijón-Oviedo', 43.45, -5.80, 48, 7), ('Cantabria · Santander', 43.40, -3.85, 30, 6),
         ('País Vasco · Bizkaia', 43.25, -2.90, 36, 6), ('Gipuzkoa', 43.20, -2.10, 24, 5), ('Navarra · Baztan', 43.15, -1.55, 12, 5), ('Girona · Alt Empordà', 42.15, 2.95, 18, 6),
         ('Barcelona · Maresme', 41.60, 2.45, 14, 5), ('Extremadura · Cáceres', 39.50, -6.40, 10, 7), ('Baleares · Mallorca', 39.65, 2.90, 8, 4), ('Andalucía · Huelva', 37.40, -6.90, 6, 4),
         ('León · Bierzo', 42.60, -6.55, 9, 6), ('Castilla y León · Salamanca (Sierra de Francia)', 40.45, -6.00, 5, 4)]
nidos = []
nid = 1
for z, lat, lon, n_, km in FOCOS:
    for _ in range(n_ * 2):
        la, lo = jit(lat, lon, km * 1.6)
        est = R.choices(['Detectado', 'Retirada programada', 'Retirado'], [24, 22, 54])[0]
        nidos.append({'id': 'VV%04d' % nid, 'zona': z, 'lat': la, 'lon': lo, 'altura_m': round(R.uniform(3, 26), 0), 'diam_cm': R.randint(18, 70), 'arbol': R.choice(['Pino', 'Eucalipto', 'Castaño', 'Roble', 'Chopo', 'Encina', 'Fachada / cornisa']),
                      'tipo': R.choices(['Secundario', 'Primario'], [82, 18])[0], 'estado': est, 'conf': round(R.uniform(.62, .99), 2), 'colmenas_cerca': R.choice([0, 0, 1, 2, 5, 12]), 'prioridad': R.choice(['Alta', 'Media', 'Media', 'Baja'])})
        nid += 1
mes_n = [3, 6, 12, 22, 41, 78, 140, 262, 410, 355, 120, 18]
vespa = {'nidos': nidos, 'mensual': [{'mes': m, 'detectados': mes_n[i] * 6 + R.randint(-10, 20), 'retirados': int(mes_n[i] * 5.2) + R.randint(-8, 14)} for i, m in enumerate(['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'])],
         'zonas': [{'zona': f[0], 'lat': f[1], 'lon': f[2], 'detectados': f[3] * 12 + R.randint(0, 60)} for f in FOCOS],
         'anual': [{'anio': 2018 + i, 'nidos': v} for i, v in enumerate([3200, 5100, 8700, 12400, 15900, 19800, 24600, 28100])]}
save('vespa.json', vespa)

# ---------------------------------------------------------------- incendios y medio ambiente
inc = []
for n_, lat, lon, ha, est in [('Sierra de la Culebra (Zamora)', 41.85, -6.15, 420, 'Controlado'), ('Valle del Jerte (Cáceres)', 40.20, -5.90, 85, 'Activo'), ('Las Médulas (León)', 42.45, -6.77, 140, 'Activo'),
                              ('O Courel (Lugo)', 42.60, -7.10, 36, 'Estabilizado'), ('Sierra de Mijas (Málaga)', 36.60, -4.64, 22, 'Activo'), ('Ayora (Valencia)', 39.05, -1.05, 310, 'Controlado'),
                              ('Parque Natural Cazorla', 37.90, -2.95, 54, 'Activo'), ('Gata (Cáceres)', 40.25, -6.55, 12, 'Extinguido')]:
    pts = [list(jit(lat, lon, math.sqrt(ha) * .09 + 0.4)) + [round(R.uniform(310, 760), 0)] for _ in range(26)]
    inc.append({'n': n_, 'lat': lat, 'lon': lon, 'ha': ha, 'estado': est, 'focos': pts, 'viento': R.randint(6, 44), 'dir': R.choice(['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO']), 'medios': R.randint(2, 18)})
riesgo = [{'prov': c[0], 'lat': c[1], 'lon': c[2], 'idx': R.randint(8, 96)} for c in CAP]
amb = []
for t, n_, col in [('Vertedero ilegal', 40, '#fb923c'), ('Vertido en cauce', 16, '#60a5fa'), ('Ocupación del dominio público marítimo', 22, '#a78bfa'), ('Furtivismo / pesca ilegal', 14, '#f87171'), ('Extracción ilegal de áridos', 11, '#d9b44a')]:
    for _ in range(n_):
        c = R.choice(CAP)
        la, lo = jit(c[1], c[2], 55)
        amb.append({'tipo': t, 'lat': la, 'lon': lo, 'color': col, 'conf': round(R.uniform(.55, .97), 2), 'est': R.choice(['Nuevo', 'Remitido', 'Inspeccionado'])})
save('incendios.json', {'incendios': inc, 'riesgo': riesgo, 'ambiente': amb,
                        'ha_anual': [{'anio': 2015 + i, 'ha': v} for i, v in enumerate([102000, 178000, 178000, 94000, 84000, 85000, 130000, 306000, 80000, 120000, 400000])]})

# ---------------------------------------------------------------- infraestructuras críticas
infra = []
tipos = [('Línea de alta tensión', 'Termografía de aisladores y vanos', ['Punto caliente en aislador', 'Árbol invadiendo calle de seguridad', 'Nido en torre', 'Corrosión en herraje']),
         ('Presa / embalse', 'Fotogrametría de coronación y taludes', ['Grieta en paramento', 'Deformación en talud', 'Filtración visible', 'Vegetación en aliviadero']),
         ('Puente / viaducto', 'Inspección de pilas y tableros', ['Fisura en tablero', 'Corrosión en apoyos', 'Socavación en pila', 'Desconchado de hormigón']),
         ('Parque eólico', 'Inspección de palas', ['Delaminación de pala', 'Impacto de rayo', 'Erosión en borde de ataque', 'Pala sin defectos']),
         ('Parque solar', 'Termografía de paneles', ['Cadena con punto caliente', 'Panel roto', 'Suciedad / sombreado', 'Sin defectos']),
         ('Gasoducto / oleoducto', 'Vigilancia de traza y fugas', ['Obra no autorizada en la traza', 'Fuga de metano (óptico de gas)', 'Erosión sobre tubería', 'Sin incidencias']),
         ('Vía férrea', 'Inspección de talud y catenaria', ['Desprendimiento en talud', 'Elemento extraño en catenaria', 'Vegetación en gálibo', 'Sin incidencias'])]
for t, desc, hall in tipos:
    for k in range(R.randint(9, 14)):
        c = R.choice(CAP)
        la, lo = jit(c[1], c[2], 70)
        h = R.choice(hall)
        sev = 'OK' if 'Sin' in h else R.choices(['Leve', 'Moderada', 'Crítica'], [50, 36, 14])[0]
        infra.append({'tipo': t, 'activo': '%s · %s-%02d' % (t.split(' ')[0], c[0][:3].upper(), R.randint(1, 99)), 'lat': la, 'lon': lo, 'hallazgo': h, 'sev': sev, 'insp_dias': R.randint(1, 410), 'metodo': desc,
                      'img': R.randint(120, 1800)})
save('infra.json', {'activos': infra})

# ---------------------------------------------------------------- movilidad: trenes
LIN = [('AVE Madrid–Barcelona', 'AVE', ['Madrid', 'Guadalajara', 'Zaragoza', 'Lleida', 'Tarragona', 'Barcelona']),
       ('AVE Madrid–Sevilla', 'AVE', ['Madrid', 'Ciudad Real', 'Córdoba', 'Sevilla']),
       ('AVE Madrid–Valencia', 'AVE', ['Madrid', 'Cuenca', 'Valencia']),
       ('AVE Madrid–Málaga', 'AVE', ['Madrid', 'Córdoba', 'Málaga']),
       ('AVE Madrid–Galicia', 'AVE', ['Madrid', 'Ávila', 'Zamora', 'Ourense', 'Pontevedra', 'A Coruña']),
       ('Alvia Madrid–Asturias', 'Alvia', ['Madrid', 'Segovia', 'Valladolid', 'León', 'Oviedo']),
       ('Alvia Madrid–Santander', 'Alvia', ['Madrid', 'Valladolid', 'Burgos', 'Santander']),
       ('Intercity Madrid–Badajoz', 'Intercity', ['Madrid', 'Toledo', 'Cáceres', 'Badajoz']),
       ('Mediterráneo Barcelona–Alicante', 'Euromed', ['Barcelona', 'Tarragona', 'Castellón', 'Valencia', 'Alicante']),
       ('Cercanías Madrid C-5', 'Cercanías', ['Madrid', 'Toledo']),
       ('Cercanías Barcelona R2', 'Cercanías', ['Barcelona', 'Girona']),
       ('Cercanías Sevilla C-1', 'Cercanías', ['Sevilla', 'Cádiz'])]


def punto(estaciones, t):
    pts = [(CAPD[e][1], CAPD[e][2]) for e in estaciones]
    seg = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    d = t * sum(seg)
    for i, s in enumerate(seg):
        if d <= s:
            f = d / s
            return pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f, pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
        d -= s
    return pts[-1][0], pts[-1][1], 0, 0


trenes = []
for ln, tipo, est in LIN:
    for k in range(R.randint(2, 4)):
        t = R.uniform(.03, .97)
        la, lo, dl, dn_ = punto(est, t)
        ret = R.choices([0, 0, 0, 2, 5, 9, 18, 36], [40, 20, 10, 10, 8, 6, 4, 2])[0]
        trenes.append({'id': ('%s %d' % (tipo, R.randint(2000, 9999))), 'linea': ln, 'tipo': tipo, 'lineaid': LIN.index((ln, tipo, est)), 't': round(t, 3), 'sentido': R.choice([1, -1]),
                       'lat': round(la, 4), 'lon': round(lo, 4), 'vel': R.randint(88, 296) if tipo in ('AVE', 'Euromed') else R.randint(60, 160) if tipo != 'Cercanías' else R.randint(30, 110),
                       'retraso_min': ret, 'ocupacion': R.randint(22, 98), 'origen': est[0], 'destino': est[-1], 'incidencia': R.choice(['', '', '', '', 'Incidencia en catenaria', 'Obras en vía', 'Persona en la vía (alerta)']) if ret > 5 else ''})
tray = [{'n': l[0], 'tipo': l[1], 'pts': [[CAPD[e][1], CAPD[e][2]] for e in l[2]]} for l in LIN]
cong = []
for c in R.sample(CAP, 22):
    cong.append({'lugar': 'A/N · acceso a ' + c[0], 'lat': jit(c[1], c[2], 6)[0], 'lon': jit(c[1], c[2], 6)[1], 'km_retencion': round(R.uniform(.5, 14), 1), 'causa': R.choice(['Accidente', 'Obras', 'Intensidad alta', 'Meteorología', 'Vehículo averiado'])})
save('movilidad.json', {'trenes': trenes, 'lineas': tray, 'trafico': cong,
                        'puntualidad': [{'tipo': t, 'pct': p} for t, p in [('AVE', 93.1), ('Alvia', 89.4), ('Intercity', 86.0), ('Euromed', 88.5), ('Cercanías', 94.2)]]})

# ---------------------------------------------------------------- eventos y multitudes
ev = []
for n, lat, lon, aforo, tipo in [('Estadio Santiago Bernabéu', 40.4531, -3.6883, 78000, 'Fútbol'), ('Estadio Cívitas Metropolitano', 40.4361, -3.5995, 68000, 'Fútbol'), ('Camp Nou (Spotify)', 41.3809, 2.1228, 99000, 'Fútbol'),
                                 ('Feria de Abril (Sevilla)', 37.3720, -5.9780, 180000, 'Feria'), ('Manifestación · Paseo de la Castellana', 40.4480, -3.6925, 45000, 'Manifestación'),
                                 ('Concierto · Mad Cool', 40.3300, -3.7400, 70000, 'Concierto'), ('Mercado navideño · Plaza Mayor', 40.4155, -3.7074, 22000, 'Mercado'),
                                 ('Romería del Rocío', 37.1300, -6.4900, 120000, 'Romería'), ('Procesión · Valladolid', 41.6520, -4.7286, 60000, 'Religioso'), ('Mobile World Congress', 41.3540, 2.1270, 100000, 'Congreso')]:
    est = int(aforo * R.uniform(.55, 1.08))
    ev.append({'n': n, 'lat': lat, 'lon': lon, 'aforo': aforo, 'estimado': est, 'tipo': tipo, 'densidad': round(R.uniform(1.4, 5.6), 1), 'dron': R.choice([0, 1, 2, 3, 4]), 'riesgo': 'Alto' if est > aforo else R.choice(['Bajo', 'Medio'])})
save('eventos.json', {'eventos': ev, 'flujo': [{'h': '%02d:00' % h, 'v': int(max(0, 1000 * math.exp(-((h - 21) ** 2) / 12) + 300 * math.exp(-((h - 13) ** 2) / 10) + R.gauss(0, 50)))} for h in range(8, 25)]})

# ---------------------------------------------------------------- seguimiento de incendios (ficticio)
def elipse(lat, lon, a_km, b_km, brg, desp_km, n=40):
    """Perímetro elíptico que crece a sotavento. brg = rumbo hacia el que avanza el fuego (grados desde el norte)."""
    r = math.radians(brg)
    ue, un = math.sin(r), math.cos(r)      # eje mayor
    ve, vn = math.cos(r), -math.sin(r)     # eje menor
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        u, v = desp_km + a_km * math.cos(t), b_km * math.sin(t)
        e, nn = u * ue + v * ve, u * un + v * vn
        pts.append([round(lat + nn / 111.0, 5), round(lon + e / (111.0 * math.cos(math.radians(lat))), 5)])
    return pts


def desplaza(lat, lon, brg, km):
    r = math.radians(brg)
    return round(lat + km * math.cos(r) / 111.0, 5), round(lon + km * math.sin(r) / (111.0 * math.cos(math.radians(lat))), 5)


INC = [('Valle del Jerte (Cáceres)', 40.20, -5.90, 85, 14, 'Activo', 245, 28, 'Quema agrícola fuera de control'), ('Las Médulas (León)', 42.45, -6.77, 140, 10, 'Activo', 300, 31, 'Rayo (tormenta seca)'),
       ('Sierra de Mijas (Málaga)', 36.60, -4.64, 22, 6, 'Activo', 80, 19, 'Causa en investigación'), ('Parque Natural Cazorla (Jaén)', 37.90, -2.95, 54, 9, 'Activo', 210, 24, 'Negligencia (colilla)'),
       ('Ayora (Valencia)', 39.05, -1.05, 310, 36, 'Controlado', 270, 12, 'Línea eléctrica')]
DRONES = ['Mapeo de perímetro', 'Puntos calientes', 'Vigilancia nocturna', 'Relé de comunicaciones', 'Evaluación de daños']
RUM = ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO']
seg = []
for k, (nom, la, lo, ha, dur, est, viento_de, vel, causa) in enumerate(INC):
    brg = (viento_de + 180) % 360
    km2 = ha / 100.0
    a_f = math.sqrt(km2 / (math.pi * .42))
    per = []
    for f in [.12, .28, .5, .75, 1.0]:
        a = a_f * (f ** .62)
        b = a * .42
        area = math.pi * a * b * 100
        per.append({'h': round(dur * f, 1), 'ha': round(area, 1), 'km': round(2 * math.pi * math.sqrt((a * a + b * b) / 2), 2), 'pts': elipse(la, lo, a, b, brg, a * .55)})
    ff = (dur + 6) / dur
    af = a_f * (ff ** .62)
    prev = {'h': dur + 6, 'ha': round(math.pi * af * af * .42 * 100, 1), 'pts': elipse(la, lo, af, af * .42, brg, af * .55)}
    cab = desplaza(la, lo, brg, a_f * 1.55)
    hot = []
    base = per[-1]['pts']
    for _ in range(38):
        p = R.choice(base)
        hot.append({'lat': round(p[0] + R.uniform(-.0012, .0012), 5), 'lon': round(p[1] + R.uniform(-.0015, .0015), 5), 'k': R.randint(380, 980), 'fuente': R.choice(['Dron térmico', 'Dron térmico', 'Satélite VIIRS', 'Patrulla terrestre'])})
    pobl = []
    nombres = [('Aldea de ' + nom.split(' ')[0] + ' Alto', R.uniform(1.2, 3)), ('Urbanización Los Pinos', R.uniform(2.5, 5)), ('Casco urbano', R.uniform(5, 9)), ('Camping y área recreativa', R.uniform(.8, 2))]
    for nm, dk in nombres[:R.choice([3, 4])]:
        pa, po = desplaza(la, lo, brg + R.uniform(-30, 30), dk + a_f)
        ros = R.uniform(8, 40)
        pobl.append({'n': nm, 'lat': pa, 'lon': po, 'km': round(dk, 1), 'hab': R.choice([40, 120, 380, 900, 2400, 5600]), 'llegada_h': round(dk * 1000 / ros / 60, 1) if est == 'Activo' else None,
                     'estado': R.choice(['Evacuada', 'Confinamiento', 'En vigilancia', 'En vigilancia']) if est == 'Activo' else 'Sin riesgo'})
    frentes = [{'n': 'Cabeza (' + RUM[int(((brg + 22.5) % 360) // 45)] + ')', 'lat': cab[0], 'lon': cab[1], 'ros': round(R.uniform(14, 48) if est == 'Activo' else R.uniform(0, 4), 1), 'llama': round(R.uniform(2, 9), 1), 'estado': 'Activo' if est == 'Activo' else 'Controlado'}]
    for nm, ang in [('Flanco izquierdo', -90), ('Flanco derecho', 90), ('Retaguardia', 180)]:
        q = desplaza(la, lo, brg + ang, a_f * .5)
        frentes.append({'n': nm, 'lat': q[0], 'lon': q[1], 'ros': round(R.uniform(2, 14), 1) if est == 'Activo' else 0, 'llama': round(R.uniform(.5, 3), 1), 'estado': R.choice(['Activo', 'Estabilizado', 'Controlado']) if est == 'Activo' else 'Controlado'})
    medios = [['Brigadas forestales', R.randint(3, 12)], ['Helicópteros', R.randint(1, 5)], ['Hidroaviones', R.randint(0, 3)], ['Autobombas', R.randint(4, 16)], ['Agentes medioambientales', R.randint(4, 14)], ['Drones Argos', R.randint(2, 5)]]
    dr = []
    for j in range(medios[5][1]):
        q = desplaza(la, lo, R.uniform(0, 360), R.uniform(.3, 1.8) + a_f * .5)
        dr.append({'id': 'ARG-%03d' % R.randint(11, 46), 'tarea': DRONES[j % 5], 'lat': q[0], 'lon': q[1], 'bateria': R.randint(18, 95)})
    cont = [8, 15, 28, 44, 62] if est == 'Activo' else [20, 45, 75, 92, 100]
    serie = []
    for i, p in enumerate(per):
        serie.append({'h': p['h'], 'ha': p['ha'], 'ros': round(max(0, R.gauss(24, 9)) * (1.2 - i * .2), 1) if est == 'Activo' else max(0, 14 - i * 4), 'cont': cont[i] + (R.randint(-3, 3) if i < 4 else 0)})
    ev = [['T+0 h', 'Aviso al 112 por columna de humo'], ['T+%.1f h' % (dur * .12), 'Primer dron en el aire: mapeo del perímetro'], ['T+%.1f h' % (dur * .28), 'Salto de viento: el frente de cabeza acelera'],
          ['T+%.1f h' % (dur * .5), 'Confinamiento de ' + pobl[0]['n']], ['T+%.1f h' % (dur * .75), 'Vigilancia nocturna con térmica: puntos calientes en flanco'], ['Ahora', 'Contención al %d %%' % cont[-1]]]
    seg.append({'id': 'INC-2611-%02d' % (k + 1), 'n': nom, 'estado': est, 'lat': la, 'lon': lo, 'causa': causa, 'dur_h': dur, 'viento_de': viento_de, 'viento_kmh': vel, 'humedad': R.randint(11, 38), 'temp': R.randint(18, 36),
                'perimetros': per, 'prevision': prev, 'calientes': hot, 'poblaciones': pobl, 'frentes': frentes, 'medios': medios, 'drones': dr, 'serie': serie, 'eventos': ev, 'ha': ha,
                'nivel': 2 if est == 'Activo' and ha > 100 else 1 if est == 'Activo' else 0})
save('seguimiento_incendios.json', {'incendios': seg})

# ---------------------------------------------------------------- fauna protegida (ficticio)
SPP = [
    ('lince', 'Lince ibérico', 'Lynx pardinus', 'Vulnerable', '#f5b942', 2150, 7, 'Cubil', 300, 'LX', [('Sierra Morena (Andújar-Cardeña)', 38.20, -4.10, 45), ('Doñana-Aljarafe', 37.20, -6.40, 30), ('Montes de Toledo', 39.40, -4.50, 35), ('Valle del Guadiana', 38.60, -7.00, 30), ('Valle del Matachel', 38.40, -6.20, 25)],
     ['Atropello', 'Lazo o trampa ilegal', 'Veneno', 'Enfermedad (leucemia felina)']),
    ('lobo', 'Lobo ibérico', 'Canis lupus signatus', 'Protegida', '#a78bfa', 2000, 2, 'Madriguera', 500, 'LP', [('Sierra de la Culebra', 41.85, -6.20, 45), ('Montaña cantábrica (León-Asturias)', 43.00, -5.70, 45), ('Galicia oriental', 42.60, -7.40, 45), ('Sierra de la Demanda', 42.20, -3.00, 30), ('Alto Sil', 42.70, -6.60, 25), ('Sierra Morena oriental', 38.30, -3.50, 25)],
     ['Veneno', 'Caza ilegal', 'Atropello', 'Conflicto con ganadería']),
    ('oso', 'Oso pardo cantábrico', 'Ursus arctos', 'En peligro', '#fb923c', 370, 4, 'Osera', 500, 'OS', [('Somiedo-Narcea', 43.05, -6.25, 30), ('Fuentes Carrionas', 42.95, -4.60, 25), ('Picos de Europa', 43.20, -4.85, 25), ('Alto Sil', 42.85, -6.30, 25)],
     ['Furtivismo', 'Molestias por actividad humana', 'Atropello o colisión con tren', 'Veneno']),
    ('quebrantahuesos', 'Quebrantahuesos', 'Gypaetus barbatus', 'En peligro', '#34d399', 300, 5, 'Nido', 800, 'QH', [('Pirineo aragonés (Ordesa)', 42.65, -0.05, 35), ('Picos de Europa', 43.20, -4.90, 25), ('Sierra de Cazorla', 37.95, -2.90, 25)],
     ['Electrocución en tendido', 'Veneno', 'Colisión con aerogenerador', 'Molestias en el nido']),
    ('aguila', 'Águila imperial ibérica', 'Aquila adalberti', 'En peligro', '#60a5fa', 1500, 3, 'Nido', 800, 'AI', [('Monfragüe', 39.85, -6.05, 30), ('Doñana', 37.05, -6.45, 25), ('Sierra de Guadarrama', 40.85, -4.05, 25), ('Montes de Toledo', 39.45, -4.60, 30)],
     ['Electrocución en tendido', 'Veneno', 'Disparo ilegal', 'Colisión con aerogenerador']),
    ('urogallo', 'Urogallo cantábrico', 'Tetrao urogallus cantabricus', 'En peligro crítico', '#f87171', 190, -12, 'Cantadero', 600, 'UC', [('Cordillera cantábrica occidental', 43.05, -6.15, 25), ('Montaña de Riaño', 43.00, -5.00, 20)],
     ['Pérdida de hábitat', 'Molestias humanas', 'Depredación', 'Incendio en su hábitat'])]
FU = {'especies': [], 'individuos': [], 'avistamientos': [], 'refugios': [], 'amenazas': [], 'zonas': []}
FUENTES = ['Dron térmico', 'Dron térmico', 'Cámara trampa', 'Collar GPS', 'Observador']
for (sid, nom, cien, estado, col, pob, tend, tref, excl, pre, zonas, amen) in SPP:
    serie = []
    v = pob / ((1 + tend / 100.0) ** 11)
    for a in range(2015, 2027):
        serie.append({'anio': a, 'n': int(v)})
        v *= 1 + tend / 100.0 + R.uniform(-.015, .015)
    FU['especies'].append({'id': sid, 'n': nom, 'cientifico': cien, 'estado': estado, 'color': col, 'poblacion': pob, 'tendencia': tend, 'serie': serie, 'refugio': tref})
    for z in zonas:
        FU['zonas'].append({'sp': sid, 'n': z[0], 'lat': z[1], 'lon': z[2], 'r_km': z[3]})
    ave = sid in ('quebrantahuesos', 'aguila')
    for i in range(R.randint(6, 8)):
        z = R.choice(zonas)
        la, lo = jit(z[1], z[2], z[3] * .6)
        tr = [[la, lo]]
        for _ in range(34):
            tr.append(list(jit(tr[-1][0], tr[-1][1], R.uniform(2, 9) if ave else R.uniform(.4, 2.6))))
        est_i = R.choices(['Normal', 'Desplazamiento anómalo', 'Sin señal 48 h', 'Inmóvil (posible mortalidad)'], [80, 9, 7, 4])[0]
        FU['individuos'].append({'id': '%s-%03d' % (pre, R.randint(1, 240)), 'sp': sid, 'sexo': R.choice(['M', 'H']), 'edad': R.randint(1, 12), 'zona': z[0], 'bateria': R.randint(9, 100),
                                 'km_dia': round(R.uniform(4, 60) if ave else R.uniform(.4, 6.5), 1), 'actividad': R.randint(5, 90), 'estado': est_i, 'lat': tr[-1][0], 'lon': tr[-1][1], 'track': tr})
    for i in range(R.randint(22, 30)):
        z = R.choice(zonas)
        la, lo = jit(z[1], z[2], z[3] * .9)
        FU['avistamientos'].append({'sp': sid, 'lat': la, 'lon': lo, 'fuente': R.choice(FUENTES), 'dia': R.randint(1, 30), 'n': R.choice([1, 1, 1, 2, 3, 5]) if sid == 'lobo' else R.choice([1, 1, 2])})
    for i in range(R.randint(6, 9)):
        z = R.choice(zonas)
        la, lo = jit(z[1], z[2], z[3] * .7)
        FU['refugios'].append({'sp': sid, 'tipo': tref, 'lat': la, 'lon': lo, 'activo': R.random() > .35, 'excl_m': excl, 'seguimiento': R.choice(['Cámara trampa', 'Sobrevuelo mensual', 'Observador'])})
    for i in range(R.randint(8, 12)):
        z = R.choice(zonas)
        la, lo = jit(z[1], z[2], z[3] * 1.1)
        FU['amenazas'].append({'sp': sid, 'tipo': R.choice(amen), 'lat': la, 'lon': lo, 'dia': R.randint(1, 30), 'estado': R.choices(['Nueva', 'Verificada', 'Remitida a SEPRONA'], [40, 35, 25])[0]})
save('fauna.json', FU)

print('OK', os.listdir(OUT))
