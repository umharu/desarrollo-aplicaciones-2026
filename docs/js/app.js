/* =========================================================================
   Desarrollo de aplicaciones 2026 — Portfolio
   Lógica del sitio estático: carga de datos, estadísticas, galería y buscador.
   No hay backend: todo se lee de data/proyectos.json (generado por los scripts).
   ========================================================================= */

(() => {
  "use strict";

  const PLACEHOLDER = "assets/placeholder.svg";

  const $ = (sel, ctx = document) => ctx.querySelector(sel);

  const galeria = $("#galeria");
  const inputBusqueda = $("#busqueda");
  const contador = $("#contador");
  const sinResultados = $("#sin-resultados");
  const tplAlumno = $("#tpl-alumno");
  const tplProyecto = $("#tpl-proyecto");

  let alumnos = [];

  // --- Utilidades --------------------------------------------------------

  const normalizar = (txt) =>
    (txt || "")
      .toString()
      .toLowerCase()
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "");

  function animarConteo(el, destino) {
    const duracion = 900;
    const inicio = performance.now();
    const prefiereQuieto = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefiereQuieto || destino === 0) {
      el.textContent = String(destino);
      return;
    }
    const paso = (ahora) => {
      const t = Math.min((ahora - inicio) / duracion, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      el.textContent = String(Math.round(destino * eased));
      if (t < 1) requestAnimationFrame(paso);
    };
    requestAnimationFrame(paso);
  }

  function pintarEstadisticas(stats) {
    animarConteo($("#stat-alumnos"), stats.alumnos);
    animarConteo($("#stat-apps"), stats.aplicaciones);
    animarConteo($("#stat-github"), stats.github);
    $("#stat-ciclo").textContent = String(stats.ciclo);
  }

  // --- Construcción de tarjetas -----------------------------------------

  function crearProyecto(prod) {
    const nodo = tplProyecto.content.cloneNode(true);
    const img = $(".tarjeta__img", nodo);
    const titulo = prod.titulo || "Aplicación web";

    img.src = prod.captura ? prod.captura : PLACEHOLDER;
    img.alt = prod.captura
      ? `Captura de la aplicación ${titulo}`
      : `Captura no disponible de ${titulo}`;
    // Fallback si la imagen no carga por cualquier motivo.
    img.addEventListener("error", () => {
      if (img.src.indexOf(PLACEHOLDER) === -1) {
        img.src = PLACEHOLDER;
        img.alt = `Captura no disponible de ${titulo}`;
      }
    });

    $(".tarjeta__titulo", nodo).textContent = titulo;

    const desc = $(".tarjeta__desc", nodo);
    if (prod.descripcion) {
      desc.textContent = prod.descripcion;
    } else {
      desc.remove();
    }

    const btnApp = $(".btn--primario", nodo);
    btnApp.href = prod.url;
    btnApp.setAttribute("aria-label", `Visitar la aplicación ${titulo} (se abre en una pestaña nueva)`);

    const btnCodigo = $(".btn--codigo", nodo);
    if (prod.codigo) {
      btnCodigo.href = prod.codigo;
      btnCodigo.hidden = false;
      btnCodigo.setAttribute("aria-label", `Ver el código fuente de ${titulo} (se abre en una pestaña nueva)`);
    } else {
      btnCodigo.remove();
    }

    return nodo;
  }

  function crearAlumno(alumno) {
    const nodo = tplAlumno.content.cloneNode(true);
    const seccion = $(".alumno", nodo);
    seccion.id = `alumno-${alumno.slug}`;

    $(".alumno__nombre", nodo).textContent = alumno.alumno;

    const gh = $(".alumno__github", nodo);
    const ghLabel = $(".alumno__github-label", nodo);
    if (alumno.github_perfil) {
      gh.href = alumno.github_perfil;
      ghLabel.textContent = "Perfil de GitHub";
      gh.setAttribute("aria-label", `Perfil de GitHub de ${alumno.alumno} (se abre en una pestaña nueva)`);
    } else if (alumno.github && alumno.github.length) {
      const repo = alumno.github[0];
      gh.href = repo.url;
      ghLabel.textContent = "Código en GitHub";
      gh.setAttribute("aria-label", `Código en GitHub de ${alumno.alumno} (se abre en una pestaña nueva)`);
    } else {
      gh.remove();
    }

    const n = alumno.cantidad_producciones;
    $(".alumno__conteo", nodo).textContent = `${n} ${n === 1 ? "producción" : "producciones"}`;

    const cont = $(".alumno__proyectos", nodo);
    alumno.producciones.forEach((prod) => cont.appendChild(crearProyecto(prod)));

    return nodo;
  }

  // --- Render + filtrado -------------------------------------------------

  function filtrar(termino) {
    const q = normalizar(termino.trim());
    if (!q) return alumnos;
    return alumnos
      .map((a) => {
        const coincideAlumno = normalizar(a.alumno).includes(q);
        const prods = coincideAlumno
          ? a.producciones
          : a.producciones.filter(
              (p) =>
                normalizar(p.titulo).includes(q) ||
                normalizar(p.descripcion).includes(q)
            );
        if (!coincideAlumno && prods.length === 0) return null;
        return { ...a, producciones: prods, cantidad_producciones: prods.length };
      })
      .filter(Boolean);
  }

  function render(lista) {
    galeria.innerHTML = "";
    const frag = document.createDocumentFragment();
    lista.forEach((a) => frag.appendChild(crearAlumno(a)));
    galeria.appendChild(frag);

    const totalAlumnos = lista.length;
    const totalProy = lista.reduce((s, a) => s + a.cantidad_producciones, 0);
    sinResultados.hidden = totalAlumnos !== 0;

    if (totalAlumnos === 0) {
      contador.textContent = "";
    } else {
      contador.innerHTML =
        `<strong>${totalProy}</strong> ${totalProy === 1 ? "producción" : "producciones"}` +
        ` · <strong>${totalAlumnos}</strong> ${totalAlumnos === 1 ? "alumno" : "alumnos"}`;
    }
  }

  function debounce(fn, ms = 120) {
    let id;
    return (...args) => {
      clearTimeout(id);
      id = setTimeout(() => fn(...args), ms);
    };
  }

  // --- Inicio ------------------------------------------------------------

  async function iniciar() {
    try {
      const resp = await fetch("data/proyectos.json", { cache: "no-cache" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      alumnos = data.alumnos || [];
      pintarEstadisticas(data.estadisticas || {});
      render(alumnos);

      inputBusqueda.addEventListener(
        "input",
        debounce((e) => render(filtrar(e.target.value)))
      );
    } catch (err) {
      galeria.innerHTML =
        `<p class="sin-resultados">No se pudieron cargar las producciones. ` +
        `Si estás viendo esto desde el sistema de archivos, iniciá un servidor local ` +
        `(por ejemplo <code>python3 -m http.server --directory docs</code>).</p>`;
      console.error("Error al cargar los datos del portfolio:", err);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
