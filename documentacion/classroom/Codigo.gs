/**
 * ============================================================================
 *  EXTRACTOR DE PRODUCCIONES — Google Classroom  →  JSON
 *  Proyecto: Desarrollo de aplicaciones 2026
 * ============================================================================
 *
 *  Script original de Google Apps Script utilizado para la extracción.
 *
 *  PRIVACIDAD: el ID real del curso fue reemplazado por la constante
 *  `courseId = "TU_ID_DEL_CURSO"`. Cargar el ID real sólo en la copia privada,
 *  nunca en el repositorio.
 *
 *  Servicio avanzado requerido: Google Classroom API (v1), identificador
 *  "Classroom" (ver appsscript.json).
 * ============================================================================
 */

function extraerProducciones() {

  // ==========================================
  // CONFIGURACION
  // ==========================================

  // Reemplazar por el ID real del curso. NO versionar el ID verdadero.
  const courseId = "TU_ID_DEL_CURSO";

  const fechaInicio = new Date(
    "2026-09-17T00:00:00-03:00"
  );

  const fechaFin = new Date(
    "2026-12-01T00:00:00-03:00"
  );

  const nombreArchivo = "producciones-final-2026.json";

  const alumnos = {};

  let pageToken;

  // ==========================================
  // 1. OBTENER ALUMNOS DEL CURSO
  // ==========================================

  console.log("Obteniendo alumnos del curso...");

  do {

    const respuesta = Classroom.Courses.Students.list(
      courseId,
      {
        pageSize: 100,
        pageToken: pageToken
      }
    );

    for (const estudiante of respuesta.students || []) {

      const perfil = estudiante.profile || {};
      const nombrePerfil = perfil.name || {};

      // Obtener el primer nombre
      const nombre = (nombrePerfil.givenName || "")
        .trim()
        .split(/\s+/)[0];

      // Obtener la inicial del apellido
      const apellido = (nombrePerfil.familyName || "")
        .trim();

      const inicial = apellido
        ? apellido.charAt(0).toUpperCase() + "."
        : "";

      const nombreAbreviado =
        `${nombre} ${inicial}`.trim() ||
        "Nombre por revisar";

      alumnos[estudiante.userId] = {
        alumno: nombreAbreviado,
        github: [],
        vercel: []
      };

    }

    pageToken = respuesta.nextPageToken;

  } while (pageToken);

  console.log(
    "Alumnos encontrados: " +
    Object.keys(alumnos).length
  );

  // ==========================================
  // 2. OBTENER PUBLICACIONES DEL TABLON
  // ==========================================

  console.log("Consultando publicaciones del tablon...");

  pageToken = undefined;

  let publicacionesProcesadas = 0;

  do {

    const respuesta =
      Classroom.Courses.Announcements.list(
        courseId,
        {
          pageSize: 100,
          pageToken: pageToken
        }
      );

    for (const publicacion of respuesta.announcements || []) {

      const fecha = new Date(
        publicacion.creationTime
      );

      // Filtrar por fecha
      if (fecha < fechaInicio || fecha >= fechaFin) {
        continue;
      }

      const userId = publicacion.creatorUserId;

      // Ignorar publicaciones que no sean de alumnos
      if (!alumnos[userId]) {
        continue;
      }

      publicacionesProcesadas++;

      const texto = publicacion.text || "";

      // ==========================================
      // 3. EXTRAER ENLACES
      // ==========================================

      let enlaces = texto.match(
        /(?:https?:\/\/)?(?:www\.)?github\.com\/[^\s<>"']+|(?:https?:\/\/)?(?:[\w-]+\.)+vercel\.app(?:[/?#][^\s<>"']*)?/gi
      ) || [];

      // Obtener enlaces adjuntos
      for (const material of publicacion.materials || []) {

        if (material.link && material.link.url) {

          enlaces.push(material.link.url);

        }

      }

      // ==========================================
      // 4. NORMALIZAR Y CLASIFICAR ENLACES
      // ==========================================

      for (let enlace of enlaces) {

        enlace = enlace
          .trim()
          .replace(/[.,;)\]]+$/, "");

        if (!/^https?:\/\//i.test(enlace)) {

          enlace = "https://" + enlace;

        }

        // Enlaces de GitHub
        if (
          /^https?:\/\/(?:www\.)?github\.com\//i
            .test(enlace)
        ) {

          alumnos[userId].github.push(enlace);

        }

        // Enlaces de Vercel
        else if (
          /^https?:\/\/(?:[\w-]+\.)+vercel\.app(?=[:/?#]|$)/i
            .test(enlace)
        ) {

          alumnos[userId].vercel.push(enlace);

        }

      }

    }

    pageToken = respuesta.nextPageToken;

  } while (pageToken);

  console.log(
    "Publicaciones procesadas: " +
    publicacionesProcesadas
  );

  // ==========================================
  // 5. ELIMINAR DUPLICADOS
  // ==========================================

  const resultados = Object.values(alumnos).map(a => ({

    alumno: a.alumno,

    github: [...new Set(a.github)],

    vercel: [...new Set(a.vercel)]

  }));

  // Ordenar alfabeticamente
  resultados.sort((a, b) =>
    a.alumno.localeCompare(b.alumno, "es")
  );

  // ==========================================
  // 6. GENERAR ESTADISTICAS
  // ==========================================

  const completos = resultados.filter(a =>
    a.github.length > 0 &&
    a.vercel.length > 0
  );

  const sinGithub = resultados.filter(a =>
    a.github.length === 0
  );

  const sinVercel = resultados.filter(a =>
    a.vercel.length === 0
  );

  const sinEnlaces = resultados.filter(a =>
    a.github.length === 0 &&
    a.vercel.length === 0
  );

  console.log("==============================");
  console.log("DESARROLLO DE APLICACIONES 2026");
  console.log("==============================");

  console.log(
    "Total de alumnos: " + resultados.length
  );

  console.log(
    "Con ambos enlaces: " + completos.length
  );

  console.log(
    "Sin GitHub detectado: " + sinGithub.length
  );

  console.log(
    "Sin Vercel detectado: " + sinVercel.length
  );

  console.log(
    "Sin enlaces detectados: " + sinEnlaces.length
  );

  console.log("=== ALUMNOS SIN GITHUB ===");

  sinGithub.forEach(a =>
    console.log(a.alumno)
  );

  console.log("=== ALUMNOS SIN VERCEL ===");

  sinVercel.forEach(a =>
    console.log(a.alumno)
  );

  // Detectar nombres abreviados repetidos
  const nombres = new Set();

  for (const alumno of resultados) {

    if (nombres.has(alumno.alumno)) {

      console.log(
        "AVISO: Nombre abreviado repetido: " +
        alumno.alumno
      );

    }

    nombres.add(alumno.alumno);

  }

  // ==========================================
  // 7. VALIDAR Y GENERAR JSON
  // ==========================================

  if (resultados.length === 0) {

    throw new Error(
      "No se encontraron alumnos para exportar."
    );

  }

  const totalEnlaces = resultados.reduce(
    (total, alumno) =>
      total + alumno.github.length + alumno.vercel.length,
    0
  );

  if (totalEnlaces === 0) {

    throw new Error(
      "No se encontraron enlaces de GitHub ni Vercel."
    );

  }

  const json = JSON.stringify(
    resultados,
    null,
    2
  );

  // Validar estructura JSON
  JSON.parse(json);

  console.log("==============================");
  console.log("DATOS PARA EXPORTAR");
  console.log("==============================");

  console.log(
    "Alumnos a exportar: " + resultados.length
  );

  console.log(
    "Total de enlaces: " + totalEnlaces
  );

  console.log(
    "Longitud del JSON: " + json.length
  );

  // Imprimir JSON como respaldo
  console.log("=== INICIO JSON ===");

  console.log(json);

  console.log("=== FIN JSON ===");

  // ==========================================
  // 8. CREAR ARCHIVO MEDIANTE BLOB
  // ==========================================

  const blob = Utilities.newBlob(
    json,
    "application/json",
    nombreArchivo
  );

  const bytesOriginales = blob.getBytes().length;

  console.log(
    "Tamaño del Blob: " + bytesOriginales + " bytes"
  );

  if (bytesOriginales === 0) {

    throw new Error(
      "El Blob generado esta vacio."
    );

  }

  const archivo = DriveApp.createFile(blob);

  // ==========================================
  // 9. VERIFICAR ARCHIVO GUARDADO
  // ==========================================

  const contenidoGuardado = archivo
    .getBlob()
    .getDataAsString("UTF-8");

  if (contenidoGuardado !== json) {

    throw new Error(
      "El contenido guardado no coincide con el JSON original."
    );

  }

  const datosVerificados = JSON.parse(
    contenidoGuardado
  );

  console.log("==============================");
  console.log("EXPORTACION COMPLETADA");
  console.log("==============================");

  console.log(
    "Archivo: " + archivo.getName()
  );

  console.log(
    "Tamaño: " + archivo.getSize() + " bytes"
  );

  console.log(
    "Alumnos verificados: " + datosVerificados.length
  );

  console.log(
    "Contenido verificado correctamente."
  );

  console.log(
    "URL del archivo: " + archivo.getUrl()
  );

  console.log(
    "Descarga directa: " +
    "https://drive.google.com/uc?export=download&id=" +
    archivo.getId()
  );

  console.log("==============================");

}
