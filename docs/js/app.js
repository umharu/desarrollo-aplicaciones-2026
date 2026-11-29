/* =========================================================================
   Desarrollo de aplicaciones 2026 — Portfolio
   Mejora progresiva: el HTML ya viene renderizado desde el build. Este script
   sólo agrega comportamiento (animación de contadores, búsqueda y filtros).
   Con JavaScript desactivado, la página se ve completa y todos los proyectos
   quedan visibles.
   ========================================================================= */

(() => {
  "use strict";

  const PLACEHOLDER = "assets/placeholder.svg";
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));

  const normalizar = (t) =>
    (t || "")
      .toString()
      .toLowerCase()
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .trim();

  // --- Animación de los números de las estadísticas ---------------------

  function animarContadores() {
    const quieto = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    $$(".stat__num[data-target]").forEach((el) => {
      const destino = parseInt(el.dataset.target, 10) || 0;
      if (quieto || destino === 0) {
        el.textContent = String(destino);
        return;
      }
      const dur = 900;
      const inicio = performance.now();
      const paso = (ahora) => {
        const t = Math.min((ahora - inicio) / dur, 1);
        el.textContent = String(Math.round(destino * (1 - Math.pow(1 - t, 3))));
        if (t < 1) requestAnimationFrame(paso);
      };
      requestAnimationFrame(paso);
    });
  }

  // --- Fallback de imágenes ---------------------------------------------

  function wireImagenes() {
    $$(".tarjeta__img").forEach((img) => {
      img.addEventListener("error", () => {
        if (img.src.indexOf(PLACEHOLDER) === -1) img.src = PLACEHOLDER;
      });
    });
  }

  // --- Búsqueda + filtros ------------------------------------------------

  const secciones = $$(".alumno");
  const contador = $("#contador");
  const sinResultados = $("#sin-resultados");
  const input = $("#busqueda");
  const filtros = $("#filtros");

  let query = "";
  let tag = "";

  function aplicar() {
    let alumnosVisibles = 0;
    let proyVisibles = 0;

    secciones.forEach((sec) => {
      const nombre = sec.dataset.nombre || "";
      const nombreCoincide = query === "" || nombre.includes(query);
      let algunaVisible = false;

      $$(".tarjeta", sec).forEach((card) => {
        const tags = (card.dataset.tags || "").split(/\s+/).filter(Boolean);
        const coincideTag = tag === "" || tags.includes(tag);
        const coincideTexto =
          query === "" ||
          nombreCoincide ||
          (card.dataset.titulo || "").includes(query) ||
          (card.dataset.descr || "").includes(query);
        const visible = coincideTag && coincideTexto;
        card.hidden = !visible;
        if (visible) {
          algunaVisible = true;
          proyVisibles++;
        }
      });

      sec.hidden = !algunaVisible;
      if (algunaVisible) alumnosVisibles++;
    });

    if (alumnosVisibles === 0) {
      contador.textContent = "";
      sinResultados.hidden = false;
    } else {
      sinResultados.hidden = true;
      const pP = proyVisibles === 1 ? "producción" : "producciones";
      const pA = alumnosVisibles === 1 ? "alumno" : "alumnos";
      contador.innerHTML =
        `<strong>${proyVisibles}</strong> ${pP} · <strong>${alumnosVisibles}</strong> ${pA}`;
    }
  }

  function debounce(fn, ms = 120) {
    let id;
    return (...a) => {
      clearTimeout(id);
      id = setTimeout(() => fn(...a), ms);
    };
  }

  function wireBusqueda() {
    if (input) {
      input.addEventListener(
        "input",
        debounce((e) => {
          query = normalizar(e.target.value);
          aplicar();
        })
      );
    }
    if (filtros) {
      filtros.addEventListener("click", (e) => {
        const btn = e.target.closest(".filtro");
        if (!btn) return;
        tag = btn.dataset.tag || "";
        $$(".filtro", filtros).forEach((b) =>
          b.classList.toggle("is-active", b === btn)
        );
        aplicar();
      });
    }
  }

  // --- Inicio ------------------------------------------------------------

  function iniciar() {
    animarContadores();
    wireImagenes();
    wireBusqueda();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
