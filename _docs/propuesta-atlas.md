# Propuesta: Atlas España, la dimensión territorial del Observatorio

> **Estado (16-12-2026): fase 1 implementada, sin commit.** `/atlas/` (explorador), 62 fichas en `/atlas/<slug>/` y `/atlas/comparar/`.
> Se regenera con `python scripts/atlas/build_atlas.py` (diario, en `.github/workflows/atalaya.yml`). La geometría y la superficie,
> con `python scripts/atlas/build_geo_atlas.py` (anual). Decisiones del usuario: nombre «Atlas España», el mapa abre en densidad
> y las fichas municipales de la fase 3 serán solo para municipios de 20.000 habitantes o más (432).
>
> **Cambios sobre el plan al implementarlo:**
> - El área sigue llamándose **Territorio** (con «Atlas España» el hub se titularía «Atlas España en España…»); vuelve al menú y Atlas es su primer panel.
> - El mapa es SVG propio, sin Leaflet: los trazados se proyectan en el script (`atlas/data/geo.json`, 0,8 MB; 0,3 MB comprimido). Canarias, en recuadro.
> - La superficie se calcula (área esférica) sobre los límites oficiales sin simplificar: suma 505.473 km² (oficial: 505.990).
> - Las 7 comunidades uniprovinciales y Ceuta y Melilla tienen una sola ficha, con la URL de la comunidad.
> (La carpeta `_docs/` empieza por guion bajo, así que Jekyll no la publica.)

---

## 1. Qué es y qué no es

Atlas responde a una pregunta: **¿dónde pasa y cómo se compara?** Para cualquier comunidad, provincia o municipio enseña sus datos, su posición frente a los territorios de su mismo nivel y su diferencia con la media de España.

- **No es un proyecto nuevo con fuentes propias.** Es la evolución del área **Territorio** (`_data/areas.yml`), que hoy está fuera del menú y solo cubre Castilla y León.
- **No duplica datos.** Lee lo que ya generan los scripts de Atalaya (y, más adelante, los de Brújula y los paneles de CyL) y lo presenta por territorio.
- **Cada dato lleva su nivel.** El PIB no existe por municipio. Si un indicador solo llega a comunidad o provincia, la ficha lo dice ("dato provincial") y no lo repite en las fichas de niveles inferiores como si fuera propio.

Reparto con los otros dos grandes proyectos:

| Proyecto | Pregunta | Ámbito |
|---|---|---|
| Atalaya | ¿Quién gobierna y qué decide? | Política y transparencia |
| Brújula (con MacroData) | ¿Cómo evoluciona España? | Economía e indicadores |
| **Atlas** | **¿Dónde pasa y cómo se compara?** | **Territorio y sociedad** |

---

## 2. Qué ya existe

Todo está indexado por **códigos INE** (comunidad, provincia de 2 dígitos y municipio de 5), que es la clave común de Atlas.

| Dato | Fichero | Nivel | Script | Frecuencia |
|---|---|---|---|---|
| Límites de provincias | `atalaya/data/provincias.geojson` (172 KB) | Provincia | `build_geo.py` | Estable |
| Límites de municipios | `atalaya/data/prov/NN.geojson` (52 ficheros, 8,1 MB en total) | Municipio | `build_geo.py` | Estable |
| Nombres y códigos | `atalaya/data/indice.json` | Provincia y municipio | `build_geo.py` | Estable |
| Población 2011, 2015, 2019, 2023 y 2025 | `atalaya/data/padron.json` (8.136 municipios) | Municipio | `build_padron.py` | Anual |
| Edad media, % menores de 18, % mayores de 65, renta por persona (2024) | `atalaya/data/demografia.json` (8.134 municipios, con medias provinciales y de España) | Municipio | `build_demografia.py` | Anual |
| Resultados electorales (Congreso 2023 y 2026, municipales 2023, cabildos) | `atalaya/data/resultados/` (8.131 municipios) | Municipio | `build_resultados.py` y los del 29N | Por elección |
| Gobierno y representantes por provincia | `atalaya/data/politicos_prov.json` | Provincia y comunidad | `build_politicos_prov.py` | Diaria |
| Fichas electorales por provincia | `atalaya/fichas/<provincia>/` | Provincia | `build_fichas.py` | Diaria |

Otros recursos que se reutilizan:
- **Leaflet y Chart.js** ya están en `atalaya/assets/vendor/` y `brujula/assets/vendor/`. No hace falta ninguna librería nueva.
- **Maqueta de territorios** en `/brujula/territorios/`, con datos de muestra. Su diseño sirve de referencia para la fase 2.

### Qué falta para la fase 1

1. **Superficie por municipio**, necesaria para la densidad. Viene del Nomenclátor Geográfico de Municipios del IGN (CC-BY 4.0), que trae la superficie oficial. Si no se puede descargar de forma automática, se calcula a partir de la geometría **sin simplificar**: la simplificada introduce error en los municipios pequeños.
2. **Tabla provincia → comunidad.** Es una tabla fija con los 52 códigos.
3. **Límites de comunidades.** Se obtienen uniendo las provincias en el script o se descargan de `georef-spain-comunidad-autonoma`, el mismo origen que usa `build_geo.py`.
4. **Una capa municipal de toda España ligera.** Los 8,1 MB actuales son demasiado para un mapa nacional. Hay que generar una versión con más simplificación (objetivo: menos de 2 MB, comprimida bastante menos). Sin ella no se puede hacer un mapa como el de densidad de población.

---

## 3. Fase 1: qué se construye

### 3.1 Explorador de mapas · `/atlas/`

- Mapa coroplético con Leaflet y Canarias en un recuadro.
- **Selector de nivel:** comunidades, provincias o municipios.
- **Selector de indicador** (solo indicadores reales):
  - Población (padrón 2025)
  - Densidad (hab./km²), con escala logarítmica por tramos, como en el mapa de referencia
  - Variación de población 2015-2025 (%)
  - Edad media y % de mayores de 65
  - Renta media por persona
  - Partido más votado en el 29N
- **Ranking lateral** sincronizado con el mapa: arriba los primeros, abajo los últimos y la posición del territorio seleccionado.
- Al pasar el ratón: nombre, valor, posición y diferencia con España. Al hacer clic: ir a la ficha.
- **Accesibilidad:** cada vista del mapa tiene una tabla equivalente (la del ranking) y la paleta funciona en escala de grises.

### 3.2 Fichas territoriales estáticas

Son HTML estático, rastreable e indexable, igual que las fichas de Atalaya.

**URLs (planas, sin duplicados):**
- `/atlas/<slug>/` para las 10 comunidades con varias provincias y para las 52 provincias y ciudades autónomas. Las 7 comunidades de una sola provincia (Asturias, Baleares, Cantabria, La Rioja, Madrid, Murcia y Navarra) tienen **una sola ficha**. **Total: 62 páginas.**
- Los municipios se dejan para la fase 3 (ver el apartado 5).

**Contenido de cada ficha:**
1. **Cifras principales:** población, densidad, variación, edad media y renta. Cada una con su posición ("12.ª de 52 provincias") y su diferencia con España.
2. **Evolución de la población** de 2011 a 2025, en un gráfico pequeño.
3. **Por dentro:**
   - En una comunidad: tabla de sus provincias.
   - En una provincia: los 10 municipios más poblados, los que más crecen y los que más pierden, y un mapa municipal de esa provincia (usa `prov/NN.geojson`, que ya existe).
4. **Cómo vota:** resultado del 29N y del 2023 por partido, con enlace a la ficha electoral de Atalaya.
5. **Quién gobierna:** presidente de la comunidad, presidente de la diputación y alcalde de la capital, sacados de `politicos_prov.json`.
6. **Más sobre este territorio:** enlaces a los paneles que lo cubren. En Castilla y León: Panel económico, ¿Quién gobierna CyL?, Radar de empleo y Ayudas. En Salamanca, además: BOCyL en Salamanca y OpenSalamanca.
7. **Preguntas frecuentes** generadas a partir de los datos, con marcado `FAQPage`, como en el resto de paneles. Ejemplos: "¿Cuántos habitantes tiene X?" o "¿Cuál es la renta media en X?".
8. **Fuentes y fecha de cada dato**, cada uno con su nivel.

**Convivencia con las fichas de Atalaya:** responden a intenciones distintas. La de Atalaya es un pronóstico electoral ("¿quién ganará en Salamanca?") y la de Atlas un perfil del territorio ("¿cómo es Salamanca?"). Se mantienen las dos, con títulos claramente distintos y enlazadas entre sí. No hay canibalización si los títulos y los H1 no se solapan.

### 3.3 Comparador · `/atlas/comparar/`

- Se eligen dos territorios del mismo nivel (por ejemplo `?a=37&b=47`) y se ven los indicadores lado a lado, con la diferencia y la media de España.
- Funciona en el navegador, sin generar páginas: no se indexa (`noindex`), para no crear miles de combinaciones.

### 3.4 Integración en el Observatorio

- En `_data/areas.yml`, el área `territorio` pasa a llamarse **Atlas** y entra en el menú (`menu: true` o quitar la línea). **Se mantiene el slug `territorio`** para no romper la URL del hub.
- Atlas va como primer panel del área. Los paneles de Castilla y León se quedan debajo.
- Se actualiza la descripción del área: "Comunidades, provincias y municipios de España comparados con datos oficiales".
- Después: `python scripts/observatorio/build.py`.
- El enlace a la maqueta de `/brujula/territorios/` sigue sin aparecer (regla de `areas.yml`).

---

## 4. Arquitectura

```
scripts/atlas/
  build_superficie.py   # IGN → atlas/data/superficie.json  {"mun": {"37274": 39.34, ...}}  (anual)
  build_geo_atlas.py    # capa municipal nacional simplificada + límites de comunidades
  build_atlas.py        # lee atalaya/data/* y atlas/data/superficie.json →
                        #   atlas/data/territorios.json  (comunidades y provincias, compacto)
                        #   atlas/data/mun.json          (indicadores municipales, compacto)
                        #   atlas/<slug>/index.html      (62 fichas estáticas)
                        #   atlas/sitemap.xml
atlas/
  index.html            # explorador
  comparar/index.html
  assets/atlas.js, atlas.css   # Leaflet y Chart.js desde atalaya/assets/vendor
```

**Reglas:**
- `build_atlas.py` **no descarga nada**: solo transforma lo que ya está en el repositorio. Así no tiene dependencias de red y se puede ejecutar a diario sin coste.
- Las medias de comunidad y provincia se **ponderan por población**, con el mismo criterio que `build_demografia.py`.
- Cada indicador del JSON lleva `fuente`, `anio` y `nivel`. La interfaz no muestra ningún dato que no los tenga.
- Si falta un dato (municipios nuevos, fusiones o un `null` en el padrón), se muestra "sin dato". Nunca se interpola.
- **Nada se borra** (regla de Atalaya). Al actualizar el padrón o la renta, el año anterior se conserva en el JSON.
- Los títulos y descripciones no llevan ": " si algún día pasan a front matter YAML.

**Actualización:**
- Añadir `python3 scripts/atlas/build_atlas.py` a `.github/workflows/atalaya.yml`, justo después de `build_fichas.py`, para recoger los cambios de representantes y resultados.
- `build_superficie.py` y `build_geo_atlas.py` se ejecutan a mano una vez al año, igual que `build_padron.py` y `build_demografia.py`.

---

## 5. Fases siguientes (resumen)

**Fase 2: economía por comunidad.**
- Indicadores: PIB, PIB per cápita, crecimiento anual y medio (Contabilidad Regional del INE), paro EPA, afiliación y paro registrado.
- Con estos datos se puede reproducir el gráfico de crecimiento por comunidad y PIB per cápita con fuentes oficiales.
- Los datos se generan una vez y los leen Atlas y Brújula. Con ellos, `/brujula/territorios/` deja de ser maqueta.

**Fase 3: municipios y paneles conectados.**
- Fichas municipales en `/atlas/<provincia>/<municipio>/`, **solo para municipios de 20.000 habitantes o más (432)**. Por debajo de ese umbral hay pocos datos únicos y las páginas serían pobres. Los menores siguen en el mapa y en las tablas de su provincia, sin ficha propia.
- Los paneles de CyL (Panel económico y Radar de empleo) publican su detalle provincial con códigos INE para que Atlas lo lea directamente.

**Descartado por ahora:**
- **Ayudas por lugar de residencia:** solo hay catálogo de Castilla y León y Salamanca, y ampliarlo a 17 comunidades es un proyecto aparte.
- **Integración con el simulador de hipotecas.**
- **Etiquetado automático de noticias por territorio:** genera demasiado ruido.

---

## 6. Criterios para dar la fase 1 por terminada

- [ ] `/atlas/` carga el mapa nacional de municipios en menos de 3 s con una conexión normal, y con los tres niveles operativos.
- [ ] Hay 62 fichas generadas, sin enlaces rotos y con su marcado `FAQPage` validado.
- [ ] Los totales cuadran: la suma del padrón municipal de cada provincia coincide con el dato provincial del INE.
- [ ] Cada cifra muestra su fuente, año y nivel.
- [ ] El área Atlas aparece en el menú y en la home tras `scripts/observatorio/build.py`.
- [ ] `build_atlas.py` está en el workflow diario y no falla si falta un fichero de entrada: avisa y conserva la versión anterior.

---

## 7. Decisiones (16-12-2026)

1. **Nombre visible:** "Atlas España". URL `/atlas/`.
2. **Indicador por defecto del mapa:** densidad.
3. **Umbral de las fichas municipales en la fase 3:** 20.000 habitantes (432 fichas).
