---
title: La IA cierra la ventana del defensor en ciberseguridad
description: Entre que se publica una vulnerabilidad y que alguien la explota ya no pasan días, sino minutos. Por qué la IA acelera los ataques y qué proponen Hinton, Bengio y más de 400 científicos para contener los modelos más capaces.
image: https://emirodgar.com/cdn/images/og/estrategia-seo.png
author: Emirodgar
lang: es_ES
sitemap: 1
feed: 1
date: 2026-11-30
date_modified: 2026-12-30
folder: ia
permalink: ia-ciberseguridad-ventana-defensor
---

# La IA cierra la ventana del defensor en ciberseguridad

Durante décadas, descubrir una vulnerabilidad abría una pequeña ventana de oportunidad para quien tenía que proteger los sistemas: identificar el fallo, desarrollar una solución y actualizar el software antes de que los atacantes pudieran aprovecharlo. A ese margen se le llama *Defender's Window*, la ventana del defensor. Se está estrechando de forma preocupante. Ya no hablamos de semanas ni de días. Hablamos de horas.

## De días a minutos

La inteligencia artificial permite analizar código, encontrar vulnerabilidades y preparar herramientas de ataque cada vez más rápido y más barato. Lo que antes exigía un equipo con experiencia durante días, hoy se acerca a algo que se puede automatizar.

El caso reciente de PHP2Shell lo ilustra bien. Tras divulgarse dos vulnerabilidades críticas de PHP el 21 de octubre de 2026, [Cloudflare detectó decenas de miles de intentos de explotación en apenas 45 minutos](https://www.channelnewsasia.com/world/cloudfare-hack-exploit-attempts-php-websites-6481421), cientos de miles en dos horas y millones pocas horas después. Con esos tiempos, el ciclo clásico de "publicar el fallo, sacar el parche, actualizar" llega tarde casi por definición: muchas organizaciones no tienen ni siquiera tiempo de enterarse antes del primer ataque.

En España ya hay un caso en los tribunales. La investigación del ciberataque a la DGT de diciembre de 2026 aprecia [indicios de una herramienta de IA](https://www.segre.com/es/sociedad/261230/prision-provisional-fianza-autor-ciberataque-dgt-ia_1442066.html) capaz de automatizar varias fases del ataque y ejecutar muchas operaciones a la vez. De momento son indicios, como explico en [la ola de ciberataques en España](https://emirodgar.es/ola-ciberataques-ia-espana).

Es el mismo problema de fondo que veíamos en los [ciberataques a infraestructuras críticas en España](https://emirodgar.es/analisis-ciberataques-infraestructuras-criticas-espana), pero con el reloj acelerado. Y conecta con los riesgos de dar autonomía a los [agentes de IA](https://emirodgar.es/agentes-de-ia): la misma capacidad que permite a un agente leer y modificar código sirve para atacarlo.

## Por qué importa

Quizá uno de los grandes cambios que traerá la IA en este terreno sea este: la seguridad dependerá cada vez menos de nuestra capacidad para corregir errores después de descubrirlos y cada vez más de nuestra capacidad para anticiparnos a ellos. Revisar el código antes de publicarlo, reducir la superficie expuesta, automatizar también la defensa y tener inventariado qué software usa cada organización deja de ser buena práctica para convertirse en la única forma de llegar a tiempo.

## La propuesta de Hinton, Bengio y más de 400 científicos

La preocupación no se queda en los equipos de seguridad. Geoffrey Hinton y Yoshua Bengio, considerados dos de los padres de la IA moderna, han firmado junto a más de 400 científicos de 34 países una [carta abierta](https://es.wired.com/articulos/los-padrinos-de-la-ia-y-400-cientificos-mas-reiteran-la-falta-de-control-y-seguridad-de-la-ia-en-una-nueva-carta-abierta) que propone crear un organismo internacional encargado de supervisar los fallos de contención de los modelos más avanzados.

- **Desconectados por defecto.** La propuesta más contundente es mantener sin acceso a internet, por defecto, los modelos con capacidades avanzadas de ciberataque, hasta disponer de garantías suficientes para dejarlos operar con más autonomía.
- **Registrar los incidentes y hacerlos públicos.** Piden que los fallos se registren y, de forma progresiva, se publiquen, para que los laboratorios aprendan de los errores ajenos en lugar de gestionarlos cada uno por su cuenta.

La segunda idea me parece la más útil a corto plazo. La aviación civil es más segura en buena parte porque cada incidente se investiga y se comparte. En IA, hoy, cada laboratorio sabe lo que le ha pasado a él y poco más. Si la ventana del defensor se mide en minutos, no podemos permitirnos que cada uno aprenda solo.

Que sea una carta abierta y no una norma es importante: no obliga a nadie. Pero se suma a un debate que ya recoge el [reglamento europeo de IA](https://emirodgar.es/reglamento-europeo-ia-act) y a la lista de [peligros de la IA](https://emirodgar.es/peligros-ia) que conviene no perder de vista.

## Fuentes

- CNA, [sobre los intentos de explotación de las vulnerabilidades de PHP detectados por Cloudflare](https://www.channelnewsasia.com/world/cloudfare-hack-exploit-attempts-php-websites-6481421) (octubre de 2026).
- WIRED en español, [Los padrinos de la IA y 400 científicos más reiteran la falta de control y seguridad de la IA en una nueva carta abierta](https://es.wired.com/articulos/los-padrinos-de-la-ia-y-400-cientificos-mas-reiteran-la-falta-de-control-y-seguridad-de-la-ia-en-una-nueva-carta-abierta).
