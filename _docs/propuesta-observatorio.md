# Propuesta: emirodgar.es como Observatorio independiente de información pública

> **Estado (14-12-2026): fase 1 implementada.** 6 áreas activas: Política, Economía, Vivienda, Empleo, Territorio y Ayudas.
> Todo se genera con `python scripts/observatorio/build.py` desde `_data/areas.yml` (ver la cabecera del script).
> Cambio sobre el borrador: Brújula › Vivienda, Educación, Inmigración, Trabajadores, Energía y Economía sumergida
> usan **datos de muestra**, así que no cuentan como panel. Por eso Educación, Demografía y Digitalización también
> esperan (`estado: en-construccion`). La metodología no menciona las fuentes de Atalaya: `/atalaya/fuentes/` es de
> uso privado y no se enlaza.

Borrador de arquitectura · 14 de diciembre de 2026
(La carpeta `_docs/` empieza por guion bajo, así que Jekyll no la publica.)

---

## 1. Principios

1. **No se rompe ninguna URL.** Los proyectos y artículos se quedan donde están. Las áreas son **hubs nuevos** que los agrupan y los enlazan. En la fase 1 no hace falta ninguna redirección.
2. **Una sola fuente de verdad.** Las áreas, sus paneles y su estado se definen en `_data/areas.yml`. La home, los hubs, el menú y el sitemap leen de ahí.
3. **Las publicaciones se etiquetan, no se mueven.** Se añade un campo `area:` (uno o varios valores) en el front matter. El campo `folder:` actual se mantiene, igual que las páginas `/publicaciones-*`.
4. **Solo se publica un área si tiene contenido real**: al menos un panel con datos o tres análisis. Las maquetas de Brújula marcadas como «(maqueta)» no se enlazan desde los hubs hasta que tengan datos.
5. **Nada se borra** (ver la memoria de Atalaya). Lo que no encaja en el observatorio pasa a un **Laboratorio**.

---

## 2. Las 12 áreas: contenido y estado

Revisado el repositorio, ninguna de las 12 áreas está vacía. Las que parecían vacías (Educación, Demografía, Seguridad) tienen subsecciones de Brújula y análisis publicados que las cubren.

Leyenda: ✅ se lanza en la fase 1 · 🟡 **no se publica** hasta tener al menos un panel propio (fase 2)

**Fase 1: 9 áreas.** Política, Economía, Vivienda, Educación, Demografía, Empleo, Territorio, Ayudas y Digitalización.
**Esperan a tener panel: 3.** Gasto público, Sanidad y Seguridad. Sus análisis siguen en Publicaciones como hasta ahora. En `areas.yml` figuran como `estado: en-construccion` y no se generan ni el hub, ni la tarjeta de la home, ni la entrada del menú.

### ✅ Política · `/politica/`
- **Paneles:** Atalaya `/atalaya/` (Congreso, Senado, partidos, políticos, nombramientos, verificaciones, CIS, encuestas, programas, escenarios, fichas, Parlamento Europeo, CERA), Elecciones en España `/elecciones-espana/`, ¿A quién votar? `/a-quien-votar/`, Encuestas `/encuestas-elecciones-generales/`, Programas electorales `/programas-electorales/`, Cómo votar por correo `/como-votar-por-correo/`, ¿Quién gobierna CyL? `/quien-gobierna-cyl/`
- **Análisis:** `folder: politica` y `folder: elecciones`, más analisis-presidentes-espana, financiacion-partidos-politicos-espana, asesores-politicos, cv-politicos, cis, ley-dhondt, glosario-politico, ideologias-politicas, la-maquinaria-mediatica-del-psoe-bajo-pedro-sanchez
- **Sub-hub que se mantiene:** `/elecciones/`. Cuelga de Política y **sale del menú** (en el menú solo van las áreas).

### ✅ Economía · `/economia/`
- **Paneles:** MacroData España `/macrodata-espana/`, Brújula `/brujula/` (macro, empresas, bancos, IBEX, energía, economía sumergida, patrimonios, comparativas), IBEX 35 `/ibex35/`, Panel económico CyL `/panel-economico-cyl/`
- **Análisis:** analisis-evolucion-precio-luz-15-anos, analisis-precio-electricidad-espana, analisis-apagon-electrico, analisis-endeudamiento-hogares-espana, evolucion-poder-adquisitivo, indice-incertidumbre, analisis-turismo-espana-masificacion, analisis-autonomos, analisis-ferroviario, analisis-sector-ferroviario, macrodata-espana-primer-balance

### 🟡 Gasto público · `/gasto-publico/`
- **Paneles:** Panel económico CyL (presupuesto y subvenciones, enlazando a sus anclas)
- **No enlazar todavía:** `/brujula/presupuestos/` (maqueta)
- **Análisis:** deuda-autonomias, gasto-defensa-otan-espana, analisis-funcionarios, pensiones-smi
- **Para la fase 2:** activar Brújula › Presupuestos con datos reales (PGE + IGAE). Es la ampliación con más retorno para la credibilidad del observatorio.

### ✅ Vivienda · `/vivienda/`
- **Paneles:** Simulador de hipotecas `/simulador-hipotecas-espana/`, Brújula › Vivienda `/brujula/vivienda/`
- **Análisis:** analisis-vivienda-espana, analisis-burbuja-inmobiliaria

### 🟡 Sanidad · `/sanidad/`
- **Paneles:** ninguno oficial. FARO mide redes sociales, no datos públicos, así que se enlaza como «Del laboratorio», separado del resto.
- **Análisis:** analisis-sanidad-publica-privada, analisis-muertes-cancer, muertes-salud-mental
- **Para la fase 2:** un panel de listas de espera del SISLE y el gasto sanitario por comunidad.

### ✅ Educación · `/educacion/`
- **Paneles:** Brújula › Educación `/brujula/educacion/`
- **Análisis:** analisis-universidades, universidades-privadas-espana, educacion-stem, informe-mit-ia-educacion, impacto-moviles-jovenes, prohibir-redes-sociales-menores-16-anos
- **Ayudas relacionadas:** las becas MEC del catálogo de ayudas

### ✅ Demografía · `/demografia/`
- **Paneles:** Brújula › Inmigración `/brujula/inmigracion/`
- **Análisis:** analisis-natalidad-envejecimiento-espana, evolucion-poblacion, analisis-espana-vaciada-despoblacion

### ✅ Empleo · `/empleo/`
- **Paneles:** Radar de empleo público CyL `/radar-empleo-publico-cyl/`, Brújula › Empleo público `/brujula/funcionarios/`, › SMI y salarios `/brujula/smi/`, › Trabajadores `/brujula/trabajadores/`
- **Análisis:** analisis-smi-2026-2027, salario-minimo-espana, analisis-funcionarios, impacto-economico-mujer-mercado-laboral, trabajos-afectados-ia, 40-profesiones-en-riesgo-por-la-inteligencia-artificial

### 🟡 Seguridad · `/seguridad/`
- **Paneles:** ninguno. **Argos no va aquí**, porque es una maqueta ficticia.
- **Análisis:** analisis-ejercitos, gasto-defensa-otan-espana, servicio-militar-obligatorio, analisis-ciberataques-infraestructuras-criticas-espana, analisis-incendios-forestales, medios-anti-incendios, analisis-barranco-poyo, analisis-justicia-espana-colapso-tiempos
- **Para la fase 2:** un panel del Balance de Criminalidad de Interior (es trimestral y tiene datos por municipio).

### ✅ Territorio · `/territorio/`
- **Paneles:** Panel económico CyL, ¿Quién gobierna CyL?, BOCyL en Salamanca `/bocyl-salamanca/`, Ayudas CyL y Salamanca
- **No enlazar todavía:** `/brujula/territorios/` (maqueta)
- **Análisis:** analisis-espana-vaciada-despoblacion, deuda-autonomias, elecciones-generales-comunidades
- **Sub-hub que se mantiene:** `/castilla-y-leon/`, como primera comunidad con cobertura completa

### ✅ Ayudas · `/ayudas/`
- **Paneles:** Catálogo de ayudas sociales en España `/catalogo-ayudas-espana/`, Ayudas de CyL y Salamanca `/ayudas-castilla-leon-salamanca/`
- **No enlazar todavía:** `/brujula/ayudas/` (maqueta)

### ✅ Digitalización · `/digitalizacion/` (enfoque: digitalización e IA en lo público)
- **Paneles:** ninguno propio
- **Análisis:** guia-ia-administracion-publica, ia-en-la-administracion-publica, estrategia-adopcion-ia-administracion-publica, decalogo-gobernanza-ia-administracion-publica, modelos-abiertos-administracion-publica, ia-ayuntamientos, alia-promesa-fallida-ia-publica-espana, reglamento-europeo-ia-act, soberania-digital-europea-nube-chips, stackit-nube-europea-soberania, centros-de-datos
- El resto de los artículos de IA (54 con `folder: ia`) siguen en Publicaciones › IA y no se cuelgan aquí, para que el área no se convierta en un blog de IA.

---

## 3. Fuera del observatorio: Laboratorio · `/laboratorio/`

Siguen publicados en su URL, pero salen de la home y de las áreas:

| Proyecto | Motivo |
|---|---|
| ~~Radar Porsche `/radar-porsche/`~~ | No es información pública. **Eliminado el 17-12-2026**: la URL redirige al análisis de mejorimposible.es |
| Lo más leído en Wikipedia `/lo-mas-leido-wikipedia/` | Wikipedia en inglés, no España |
| Argos `/argos/` | Maqueta ficticia: llevará un aviso bien visible |
| FARO `/faro-monitorizacion-salud-mental/` | Datos de redes sociales, no oficiales (Sanidad lo enlaza con esa salvedad) |
| Medición de audiencias digitales `/medicion-audiencias-digitales/` | Tema de medios y marketing |

**Transversales, no son un área:** Actualidad `/actualidad/` y Línea de tiempo `/timeline/` se quedan en el menú como «Actualidad».

**Sin cambios:** `/Antigua/` (el blog SEO antiguo) y las publicaciones de IA, formación, Europa y geopolítica.

---

## 4. Mapa de URLs

### Nuevas
| URL | Qué es |
|---|---|
| `/` | Home del observatorio: titular, subtítulo, rejilla de áreas generada desde `areas.yml` y últimos paneles actualizados |
| `/politica/`, `/economia/`, `/vivienda/`, `/educacion/`, `/demografia/`, `/empleo/`, `/territorio/`, `/ayudas/`, `/digitalizacion/` | 9 hubs de área (fase 1) |
| `/gasto-publico/`, `/sanidad/`, `/seguridad/` | Hubs de la fase 2, cuando cada área tenga panel |
| `/laboratorio/` | Proyectos experimentales |
| `/metodologia/` | Fuentes, frecuencia de actualización, uso de IA, independencia y correcciones |
| `/observatorio/` | Página propia: qué es el observatorio, quién está detrás, independencia y contacto. `/sobre-mi` sigue siendo el perfil personal. |

### Se mantienen y cambian de papel
| URL | Antes | Después |
|---|---|---|
| `/datos/` | Hub temático de paneles | Índice de **todos los paneles** en una lista plana con filtro por área. Mantiene su posicionamiento. |
| `/elecciones/` | Hub en el menú | Sub-hub de Política. Sale del menú. |
| `/castilla-y-leon/` | Hub en el menú | Sub-hub de Territorio. Sale del menú. |
| `/publicaciones-*` | Listados por `folder` | Sin cambios. Siguen enlazados desde el pie de cada artículo. |

### Redirecciones
- **Fase 1: ninguna.** Ninguna URL cambia.
- **Fase 3 (opcional):** si más adelante se decide fusionar `/publicaciones-politica` y `/publicaciones-elecciones` dentro de `/politica/`, se usaría el mismo patrón de página puente que ya existe en `proyectos/faro/index.html` (canonical, meta refresh y `location.replace`), porque GitHub Pages no admite redirecciones 301 de servidor. Antes se miraría en GSC el tráfico de esas URLs. Si tienen clics, no se tocan.

---

## 5. Navegación

**Cabecera: solo las áreas fijas**
Política · Economía · Vivienda · Educación · Demografía · Empleo · Territorio · Ayudas · Digitalización · 🔍

- Se genera desde `areas.yml` con `estado: activa`. Cuando una área de la fase 2 pase a activa, entra sola en el menú.
- Elecciones, Castilla y León, Paneles, Publicaciones y Metodología salen de la cabecera.
- Nueve enlaces no caben en una sola línea en pantallas medianas. Por debajo de unos 1100 px, el menú pasa a hamburguesa (ya existe `sg-hamburger`). Hay que comprobarlo en la maqueta antes de dar por buena la cabecera.

**Pie: todo lo demás**
- **Observatorio:** Qué es (`/observatorio/`) · Metodología y fuentes · Todos los paneles (`/datos/`) · Laboratorio
- **Publicaciones:** Análisis · Inteligencia artificial · Todas (`/mapa`)
- **Autor:** Sobre mí · Fichas (ya existe, ver la memoria de Atalaya)

**Home (según la maqueta), con estos cambios:**
- La rejilla se genera desde `areas.yml` y en la fase 1 muestra **9 áreas** (3 filas de 3). Cada tarjeta indica cuántos paneles y análisis tiene.
- La lista de capacidades se queda con lo que existe: *Dashboards interactivos, Comparadores y rankings, Calculadoras ciudadanas, Informes y análisis*.
- **Se quitan** «Datos abiertos y API» y «Alertas y seguimiento» mientras no existan. Si se quiere dejar una pista, se puede poner «Descarga de datos» en los paneles que ya sirven JSON en `/data/`, siempre que de verdad sean descargables.

---

## 6. Implementación técnica

### `_data/areas.yml` (esquema)
```yaml
- slug: vivienda
  nombre: Vivienda
  icono: house            # icono que ya usa la maqueta
  estado: activa          # activa | en-construccion
  descripcion: Precios, hipotecas y acceso a la vivienda en España
  paneles:
    - titulo: Simulador de hipotecas
      url: /simulador-hipotecas-espana/
      fuente: INE, Banco de España
      actualizado_por: actualizar-simulador-hipotecas-espana   # skill que lo mantiene
    - titulo: Brújula · Vivienda
      url: /brujula/vivienda/
  laboratorio: []         # enlaces «del laboratorio» con salvedad
```

### Front matter de las publicaciones
```yaml
area: [vivienda, economia]
```
- Se añade a unos 60–70 artículos (los que aparecen en la sección 2). Los artículos de IA genérica, formación y Europa no llevan `area`.
- Hay que validar el YAML al guardar: sin «: » dentro de title y description (ver la memoria correspondiente).

### Páginas de área
- Un `.md` por área (por ejemplo `publicaciones/hub-vivienda.md`, con `permalink: /vivienda/`, `layout: default` y `area: vivienda`), siguiendo el patrón de `hub-datos.md`.
- La lista de paneles y análisis se genera con Liquid: `site.data.areas` para los paneles y `site.pages | where_exp` con `area` para los análisis. Así no hay listas a mano que se queden desfasadas.
- JSON-LD de tipo `CollectionPage` con `about` del área.

### Otros ficheros que tocar
- `index.html`: la nueva home
- `_includes/site-header.html` y `footer.html`: la navegación
- `sitemap.xml` y `search.json`: los hubs y el campo área (ya se generan con Liquid)
- `llms.txt`: describir el observatorio y sus áreas
- `og:image` de la home y meta descriptions: «Observatorio independiente de información pública»

---

## 7. Página de metodología (`/metodologia/`)

Es imprescindible para que lo de «independiente» resulte creíble:
- **Fuentes por panel:** organismo, conjunto de datos y periodicidad. Se puede generar desde `areas.yml`.
- **Actualización:** qué se automatiza (skills y tareas programadas) y qué se revisa a mano. Cada panel debe mostrar «Actualizado el …».
- **Uso de IA:** en qué interviene (clasificación, resúmenes, traducción) y en qué no (las cifras salen siempre de la fuente).
- **Fuentes privadas de Atalaya:** explicar por qué algunas fuentes se citan sin enlace, para que no choque con «la fuente de cada cifra».
- **Datos provisionales:** por ejemplo, los resultados del 29N hasta el escrutinio general.
- **Independencia:** quién lo hace, sin financiación de partidos ni administraciones (si es así), y cómo pedir una corrección.

---

## 8. Fases

| Fase | Contenido | Esfuerzo |
|---|---|---|
| **1. Estructura** | `areas.yml`, 9 hubs, nueva home, menú, Laboratorio, `/observatorio/`, metodología, etiquetar `area:` en los artículos | Medio. Sin riesgo SEO, porque no cambia ninguna URL. |
| **2. Rellenar áreas 🟡** | Brújula › Presupuestos con datos (Gasto público), panel de criminalidad (Seguridad), listas de espera (Sanidad) | Alto, un panel por área |
| **3. Consolidar** | Valorar con datos de GSC si se fusionan las `/publicaciones-*` temáticas en las áreas y se redirigen. Descargas de datos reales. | Bajo o medio |

---

## 9. Decisiones tomadas (14-12-2026)

1. El área se llama **Seguridad**.
2. Las áreas sin panel (Gasto público, Sanidad, Seguridad) **no se publican** hasta tenerlo.
3. **`/observatorio/` es una página propia**, separada de `/sobre-mi`.
4. **En el menú solo van las áreas fijas.** Elecciones, Castilla y León y el resto de accesos pasan al pie.
