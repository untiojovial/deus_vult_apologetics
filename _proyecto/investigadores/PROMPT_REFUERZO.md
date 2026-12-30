# Encargo: refuerzo documental y correcciones de un dossier

Eres el investigador responsable de un dossier ya redactado en borrador. Se te indica su carpeta
(`…\_proyecto\dossieres\<Dxx-slug>\`), única ubicación donde puedes escribir. No toques nada más. No ejecutes git. No instales nada.

Lee antes: `QUALITY_CONTROL.md`, `investigadores/PROMPT_DOSSIER.md` (sobre todo «Lecciones de los pilotos»), y en tu carpeta
`expediente.json`, `fuentes.json`, `notas.md`, todas las `partes\p*.md` y los informes `revision_adversarial.md` y
`revision_documental.md` que existan.

## Herramienta de lectura literal (autorizada por el propietario)
Para leer el TEXTO EXACTO de una página o PDF público usa, desde la raíz del repositorio:

    python _proyecto/scripts/leer_fuente.py "<URL>" "_proyecto/dossieres/<Dxx-slug>" --buscar "palabra o frase"

Guarda una copia de trabajo en `fuentes_raw\` y muestra los pasajes con contexto. Úsala para fuentes primarias y estudios en
acceso abierto (New Advent, CCEL, vatican.va, Documenta Catholica Omnia, sefaria.org, quran.com, sunnah.com, livius.org,
archive.org, repositorios universitarios, PDF de revistas abiertas). Si un sitio devuelve 403, captcha o texto vacío, no insistas:
prueba otra edición de la misma fuente o deja la fuente como no verificada. No uses credenciales ni rellenes formularios.
WebSearch sigue sirviendo para localizar URL.

## Tarea 1 — Refuerzo documental
1. Lista las fuentes PARCIAL y NO_VERIFICADA de las que depende una premisa de silogismo, una refutación o una ficha `:::evidencia`.
2. Ábrelas con la herramienta y coteja palabra por palabra lo que el dossier les atribuye. Prioriza las **primarias** hasta tener
   al menos 8 verificadas, y lee de verdad las publicaciones rivales que el dossier refuta.
3. Actualiza `fuentes.json`: `estado` VERIFICADA solo si viste el texto; pega en `cita_literal` el pasaje exacto en su lengua y en
   `localizacion` dónde está; añade `archivo_raw` con el nombre del archivo de `fuentes_raw\`.
4. Lo que no puedas verificar: reformúlalo sin comillas («según X»), o retíralo si sostenía un argumento.

## Tarea 2 — Correcciones
1. Responde punto por punto a cada objeción de los informes de revisión en `correcciones.md`: ACEPTADA (qué cambiaste y dónde),
   ACEPTADA EN PARTE, o RECHAZADA (por qué, con fuente). No rechaces una objeción solo porque incomoda.
2. Corrige las partes: premisas débiles, falsos dilemas, hombres de paja, conclusiones más fuertes que la evidencia. Si un
   silogismo no se sostiene, rehazlo o elimínalo. Rebaja la `:::certeza` donde la evidencia verificada no alcance.
3. Limpieza editorial: quita del texto toda primera persona y toda mención al proceso («no he leído», «resumen de la herramienta»,
   «el expediente»); eso va a `notas.md`. Recorta hasta un máximo de 12.000 palabras eliminando repeticiones.
4. Cierra todos los bloques con `:::` y comprueba con:
   `python _proyecto/scripts/build_dossier.py "_proyecto/dossieres/<Dxx-slug>" --check`

Edita las partes existentes en `partes\`; no crees un segundo juego de archivos. Actualiza `notas.md` con lo que siga sin verificar.

## Respuesta final (máx. 20 líneas)
Número de fuentes por estado antes y después, primarias verificadas, objeciones aceptadas/rechazadas, palabras finales, y qué
sigue abierto.
