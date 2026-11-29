# Extracción de producciones desde Google Classroom

Guía para reproducir, desde cero y con otra cuenta de Google, la extracción
automática de los enlaces de GitHub y Vercel que los estudiantes publicaron en
el tablón de Google Classroom.

> **Nota sobre los archivos de esta carpeta.**
> [`Codigo.gs`](./Codigo.gs) y [`appsscript.json`](./appsscript.json) son el
> **script original** de Google Apps Script utilizado para la extracción. La
> única modificación es la **redacción del ID real del curso**, reemplazado por
> la constante `courseId = "TU_ID_DEL_CURSO"` por motivos de privacidad.

## Requisitos

- Una cuenta de Google con rol de **docente** en el curso de Classroom.
- Acceso a [Google Apps Script](https://script.google.com/).
- Permisos para habilitar la **Google Classroom API** como servicio avanzado.

## Por qué Google Apps Script (y no un cliente OAuth en Python)

Apps Script se ejecuta **dentro de la sesión de la cuenta institucional** ya
autorizada para Classroom. Esto evita tener que registrar una app en Google
Cloud, gestionar `client_id`/`client_secret`, manejar el flujo de consentimiento
OAuth y almacenar tokens de actualización de forma segura. Para una extracción
puntual y supervisada por el docente, Apps Script reduce drásticamente la
fricción de autenticación.

## Paso 1 — Crear el proyecto y habilitar la API

1. Entrar a <https://script.google.com/> con la cuenta de Classroom.
2. **Nuevo proyecto**.
3. Panel izquierdo → **Servicios** (ícono `+`).
4. Agregar **Google Classroom API**.
5. Versión **v1**, identificador del servicio **`Classroom`**.

## Paso 2 — Configurar permisos OAuth

Reemplazar el manifiesto por el de [`appsscript.json`](./appsscript.json). Los
alcances utilizados:

| Scope | Finalidad |
|---|---|
| `classroom.courses.readonly` | Listar cursos y obtener el ID del curso. |
| `classroom.rosters.readonly` | Leer el listado de estudiantes matriculados. |
| `classroom.announcements.readonly` | Leer las publicaciones del tablón. |
| `drive` | Crear el archivo JSON exportado en Google Drive. |

Los tres permisos de Classroom son de **solo lectura**. El permiso de Drive se
usa únicamente para **escribir** el archivo de salida.

> En una primera versión se incluyó también el permiso de *coursework*
> (actividades), pero se eliminó: la fuente definitiva de datos resultó ser el
> **tablón** (announcements), no las entregas de tareas.

## Paso 3 — Obtener el ID del curso

Ejecutar la función `listarCursos()` una vez y copiar el ID del curso desde el
registro (`Ver → Registros`). Cargar ese ID en la constante `TU_ID_DEL_CURSO`
de [`Codigo.gs`](./Codigo.gs).

> El ID real del curso **no** debe versionarse ni publicarse.

## Paso 4 — Fuente de datos: tablón, no tareas

Classroom distingue varios tipos de contenido:

| Tipo | Método de la API | ¿Se usó aquí? |
|---|---|---|
| Actividades / Entregas | `Courses.CourseWork.list()` | No (devolvía 0 resultados) |
| Materiales | `Courses.CourseWorkMaterials.list()` | No |
| **Publicaciones del tablón** | `Courses.Announcements.list()` | **Sí** |

Los estudiantes compartieron sus enlaces como **publicaciones del tablón**, por
lo que la consulta correcta es `Announcements.list()`.

> La API estándar **no** expone los comentarios de las publicaciones del tablón;
> por eso la extracción se basa en el texto de la publicación y en sus materiales
> adjuntos de tipo enlace.

## Paso 5 — Ejecutar la extracción

Ejecutar `extraerProducciones()`. En la primera ejecución Google pedirá
**autorizar** los permisos. El script:

1. Recupera estudiantes (`Courses.Students.list`, con paginación).
2. Recupera publicaciones del tablón (`Courses.Announcements.list`, con paginación).
3. Relaciona cada publicación con su autor (`creatorUserId`).
4. Filtra por la ventana de fechas configurada.
5. Extrae enlaces de `github.com` y `*.vercel.app` (del texto y de los adjuntos).
6. Normaliza URLs, elimina duplicados y agrupa por alumno.
7. Abrevia nombres (`givenName` + inicial de `familyName`).
8. Ordena alfabéticamente.
9. Exporta el JSON a Google Drive.
10. Imprime verificaciones (cantidades, longitud, `JSON.parse`).

## Paso 6 — Descargar y revisar

Descargar el archivo JSON desde Google Drive. **Revisar manualmente** los datos
antes de usarlos (ver el apartado de revisión humana en el README principal):
corregir abreviaturas, quitar duplicados y completar enlaces no detectados.

El formato de salida coincide con
[`../ejemplos/producciones-ejemplo.json`](../ejemplos/producciones-ejemplo.json).

## Privacidad

- No se exportan correos, calificaciones ni identificadores institucionales.
- El `userId` se usa sólo internamente para relacionar publicación ↔ autor.
- Los nombres se publican abreviados (nombre + inicial del apellido).
- El ID real del curso no se incluye en el código versionado.
