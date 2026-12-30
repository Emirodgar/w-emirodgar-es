---
title: Ola de ciberataques en España, qué parte de culpa tiene la IA
description: La AEPD recibió 1.771 avisos de brechas de datos en noviembre de 2026, ocho veces más que un año antes. Qué se sabe del papel de la IA y qué no.
image: https://emirodgar.com/cdn/images/og/estrategia-seo.png
author: Emirodgar
lang: es_ES
sitemap: 1
feed: 1
date: 2026-12-23
date_modified: 2026-12-30
folder: analisis
permalink: ola-ciberataques-ia-espana
area: [seguridad]
---

# Ola de ciberataques en España, qué parte de culpa tiene la IA

"Lamentamos comunicarle que hemos sufrido un acceso no autorizado". Si este mes habéis recibido uno o varios correos así, no sois los únicos. HM Hospitales, Sanitas, Redsys, Renfe, Aena, GLS, SEUR y la Agencia Tributaria han reconocido incidentes con datos personales en apenas unas semanas.

En los foros la explicación ya está decidida: es la IA. Creo que hay bastante de cierto, pero los datos cuentan algo más matizado.

## Actualización del 30 de diciembre: el caso de la DGT

Cuando publiqué este artículo no había encontrado ningún incidente de esta ola vinculado a la IA. Ya hay uno, y es de los que más se han notado en la calle.

La Guardia Civil detuvo el 29 de diciembre en Barcelona al presunto autor del ciberataque a la DGT, en la operación Gridlock, con apoyo del Centro Criptológico Nacional. Está en [prisión provisional sin fianza](https://www.segre.com/es/sociedad/261230/prision-provisional-fianza-autor-ciberataque-dgt-ia_1442066.html) por presuntos delitos de revelación de secretos y acceso ilegal a datos informáticos.

**Qué se sabe de la IA.** Los investigadores hablan de indicios de una herramienta de IA ofensiva, capaz de automatizar varias fases del ataque y lanzar muchas operaciones a la vez. El comunicado policial usa el condicional: la herramienta [«habría permitido»](https://es.ara.cat/sociedad/detenido-barcelona-presunto-autor-ciberataque-paralizado-dgt_1_5956943.html) esa actividad. No se ha dicho cuál es. Tampoco se descarta que el detenido esté detrás de otros ataques recientes, pero [no hay pruebas públicas](https://motor.es/noticias/ciberataque-dgt-detenido-prision-todo-lo-que-se-sabe-2026118602.html) de una campaña coordinada.

**Qué ha pasado con los trámites.** La sede electrónica y miDGT no las tumbó el atacante. Las [desconectó la propia DGT](https://www.eldiario.es/motor/tecnologia/web-dgt-cae-ciberataque_1_13764241.html), siguiendo las recomendaciones del Centro Criptológico Nacional. El Mundo cifra en [cerca de 60.000](https://www.elmundo.es/economia/empresas/2026/12/30/6b33bbe5e4d4d801178b4571.html) las matriculaciones suspendidas. A 30 de diciembre se habían retomado en parte, con prioridad para los expedientes completos.

**Qué falta por saber.** Ni la DGT ni la Guardia Civil han dicho qué datos se llevaron ni de cuántas personas. Tampoco cómo entraron. Ni siquiera coinciden las fechas: varios medios sitúan el ataque el 18 de diciembre y EFE, citada por Segre, retrasa la extracción de datos al día 6.

Si se confirma, el caso refuerza la idea de este artículo. Según la prensa, el detenido es un estudiante de 21 años sin antecedentes, y se descarta que haya un Estado detrás. Paralizar un servicio público de este tamaño ya no parece exigir una gran organización.

## Ocho veces más avisos que hace un año

La Agencia Española de Protección de Datos (AEPD) recibió [1.771 notificaciones de brechas en noviembre](https://www.aepd.es/documento/informe-brechas-noviembre-2026.pdf). En noviembre de 2025 fueron 216.

| Periodo | Notificaciones a la AEPD |
|---|---|
| Todo 2024 | 2.933 |
| Todo 2025 | 2.765 |
| Enero a noviembre de 2026 | 8.861 |
| Solo octubre y noviembre de 2026 | 3.347 |

Octubre y noviembre suman más avisos que todo 2025. Y no son despistes: el 82% de las notificaciones de noviembre presentadas por el formulario de la AEPD declara un origen malintencionado y el 76%, un acceso no autorizado a sistemas de información.

Dos matices antes de seguir:

- **Una notificación no es un ciberataque.** Si cae un proveedor que trabaja para cien empresas, puede haber cien avisos por un solo ataque.
- **Las personas avisadas no han crecido al mismo ritmo.** Las organizaciones declararon unos 209 millones de comunicaciones a afectados en 2025 y unos 172 millones en los últimos doce meses. Son avisos, no personas distintas, así que una misma persona cuenta varias veces.

Hay muchas más brechas, pero de media más pequeñas: el 63% de las de noviembre afectó a menos de 1.000 personas. Mi lectura, y es una suposición, es que ahora sale rentable atacar a organizaciones que antes no compensaban el esfuerzo.

## Qué ha pasado en cada caso

- **HM Hospitales.** Supo el 4 de diciembre que se habían publicado datos de sus pacientes: nombre, DNI, contacto e [información de la historia clínica](https://www.elespanol.com/invertia/observatorios/sanidad/20261212/hm-hospitales-sufre-incidente-ciberseguridad-pide-pacientes-extremar-precauciones/1003744492329_0.html). Sigue investigando cuándo y cómo entraron, y no ha dado cifra de afectados.
- **Redsys.** Quedaron expuestas [unas 500.000 tarjetas](https://www.infobae.com/espana/2026/12/19/mas-de-20-ciberataques-en-una-semana-en-espana-la-oleada-de-brechas-de-seguridad-en-organismos-publicos-bancos-y-empresas-de-transporte-y-paqueteria-dispara-las-alertas/), según la propia compañía.
- **Agencia Tributaria.** Entre el 4 y el 9 de diciembre alguien hizo consultas masivas para obtener el [nombre asociado a un NIF](https://www.infobae.com/espana/2026/12/17/la-agencia-tributaria-alerta-de-un-acceso-irregular-a-su-sede-electronica-que-permitio-consultar-nombres-y-apellidos-con-el-nif/). Usó certificados válidos de colaboradores, posiblemente robados. Según Hacienda, no se accedió a declaraciones ni a cuentas.
- **GLS.** Entraron en la extranet que usan algunas empresas para gestionar envíos y accedieron a nombres, direcciones, correos y teléfonos.
- **Revolut.** Es de septiembre y nadie rompió nada. La empresa [entregó los datos ella misma](https://techcrunch.com/2026/09/12/revolut-confirms-customer-data-breach-through-fake-government-requests/), documentos de identidad incluidos, tras recibir solicitudes falsas desde el dominio de correo de un organismo público real.

No he encontrado a ninguna de estas organizaciones atribuyendo su incidente a la IA. La excepción en esta ola es la DGT, y ahí quien lo apunta es la investigación policial. En varios casos, la causa ni siquiera es pública.

También circulan en la misma lista dos episodios de noviembre que no deberían estar ahí. En el parón aéreo de Estados Unidos, el Gobierno dijo que [no había indicios de ciberataque](https://news.northeastern.edu/2026/11/13/faa-ground-stop-telecommunications-issue/). En la caída mundial de Outlook, Microsoft [lo descartó](https://news.northeastern.edu/2026/11/13/global-microsoft-outage-cause/). No todo lo que se cae ha sido atacado.

## Lo que sí sabemos de la IA

Que apenas haya atribuciones caso por caso no significa que la IA sea inocente.

**Ya hay intrusiones ejecutadas en gran parte por IA.** El equipo de ciberseguridad de las instituciones europeas, CERT-EU, [lleva desde octubre respondiendo a incidentes de este tipo](https://cert.europa.eu/blog/close-the-doors-before-the-break). Cita una campaña, documentada por CrowdStrike, en la que se usó ARTEX contra unas 290 organizaciones de casi 60 países. ARTEX nació como herramienta para probar la seguridad de sistemas con agentes de IA. Los atacantes la están usando para lo contrario.

**En España hay al menos un caso notificado.** La AEPD informó en septiembre de la [primera brecha atribuida a un agente de IA](https://www.aepd.es/prensa-y-comunicacion/blog/primera-notiviacion-brecha-datos-personales-causada-por-ataque-ejecutado-mediante-agente-ia), que encontró un fallo por su cuenta, modificó datos personales y accedió a facturas. La propia agencia avisó de que un caso no permite hablar de tendencia.

**Sobre la ola actual, la AEPD habla en condicional.** Dice que "podría estar relacionada" con una oleada mundial de ataques facilitada por la IA. Me parece una hipótesis razonable. Sigue siendo una hipótesis.

## La IA no abre puertas nuevas

La frase que mejor lo resume es de CERT-EU: las técnicas no son nuevas, la velocidad y la escala sí. Entre las puertas de entrada que enumera están contraseñas por defecto, aplicaciones olvidadas que siguen expuestas a internet y cuentas inactivas que nadie dio de baja.

Nada de eso lo ha inventado la IA. Son años de tareas pendientes que se sostenían porque buscar fallos empresa por empresa era lento y caro. Ahora un agente puede hacerlo a todas horas y en miles de sitios a la vez.

El margen para corregirlo también se encoge. En abril, CERT-EU recomendaba actualizar en días los sistemas expuestos a internet. Ahora pide hacerlo en uno o menos. Es lo que contaba en [la IA cierra la ventana del defensor](https://emirodgar.es/ia-ciberseguridad-ventana-defensor).

La IA no ha creado el agujero. Ha abaratado encontrarlo.

## El dato que no se guarda no se roba

En el debate de estos días hay una pregunta incómoda: ¿por qué nos indigna que nos roben los datos y no que un profesional pegue nuestro expediente en un chatbot para ahorrarse trabajo?

No es lo mismo, porque en un caso hay un delincuente y en el otro no. Pero ambos parten de que nuestros datos acaban en más sitios de los necesarios. Cada copia es un lugar más que proteger.

Por eso me parece que la medida más útil es también la menos tecnológica: pedir menos datos y borrarlos antes. El [reglamento europeo](https://eur-lex.europa.eu/eli/reg/2016/679/oj) ya lo exige, se llama minimización, y la AEPD lo ha vuelto a recordar en este informe. ¿Cuántas de las empresas que os han escrito este mes necesitaban de verdad vuestro DNI?

Las consecuencias tampoco ayudan. El reglamento reconoce el derecho a reclamar una indemnización, pero hay que demostrar el daño. Y a las administraciones públicas, la [ley española](https://www.boe.es/buscar/act.php?id=BOE-A-2018-16673) les reserva una declaración de infracción en lugar de una multa. Al que más datos obligatorios nos pide es al que menos le cuesta perderlos.

## Qué podéis hacer

"A mí me da igual, mis datos ya están en todas partes". Lo entiendo, pero el riesgo no es que alguien sepa vuestra dirección. Es que os llame sabiendo vuestro nombre, vuestro DNI y el paquete que esperáis.

- **Desconfiad de quien sabe demasiado.** Que un mensaje incluya vuestro DNI ya no demuestra nada. Colgad y llamad vosotros al número oficial.
- **Cambiad la contraseña filtrada**, también en los sitios donde la hayáis repetido, y activad la verificación en dos pasos.
- **Si hay una tarjeta afectada**, hablad con el banco para sustituirla y revisad los cargos.
- **Guardad el aviso de la empresa.** Os hará falta si más adelante tenéis que reclamar.
- **Ante la duda, llamad al 017**, la línea de ayuda gratuita de INCIBE.

Seguiremos discutiendo cuánta culpa tiene la IA. Mientras tanto, las contraseñas por defecto siguen ahí.

## Fuentes

- AEPD, [Notificaciones de brechas de datos personales, noviembre de 2026](https://www.aepd.es/documento/informe-brechas-noviembre-2026.pdf). Los porcentajes son cálculos propios sobre las 1.692 notificaciones recibidas por formulario, y el acumulado de enero a noviembre es la suma de sus datos mensuales.
- AEPD, [Primera notificación de una brecha causada por un ataque ejecutado mediante un agente de IA](https://www.aepd.es/prensa-y-comunicacion/blog/primera-notiviacion-brecha-datos-personales-causada-por-ataque-ejecutado-mediante-agente-ia) (septiembre de 2026).
- Sobre la DGT: [Segre](https://www.segre.com/es/sociedad/261230/prision-provisional-fianza-autor-ciberataque-dgt-ia_1442066.html), [Motor.es](https://motor.es/noticias/ciberataque-dgt-detenido-prision-todo-lo-que-se-sabe-2026118602.html), [Ara](https://es.ara.cat/sociedad/detenido-barcelona-presunto-autor-ciberataque-paralizado-dgt_1_5956943.html), [elDiario.es](https://www.eldiario.es/motor/tecnologia/web-dgt-cae-ciberataque_1_13764241.html) y [El Mundo](https://www.elmundo.es/economia/empresas/2026/12/30/6b33bbe5e4d4d801178b4571.html) (29 y 30 de diciembre de 2026).
- CERT-EU, [AI-driven attacks are here. Close the doors before the break](https://cert.europa.eu/blog/close-the-doors-before-the-break) (diciembre de 2026).
- Infobae, [Más de 20 ciberataques en una semana en España](https://www.infobae.com/espana/2026/12/19/mas-de-20-ciberataques-en-una-semana-en-espana-la-oleada-de-brechas-de-seguridad-en-organismos-publicos-bancos-y-empresas-de-transporte-y-paqueteria-dispara-las-alertas/) (diciembre de 2026).
- Northeastern University, sobre [el parón aéreo](https://news.northeastern.edu/2026/11/13/faa-ground-stop-telecommunications-issue/) y [la caída de Microsoft](https://news.northeastern.edu/2026/11/13/global-microsoft-outage-cause/) (noviembre de 2026).
- Sobre el contexto previo, [ciberataques a infraestructuras críticas en España](https://emirodgar.es/analisis-ciberataques-infraestructuras-criticas-espana).
