<p align="center">
  <img src="docs/assets/escudo-colegio.png" width="130"
       alt="Escudo del Colegio N.º 2 D.E. 1 Domingo Faustino Sarmiento" />
</p>

# Desarrollo de aplicaciones 2026

*Automatización educativa mediante APIs, agentes de inteligencia artificial y generación de portfolios digitales.*

**Colegio N.º 2 D.E. 1 «Domingo Faustino Sarmiento»** · Materia: Desarrollo de aplicaciones

**Portfolio en vivo:** <https://umharu.github.io/desarrollo-aplicaciones-2026/>

---

Este repositorio documenta dos producciones de naturaleza distinta pero
complementaria:

- **Producciones estudiantiles** — las aplicaciones web desarrolladas por las y
  los estudiantes durante el ciclo lectivo 2026.
- **Producción técnica del docente** — el diseño e implementación del proceso de
  extracción, procesamiento, automatización, documentación y publicación que
  transforma esas producciones dispersas en un portfolio digital centralizado.

El trabajo de los estudiantes es el **centro** del proyecto educativo. La
producción técnica del docente es el **objeto** de documentación de este README,
pensado también como pieza de portfolio profesional de desarrollo de software.

## Índice

1. [El problema](#1-el-problema)
2. [Arquitectura y flujo de trabajo](#2-arquitectura-y-flujo-de-trabajo)
3. [Extracción de datos desde Google Classroom](#3-extracción-de-datos-desde-google-classroom)
4. [Desarrollo asistido por inteligencia artificial](#4-desarrollo-asistido-por-inteligencia-artificial)
5. [Procesamiento y generación del portfolio](#5-procesamiento-y-generación-del-portfolio)
6. [Producto final](#6-producto-final--portfolio-de-producciones-estudiantiles)
7. [Stack tecnológico](#7-stack-tecnológico)
8. [Estructura del repositorio](#8-estructura-del-repositorio)
9. [Reproducción del proyecto](#9-reproducción-del-proyecto)
10. [Privacidad y tratamiento de datos](#10-privacidad-y-tratamiento-de-datos)
11. [Limitaciones del proceso](#11-limitaciones-del-proceso)
12. [Competencias técnicas aplicadas](#12-competencias-técnicas-aplicadas)
13. [Resultados y conclusiones](#13-resultados-y-conclusiones)
14. [Mejoras futuras](#14-mejoras-futuras)
15. [Referencias técnicas](#15-referencias-técnicas)
16. [Autoría y créditos](#16-autoría-y-créditos)

---

## 1. El problema

En la materia **Desarrollo de aplicaciones** (nivel secundario), cada estudiante
publicó los enlaces de su repositorio de GitHub y de su aplicación desplegada en
**Vercel** como **publicaciones en el tablón de Google Classroom**.

Ese formato, cómodo para la entrega, es incómodo para la síntesis:

- Los enlaces quedan **dispersos** entre decenas de publicaciones del tablón.
- Centralizarlos a mano implica abrir cada publicación, copiar los enlaces,
  identificar al autor y normalizar el formato: un trabajo **manual, repetitivo
  y propenso a errores**.
- Hay que **preservar la autoría** de cada estudiante y respetar su privacidad.
- Conviene **dar visibilidad** a lo producido durante el ciclo lectivo.
- Y sería deseable poder **reutilizar el procedimiento** en cursos futuros sin
  rehacer todo desde cero.

**Abordaje.** En lugar de recopilar las producciones manualmente, se diseñó un
proceso que combina la **Google Classroom API** (a través de **Google Apps
Script**) para extraer y estructurar los datos, un **archivo JSON** como interfaz
de intercambio, y **agentes de inteligencia artificial** (ChatGPT para la
planificación y asistencia técnica; Claude Code como agente de desarrollo en el
entorno local) para procesar los datos, generar las capturas, construir el
portfolio y documentar el proceso, siempre bajo **supervisión humana**.

## 2. Arquitectura y flujo de trabajo

```mermaid
flowchart TD
    A[Google Classroom - tablon del curso] --> B[Google Classroom API]
    B --> C[Google Apps Script]
    C --> D[Extraccion: estudiantes y publicaciones]
    D --> E[Filtrado por fechas y enlaces GitHub / Vercel]
    E --> F[Normalizacion, deduplicacion y agrupacion por alumno]
    F --> G[Exportacion JSON: Utilities y DriveApp]
    G --> H[Revision manual del docente]
    H --> I[Claude Code - entorno local]
    I --> J[Procesamiento de producciones]
    I --> K[Capturas con Playwright]
    J --> L[Generacion del portfolio: datos y documentacion]
    K --> L
    L --> M[Repositorio GitHub]
    M --> N[GitHub Pages]

    P[ChatGPT - planificacion y asistencia] -.-> C
    P -.-> I
```

Responsabilidades por etapa:

| Etapa | Responsabilidad | Herramienta |
|---|---|---|
| **Fuente de datos** | Publicaciones del tablón con enlaces de GitHub/Vercel | Google Classroom |
| **Autenticación** | Acceso autorizado con la cuenta institucional | Apps Script + OAuth 2.0 |
| **Extracción** | Leer estudiantes y publicaciones | Classroom API (v1) |
| **Transformación** | Filtrar, normalizar, deduplicar, agrupar | JavaScript (Apps Script) |
| **Almacenamiento** | Exportar el JSON intermedio | Google Drive |
| **Procesamiento (IA)** | Organizar datos, generar capturas y portfolio | Claude Code + Python |
| **Frontend** | Sitio estático del portfolio | HTML + CSS + JavaScript |
| **Despliegue** | Publicación del producto final | Git + GitHub Pages |

## 3. Extracción de datos desde Google Classroom

Esta es una de las partes centrales del proyecto. El procedimiento completo, con
el script íntegro y la guía de reproducción, está en
[`documentacion/classroom/`](documentacion/classroom/).

> Los archivos [`Codigo.gs`](documentacion/classroom/Codigo.gs) y
> [`appsscript.json`](documentacion/classroom/appsscript.json) de esa carpeta son
> el **script original** utilizado. La única modificación es la redacción del ID
> real del curso. Ver la nota en
> [la guía de Classroom](documentacion/classroom/README.md).

### Paso 1 — Google Apps Script

Se creó un proyecto en <https://script.google.com/> con la cuenta de Classroom y
se agregó la **Google Classroom API** como *servicio avanzado* (panel
**Servicios**, versión **v1**, identificador `Classroom`).

**¿Por qué Apps Script y no un cliente OAuth en Python?** Apps Script corre
dentro de la sesión de la cuenta institucional ya autorizada, lo que evita
registrar una app en Google Cloud, manejar `client_id`/`client_secret`, el flujo
de consentimiento y el almacenamiento seguro de tokens. Para una extracción
puntual y supervisada, simplifica radicalmente la autenticación.

### Paso 2 — Permisos OAuth

El manifiesto `appsscript.json` declara el servicio avanzado y los alcances:

```json
{
  "dependencies": {
    "enabledAdvancedServices": [
      { "userSymbol": "Classroom", "serviceId": "classroom", "version": "v1" }
    ]
  },
  "oauthScopes": [
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.rosters.readonly",
    "https://www.googleapis.com/auth/classroom.announcements.readonly",
    "https://www.googleapis.com/auth/drive"
  ]
}
```

| Scope | Finalidad |
|---|---|
| `classroom.courses.readonly` | Listar cursos y obtener el ID del curso. |
| `classroom.rosters.readonly` | Leer el listado de estudiantes matriculados. |
| `classroom.announcements.readonly` | Leer las publicaciones del tablón. |
| `drive` | Crear el archivo JSON exportado. |

Los permisos de Classroom son de **solo lectura**; el de Drive se usa solo para
**escribir** el archivo de salida. En una versión inicial se incluyó el permiso
de *coursework* (actividades), pero se eliminó al confirmar que la fuente
definitiva de datos era el **tablón**.

### Paso 3 — Identificación del curso

`Classroom.Courses.list()` devuelve los cursos accesibles para el usuario. Se usa
una sola vez para obtener el ID, que luego se carga en una constante:

```javascript
function listarCursos() {
  const resp = Classroom.Courses.list({ pageSize: 50 });
  (resp.courses || []).forEach(c => Logger.log('%s | ID: %s', c.name, c.id));
}

const TU_ID_DEL_CURSO = 'TU_ID_DEL_CURSO'; // el ID real no se versiona
```

### Paso 4 — La fuente de datos: tablón, no tareas

Durante la primera implementación se intentó recuperar las producciones con
`Classroom.Courses.CourseWork.list()`, pero la consulta devolvía **cero
actividades**: los estudiantes habían compartido sus enlaces como
**publicaciones del tablón**, no como entregas de tareas. Por eso se cambió la
estrategia a `Classroom.Courses.Announcements.list()`.

| Tipo de contenido | Método de la API |
|---|---|
| Actividades / entregas | `Courses.CourseWork.list()` |
| Materiales | `Courses.CourseWorkMaterials.list()` |
| **Publicaciones del tablón** | **`Courses.Announcements.list()`** |

> La API estándar no expone los **comentarios** de las publicaciones del tablón;
> la extracción se basa en el texto de la publicación y en sus materiales de tipo
> enlace. Este diagnóstico fue parte del proceso de resolución de problemas.

### Paso 5 — Recuperación de los estudiantes

`Classroom.Courses.Students.list()` devuelve el padrón. De cada estudiante se usa
`userId` (solo para uso interno, relacionar publicación ↔ autor),
`profile.name.givenName` y `profile.name.familyName`, con el que se construye un
**nombre abreviado** (ej.: `Juan Pérez → Juan P.`) como medida de minimización
de datos:

```javascript
const nombre = (perfil.name.givenName || '').trim().split(/\s+/)[0];
const apellido = (perfil.name.familyName || '').trim();
const inicial = apellido ? apellido.charAt(0).toUpperCase() + '.' : '';
const nombreAbreviado = `${nombre} ${inicial}`.trim() || 'Nombre por revisar';
```

### Paso 6 — Recuperación de publicaciones

`Classroom.Courses.Announcements.list()` recupera las publicaciones, con
**paginación** mediante `pageSize`, `pageToken` y `nextPageToken`. De cada
publicación se usan la fecha (`creationTime`), el texto (`text`), los materiales
adjuntos (`materials[].link.url`) y el autor (`creatorUserId`):

```javascript
let pageToken;
do {
  const resp = Classroom.Courses.Announcements.list(courseId, {
    pageSize: 100, pageToken: pageToken,
  });
  for (const pub of resp.announcements || []) {
    const fecha = new Date(pub.creationTime);
    if (fecha < fechaInicio || fecha >= fechaFin) continue; // filtro por fecha
    if (!alumnos[pub.creatorUserId]) continue;              // sólo alumnos del curso
    // ... extracción de enlaces del texto (pub.text) y de los materiales ...
  }
  pageToken = resp.nextPageToken;
} while (pageToken);
```

### Paso 7 — Filtrado y transformación

El script fue diseñado para consultar exclusivamente el curso *Desarrollo de
aplicaciones* y, sobre sus publicaciones:

- Filtrar por fecha, del **17/09/2026 al 30/11/2026**.
- Ignorar publicaciones que no correspondan a estudiantes matriculados.
- Extraer enlaces del texto y de los materiales adjuntos.
- Detectar URLs con o sin `https://`, de `github.com` y de `*.vercel.app`.
- Normalizar las URLs, eliminar duplicados exactos y agrupar por estudiante.
- Ordenar alfabéticamente y detectar estudiantes sin enlaces.

Extracción con un único patrón (detecta GitHub y Vercel, con o sin esquema),
seguido de normalización y clasificación de cada enlace:

```javascript
// Detección de enlaces en el texto de la publicación:
const enlaces = texto.match(
  /(?:https?:\/\/)?(?:www\.)?github\.com\/[^\s<>"']+|(?:https?:\/\/)?(?:[\w-]+\.)+vercel\.app(?:[/?#][^\s<>"']*)?/gi
) || [];

// Normalización y clasificación de cada enlace:
enlace = enlace.trim().replace(/[.,;)\]]+$/, '');
if (!/^https?:\/\//i.test(enlace)) enlace = 'https://' + enlace;
if (/^https?:\/\/(?:www\.)?github\.com\//i.test(enlace)) {
  alumnos[userId].github.push(enlace);
} else if (/^https?:\/\/(?:[\w-]+\.)+vercel\.app(?=[:/?#]|$)/i.test(enlace)) {
  alumnos[userId].vercel.push(enlace);
}
```

Un estudiante podía tener **varias producciones**. Algunos enlaces de GitHub
corresponden a **perfiles de usuario** (`github.com/usuario`) y otros a
**repositorios** (`github.com/usuario/repo`). La correspondencia automática entre
cada repositorio y cada despliegue de Vercel **no** se estableció en esta etapa
de extracción (más adelante, el procesamiento local vincula código y aplicación
solo cuando la correspondencia es evidente por el nombre).

### Paso 8 — Generación y exportación del JSON

Los datos se serializan con `JSON.stringify()` y se exportan a Google Drive con
`Utilities.newBlob()` + `DriveApp.createFile()`. Durante las pruebas hubo un
problema con la exportación inicial, por lo que se incorporaron **verificaciones**
(cantidad de estudiantes, cantidad de enlaces, longitud del JSON, y validación
final con `JSON.parse()`):

```javascript
const json = JSON.stringify(resultados, null, 2);
JSON.parse(json); // valida la estructura antes de exportar

const blob = Utilities.newBlob(json, 'application/json', nombreArchivo);
if (blob.getBytes().length === 0) throw new Error('El Blob generado esta vacio.');

const archivo = DriveApp.createFile(blob);

// Verifica que lo guardado coincida exactamente con el JSON original:
const contenidoGuardado = archivo.getBlob().getDataAsString('UTF-8');
if (contenidoGuardado !== json) throw new Error('El contenido guardado no coincide.');
```

Estructura del JSON exportado (datos ficticios):

```json
[
  {
    "alumno": "Juan P.",
    "github": ["https://github.com/usuario-ejemplo"],
    "vercel": ["https://proyecto-ejemplo.vercel.app"]
  },
  {
    "alumno": "Lucía G.",
    "github": ["https://github.com/usuario-ejemplo/aplicacion"],
    "vercel": [
      "https://aplicacion-ejemplo.vercel.app",
      "https://segundo-proyecto-ejemplo.vercel.app"
    ]
  }
]
```

Este archivo funcionó como **interfaz de intercambio** entre Google Classroom y
el entorno local de desarrollo.

### Paso 9 — Revisión manual

Antes de construir el portfolio, el docente **revisó manualmente** los datos: se
corrigieron nombres abreviados, se eliminaron duplicados y se incorporó un enlace
de GitHub que no había sido detectado automáticamente. No se trató de una
validación automatizada por IA, sino de **supervisión humana** que complementa
las limitaciones de la extracción automática.

## 4. Desarrollo asistido por inteligencia artificial

La IA se utilizó como **herramienta de asistencia y automatización bajo
supervisión humana**. No es autora de las aplicaciones de los estudiantes ni se
trata de un sistema de múltiples agentes autónomos.

### ChatGPT — asistencia y planificación

Se utilizó para el análisis inicial de la problemática, la planificación del
flujo de automatización, la selección de tecnologías, la elaboración de los
scripts de Google Apps Script, la configuración de permisos OAuth, el diagnóstico
de errores de la Classroom API, el diseño del formato JSON y la redacción de las
instrucciones para Claude Code.

### Claude Code — agente de desarrollo local

Dentro del entorno local, y de acuerdo con lo que efectivamente se encuentra
implementado en este repositorio, se utilizó para:

- Procesar los datos extraídos ([`scripts/comun.py`](scripts/comun.py)).
- Organizar las producciones y prepararlas para el frontend
  ([`scripts/generar_portfolio.py`](scripts/generar_portfolio.py)).
- Obtener capturas de pantalla con Playwright
  ([`scripts/capturar_webs.py`](scripts/capturar_webs.py)).
- Integrar los recursos gráficos (escudo institucional, imagen alternativa).
- Desarrollar el frontend del portfolio ([`docs/`](docs/)).
- Generar la documentación
  ([`scripts/generar_documentacion.py`](scripts/generar_documentacion.py)).
- Gestionar el proceso con Git y preparar la publicación en GitHub Pages.

La automatización ejecutada por **scripts** (determinista) se distingue del
**desarrollo asistido por IA** (generación y modificación de código y
documentación bajo revisión del docente).

## 5. Procesamiento y generación del portfolio

El entorno local es Python. El flujo toma el JSON revisado como fuente y produce
los datos y la documentación del sitio. Todos los scripts son deterministas e
idempotentes.

**`scripts/comun.py`** — módulo común. Lee el JSON de origen (excluido del control
de versiones) y normaliza el modelo:

- Elimina enlaces duplicados exactos.
- Clasifica cada enlace de GitHub como **perfil** o **repositorio** según los
  segmentos de la ruta.
- Genera *slugs* para nombres y archivos, y agrupa las producciones por alumno.
- Vincula una aplicación con su repositorio **solo cuando la correspondencia es
  evidente** por el nombre (por ejemplo, un repo `que-cocino-hoy` con el
  despliegue `que-cocino-hoy-ruby.vercel.app`); nunca la inventa.
- Calcula las estadísticas (alumnos, aplicaciones, enlaces de GitHub).

**`scripts/capturar_webs.py`** — capturas con **Playwright** (Chromium). Para cada
aplicación desplegada:

- Abre un **contexto de navegación aislado** y sin sesiones personales.
- Usa una resolución uniforme de **1440 × 900** y exporta a **WebP** optimizado
  con Pillow.
- Extrae un **título visible** y una **descripción breve** del contenido real de
  la página; si no hay información suficiente, usa un título neutral derivado del
  dominio (no inventa funcionalidades).
- Detecta capturas **en blanco** (páginas que no renderizan por un error propio
  de la app) y, en ese caso, usa una **imagen alternativa**.
- Si una captura falla, registra el error y continúa con las restantes.
- No ejecuta localmente el código de los estudiantes: solo navega las URLs
  públicas ya desplegadas.

```bash
python scripts/capturar_webs.py            # captura lo que falte
python scripts/capturar_webs.py --force    # recaptura todo
```

**`scripts/generar_portfolio.py`** — combina el modelo normalizado, los metadatos
de las capturas y los **datos curados** (`curado.json`), y produce dos salidas:

- `docs/data/proyectos.json` — modelo de datos del sitio.
- El **pre-render** de `docs/index.html`: inyecta estadísticas, contador, filtros
  y galería ya escritos en el HTML, de modo que la página **se ve completa sin
  JavaScript**. El JS queda como mejora (búsqueda y filtros por categoría).

**`curado.json`** (raíz, editable a mano) — overlay por producción con prioridad
sobre lo auto-extraído: `titulo`, `descripcion`, `url_repo`, `tags` y `captura`.

**`scripts/generar_documentacion.py`** — genera el catálogo
[`PRODUCCIONES.md`](PRODUCCIONES.md), un README por alumno en `proyectos/`, y
mantiene actualizado el bloque de estadísticas de este README.

## 6. Producto final — Portfolio de producciones estudiantiles

**Portfolio en vivo:** <https://umharu.github.io/desarrollo-aplicaciones-2026/>

El portfolio es el resultado final del proceso de extracción, automatización y
desarrollo. Es un **sitio estático** (HTML + CSS + JavaScript, sin backend ni
base de datos) publicado con GitHub Pages, con las siguientes características
reales:

- Identidad institucional (escudo del colegio) y presentación de la materia.
- **Galería organizada por estudiante**, en orden alfabético.
- Tarjetas con **captura real** de cada aplicación, título y descripción.
- Enlaces a la **aplicación en Vercel** y al **código en GitHub** (perfil, o
  repositorio cuando la correspondencia es conocida), que abren en pestaña nueva.
- **Estadísticas** (con desglose de perfiles y repositorios), **buscador** por
  nombre de alumno o proyecto y **filtros por categoría** (tags), con **contador
  de resultados** en vivo.
- **Funciona sin JavaScript:** el contenido viene pre-renderizado; el JS es sólo
  una mejora (buscador y filtros, ocultos si no hay JS).
- **Imagen alternativa** cuando no se pudo generar una captura.
- **Open Graph / Twitter Card** para una vista previa correcta al compartir el enlace.
- Diseño **responsive** (escritorio, tablet y teléfono) y atención a la
  **accesibilidad** (textos alternativos, `rel="noopener"`, jerarquía de
  encabezados, foco visible, contraste AA, `lang="es"`, enlace para saltar al contenido).

### Estadísticas actuales

<!-- ESTADISTICAS:INICIO (generado por scripts/generar_documentacion.py) -->

| Alumnos | Aplicaciones desplegadas | Enlaces de GitHub | Ciclo lectivo |
|:-------:|:------------------------:|:-----------------:|:-------------:|
| 17 | 26 | 18 | 2026 |

<!-- ESTADISTICAS:FIN -->

Precisiones sobre las cifras (calculadas desde los datos actuales del
repositorio, no fijadas a mano):

- **17** estudiantes.
- **26** aplicaciones desplegadas en Vercel (9 estudiantes tienen más de una).
- **18** enlaces de GitHub: **16** perfiles de usuario y **2** repositorios.
- **25** capturas reales generadas y **1** con imagen alternativa.
- **2** aplicaciones con enlace a su código fuente (correspondencia conocida).

> Cada enlace no representa necesariamente un proyecto distinto: un estudiante
> puede tener varias aplicaciones, y los enlaces de GitHub pueden ser perfiles o
> repositorios. El catálogo completo está en [`PRODUCCIONES.md`](PRODUCCIONES.md).

### Capturas del producto final

| Vista general (escritorio) |
|---|
| ![Portfolio en escritorio](documentacion/capturas/portfolio-desktop.png) |

| Galería de producciones | Vista móvil |
|---|---|
| ![Galería](documentacion/capturas/portfolio-galeria.png) | ![Portfolio en móvil](documentacion/capturas/portfolio-mobile.png) |

## 7. Stack tecnológico

| Tecnología | Finalidad |
|---|---|
| Google Classroom API | Extracción de información educativa |
| Google Apps Script | Automatización y ejecución de las consultas |
| OAuth 2.0 | Autenticación y autorización |
| JavaScript | Procesamiento y transformación de datos (Apps Script) |
| JSON | Intercambio de información entre Classroom y el entorno local |
| Google Drive | Exportación y almacenamiento intermedio |
| ChatGPT | Planificación y asistencia técnica |
| Claude Code | Desarrollo asistido mediante un agente de IA |
| Python | Procesamiento local, capturas y generación de documentación |
| Playwright | Automatización de navegación y capturas web |
| Pillow | Optimización de imágenes |
| HTML / CSS / JavaScript | Estructura, diseño e interactividad del portfolio |
| Git · GitHub · GitHub Pages | Control de versiones, alojamiento y despliegue |

## 8. Estructura del repositorio

```text
desarrollo-aplicaciones-2026/
├── README.md                     ← documentación técnica del proyecto (este archivo)
├── PRODUCCIONES.md               ← catálogo de producciones (generado)
├── CLAUDE.md                     ← contexto, convenciones y restricciones de privacidad
├── curado.json                   ← datos curados por proyecto (título, descripción, tags…)
├── requirements.txt              ← dependencias de Python
├── .gitignore
├── scripts/                      ← automatización (Python)
│   ├── comun.py                  ← procesamiento y modelo de datos
│   ├── capturar_webs.py          ← capturas con Playwright
│   ├── generar_portfolio.py      ← datos del sitio + pre-render de index.html
│   └── generar_documentacion.py  ← catálogo y READMEs por alumno
├── documentacion/                ← documentación del proceso de extracción
│   ├── classroom/
│   │   ├── Codigo.gs             ← extractor de Classroom (original, ID de curso redactado)
│   │   ├── appsscript.json       ← manifiesto: servicios y permisos OAuth
│   │   └── README.md             ← guía de reproducción de la extracción
│   ├── ejemplos/
│   │   └── producciones-ejemplo.json  ← estructura del JSON (datos ficticios)
│   └── capturas/                 ← capturas del producto final
│       ├── portfolio-desktop.png
│       ├── portfolio-galeria.png
│       └── portfolio-mobile.png
├── proyectos/                    ← un README por alumno (generado)
└── docs/                         ← sitio estático (GitHub Pages)
    ├── index.html
    ├── css/styles.css
    ├── js/app.js
    ├── data/proyectos.json       ← datos derivados (generado)
    └── assets/
        ├── escudo-colegio.png
        ├── og-image.png          ← social card (Open Graph)
        ├── placeholder.svg       ← imagen alternativa
        └── capturas/             ← capturas de las aplicaciones de los alumnos
```

> El archivo JSON original extraído de Classroom **no** se versiona (ver
> [Privacidad](#10-privacidad-y-tratamiento-de-datos)).

## 9. Reproducción del proyecto

Guía para adaptar el procedimiento a otro contexto educativo.

**Extracción (Google Classroom):**

1. Crear un proyecto en [Google Apps Script](https://script.google.com/).
2. Habilitar la **Google Classroom API** como servicio avanzado (v1).
3. Configurar los permisos OAuth (ver [`appsscript.json`](documentacion/classroom/appsscript.json)).
4. Autorizar el acceso en la primera ejecución.
5. Identificar el curso con `listarCursos()` y cargar `TU_ID_DEL_CURSO`.
6. Configurar el intervalo de fechas.
7. Ejecutar el script de extracción y descargar el JSON desde Drive.
8. **Revisar y completar** los datos manualmente.

La guía detallada está en [`documentacion/classroom/README.md`](documentacion/classroom/README.md).

**Procesamiento y publicación (entorno local):**

```bash
# 1. Preparar el entorno
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# 2. Colocar el JSON revisado en la raíz como producciones-final-2026.json

# 3. Ejecutar el flujo
python scripts/capturar_webs.py          # capturas (Playwright)
python scripts/generar_portfolio.py      # datos del sitio
python scripts/generar_documentacion.py  # catálogo y READMEs

# 4. Visualizar localmente
python3 -m http.server 8000 --directory docs   # http://localhost:8000
```

Publicación (cuando existan las autorizaciones correspondientes): crear el
repositorio en GitHub, hacer `push` y habilitar **GitHub Pages** sobre la rama
`main`, carpeta `/docs`.

**Etapas automatizadas:** extracción, procesamiento, capturas y generación de
datos y documentación. **Etapas con intervención humana:** revisión del JSON,
control de las capturas y autorización de la publicación.

### Cómo agregar un alumno o proyecto

1. Agregar el alumno y sus enlaces al JSON de origen (`producciones-final-2026.json`).
2. (Opcional) Generar la captura: `python scripts/capturar_webs.py` (sólo captura
   lo que falte; `--force` para rehacer). Las imágenes son WebP optimizado; si se
   quisieran más livianas para las tarjetas, pueden reducirse a ~800 px de ancho.
3. Curar el proyecto en `curado.json` (clave = id de la producción, p. ej.
   `aaron-p-3`): `titulo`, `descripcion`, `tags`, y opcionalmente `url_repo` y
   `captura`. Las categorías de `tags` disponibles alimentan los filtros.
4. Regenerar: `python scripts/generar_portfolio.py` (datos + pre-render de
   `index.html`) y `python scripts/generar_documentacion.py` (catálogo y READMEs).
5. Revisar localmente con JavaScript activado y desactivado, y en móvil.

## 10. Privacidad y tratamiento de datos

El proyecto involucra producciones de estudiantes de nivel secundario. Medidas
adoptadas:

- Se publica únicamente el **primer nombre y la inicial del apellido**.
- Se excluyen correos electrónicos, calificaciones e identificadores
  institucionales.
- No se publica el **ID real del curso** ni el **archivo JSON original** extraído
  de Classroom; el sitio usa datos derivados.
- Se conserva la **autoría original** y no se modifican los repositorios de los
  estudiantes.

La abreviación de nombres es una medida de **minimización de datos**, pero **no
garantiza el anonimato completo**: los perfiles de GitHub, los enlaces externos y
las aplicaciones originales pueden contener información identificativa. La
publicación de producciones estudiantiles debe respetar las **autorizaciones
institucionales y personales** correspondientes. Este repositorio no afirma
disponer de autorizaciones específicas ni de un dictamen de cumplimiento
normativo.

## 11. Limitaciones del proceso

- Depende de los **permisos institucionales** de Google Workspace.
- Está sujeto a las **limitaciones de la Classroom API** (p. ej., no expone los
  comentarios del tablón mediante un método estándar).
- Puede haber **enlaces no detectados** automáticamente, que requieren revisión.
- Depende de la **disponibilidad** de GitHub y Vercel.
- Los enlaces de GitHub pueden ser **perfiles o repositorios**, y varios
  **despliegues** pueden corresponder al mismo proyecto.
- Requiere **revisión humana** en varios puntos del flujo.
- Los enlaces externos pueden **exponer información identificativa**.

Estas limitaciones explican varias de las decisiones técnicas adoptadas.

## 12. Competencias técnicas aplicadas

- Integración de **APIs REST** (Google Classroom API).
- **Autenticación y autorización** con OAuth 2.0.
- **Automatización** de procesos y **paginación** de respuestas de APIs.
- **Procesamiento y transformación** de datos; extracción con **expresiones
  regulares**.
- Generación e intercambio de archivos **JSON**.
- **Diagnóstico y resolución de errores** (coursework vs. announcements).
- **Desarrollo asistido por agentes de IA** bajo supervisión humana.
- **Automatización de navegación web** y captura con Playwright.
- **Desarrollo frontend** (sitio estático accesible y responsive).
- **Documentación técnica**, **privacidad** y **minimización de datos**.
- **Control de versiones** y **despliegue** de aplicaciones web.

## 13. Resultados y conclusiones

El proyecto transformó publicaciones dispersas del tablón de Classroom en un
**portfolio digital centralizado y accesible**, reduciendo el trabajo manual
mediante la integración de servicios por API y el uso de agentes de inteligencia
artificial para resolver una necesidad educativa real.

El procedimiento es **reutilizable** en futuros ciclos lectivos y demuestra la
**complementariedad entre automatización y supervisión humana**: la primera
aporta escala y consistencia; la segunda, criterio y corrección. Más allá del
producto, el proyecto da **visibilidad** al trabajo de los estudiantes y
constituye una experiencia de aplicación práctica de tecnologías de desarrollo de
software en el ámbito educativo.

## 14. Mejoras futuras

Funcionalidades **propuestas** (no implementadas en esta versión):

- Automatización de las actualizaciones del portfolio con **GitHub Actions**.
- **Comprobación periódica** de enlaces (detección de caídos).
- Incorporación de **nuevos cursos** y organización por **ciclos lectivos**.
- Generalización del extractor para otros docentes.
- Mejor **gestión de errores** y automatización del despliegue.
- Incorporación de **pruebas automatizadas**.

## 15. Referencias técnicas

- [Google Classroom API](https://developers.google.com/classroom)
- [Google Apps Script](https://developers.google.com/apps-script)
- [Servicio avanzado de Classroom en Apps Script](https://developers.google.com/apps-script/advanced/classroom)
- [Autorización OAuth en Apps Script](https://developers.google.com/apps-script/concepts/scopes)
- [Google Drive · DriveApp](https://developers.google.com/apps-script/reference/drive)
- [Claude Code](https://docs.claude.com/en/docs/claude-code)
- [ChatGPT](https://openai.com/chatgpt)
- [Playwright para Python](https://playwright.dev/python/)
- [GitHub Pages](https://docs.github.com/pages)
- [Sintaxis de diagramas Mermaid](https://mermaid.js.org/)

## 16. Autoría y créditos

- **Producciones estudiantiles:** autoría de cada estudiante de la materia
  Desarrollo de aplicaciones (ciclo lectivo 2026). Son el centro del proyecto.
- **Diseño del proceso de automatización, desarrollo del portfolio y
  documentación:** Maximiliano ([@umharu](https://github.com/umharu)).
- **Herramientas de IA utilizadas como asistencia, bajo supervisión humana:**
  ChatGPT y Claude Code.

Institución: **Colegio N.º 2 D.E. 1 «Domingo Faustino Sarmiento»**.

---

<p align="center">Made with love ❤️ by <strong>maximilian0.eth</strong></p>
