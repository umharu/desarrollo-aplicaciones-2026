"""Genera el modelo de datos final que consume el sitio estático.

Combina:
  - el modelo normalizado de alumnos (scripts/comun.py), y
  - los metadatos de capturas (docs/data/capturas.json, si existen),

y produce docs/data/proyectos.json, que es lo único que lee el frontend.

El sitio no tiene backend ni base de datos: toda la información se precalcula aquí.
"""

from __future__ import annotations

import html
import json
import sys
import unicodedata
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import comun  # noqa: E402

# Orden canónico de las categorías de tags (para los botones de filtro).
CATEGORIAS = [
    "Finanzas/Egresados",
    "Deportes",
    "Educación",
    "Bienestar",
    "Comercio",
    "Seguridad",
    "Juegos",
]

PLACEHOLDER = "assets/placeholder.svg"

SVG_GH = (
    '<svg class="alumno__github-logo" viewBox="0 0 16 16" aria-hidden="true" focusable="false">'
    '<path fill="currentColor" fill-rule="evenodd" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 '
    '5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 '
    '1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 '
    '0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 012-.27c.68 0 '
    '1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 '
    '3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 '
    '.21.15.46.55.38A8.01 8.01 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>'
)

SVG_LINK = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" class="btn__icono">'
    '<path d="M7 17L17 7M17 7H8M17 7v9" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" /></svg>'
)


def _norm(texto: str) -> str:
    """Normaliza para búsqueda: minúsculas y sin acentos."""
    t = unicodedata.normalize("NFKD", texto or "")
    t = t.encode("ascii", "ignore").decode("ascii")
    return t.lower().strip()


def _esc(texto: str) -> str:
    return html.escape(texto or "", quote=True)


def construir_modelo() -> dict:
    alumnos = comun.procesar()
    capturas = comun.cargar_capturas_meta()
    curado = comun.cargar_curado()

    salida_alumnos = []
    for a in alumnos:
        producciones = []
        for prod in a["producciones"]:
            meta = capturas.get(prod["id"], {})
            cur = curado.get(prod["id"], {})
            # Los datos curados (si existen) tienen prioridad sobre lo auto-extraído.
            titulo = cur.get("titulo") or meta.get("titulo") or prod["titulo_neutral"]
            descripcion = cur.get("descripcion") or meta.get("descripcion") or ""
            codigo = cur.get("url_repo") if "url_repo" in cur else prod["codigo"]
            captura = cur.get("captura") if "captura" in cur else meta.get("captura")
            producciones.append(
                {
                    "id": prod["id"],
                    "titulo": titulo,
                    "descripcion": descripcion,
                    "tags": cur.get("tags", []),
                    "url": prod["url"],
                    "codigo": codigo,
                    "captura": captura,
                    "captura_ok": bool(meta.get("ok")),
                }
            )
        salida_alumnos.append(
            {
                "alumno": a["alumno"],
                "slug": a["slug"],
                "github_perfil": a["github_perfil"],
                "github_perfil_derivado": a["github_perfil_derivado"],
                "github": a["github"],
                "cantidad_producciones": a["cantidad_producciones"],
                "producciones": producciones,
            }
        )

    estadisticas = comun.calcular_estadisticas(alumnos)
    return {
        "titulo": "Desarrollo de aplicaciones 2026",
        "subtitulo": "Portfolio de producciones estudiantiles",
        "generado": date.today().isoformat(),
        "estadisticas": estadisticas,
        "alumnos": salida_alumnos,
    }


# --- Pre-render del HTML (para que el sitio funcione sin JavaScript) --------

def _stats_html(stats: dict) -> str:
    sub = f"{stats['github_perfiles']} perfiles · {stats['github_repos']} repos"
    return "\n".join(
        [
            '<div class="stat">',
            f'  <span class="stat__num" id="stat-alumnos" data-target="{stats["alumnos"]}">{stats["alumnos"]}</span>',
            '  <span class="stat__label">Alumnos</span>',
            "</div>",
            '<div class="stat">',
            f'  <span class="stat__num" id="stat-apps" data-target="{stats["aplicaciones"]}">{stats["aplicaciones"]}</span>',
            '  <span class="stat__label">Aplicaciones desplegadas</span>',
            "</div>",
            '<div class="stat">',
            f'  <span class="stat__num" id="stat-github" data-target="{stats["github"]}">{stats["github"]}</span>',
            '  <span class="stat__label">Enlaces de GitHub</span>',
            f'  <span class="stat__sub">{sub}</span>',
            "</div>",
            '<div class="stat">',
            '  <span class="stat__num" id="stat-ciclo">2026</span>',
            '  <span class="stat__label">Ciclo lectivo</span>',
            "</div>",
        ]
    )


def _contador_html(apps: int, alumnos: int) -> str:
    pl_p = "producción" if apps == 1 else "producciones"
    pl_a = "alumno" if alumnos == 1 else "alumnos"
    return f"<strong>{apps}</strong> {pl_p} · <strong>{alumnos}</strong> {pl_a}"


def _filtros_html(tags_presentes: set[str]) -> str:
    botones = ['<button type="button" class="filtro is-active" data-tag="">Todos</button>']
    for cat in CATEGORIAS:
        if cat in tags_presentes:
            botones.append(
                f'<button type="button" class="filtro" data-tag="{comun.slugify(cat)}">{_esc(cat)}</button>'
            )
    return "\n".join(botones)


def _tarjeta_html(prod: dict) -> str:
    titulo = prod["titulo"]
    captura = prod["captura"]
    src = captura if captura else PLACEHOLDER
    alt = (
        f"Captura de la aplicación {titulo}"
        if prod.get("captura_ok") and captura
        else f"Captura no disponible de {titulo}"
    )
    tags = prod.get("tags", [])
    tags_slug = " ".join(comun.slugify(t) for t in tags)
    pills = ""
    if tags:
        pills = (
            '<div class="tarjeta__tags">'
            + "".join(f'<span class="tag">{_esc(t)}</span>' for t in tags)
            + "</div>"
        )
    codigo_btn = ""
    if prod.get("codigo"):
        codigo_btn = (
            f'<a class="btn btn--codigo" href="{_esc(prod["codigo"])}" target="_blank" '
            f'rel="noopener noreferrer" aria-label="Ver el código fuente de {_esc(titulo)} '
            '(se abre en una pestaña nueva)">Código fuente</a>'
        )
    return "\n".join(
        [
            f'<article class="tarjeta" data-tags="{_esc(tags_slug)}"'
            f' data-titulo="{_esc(_norm(titulo))}" data-descr="{_esc(_norm(prod.get("descripcion", "")))}">',
            '  <div class="tarjeta__media">',
            f'    <img class="tarjeta__img" src="{_esc(src)}" alt="{_esc(alt)}"'
            ' loading="lazy" decoding="async" width="1440" height="900" />',
            "  </div>",
            '  <div class="tarjeta__cuerpo">',
            ("    " + pills) if pills else "",
            f'    <h3 class="tarjeta__titulo">{_esc(titulo)}</h3>',
            (f'    <p class="tarjeta__desc">{_esc(prod["descripcion"])}</p>' if prod.get("descripcion") else ""),
            '    <div class="tarjeta__acciones">',
            f'      <a class="btn btn--primario" href="{_esc(prod["url"])}" target="_blank"'
            f' rel="noopener noreferrer" aria-label="Visitar la aplicación {_esc(titulo)}'
            ' (se abre en una pestaña nueva)">Visitar aplicación ' + SVG_LINK + "</a>",
            ("      " + codigo_btn) if codigo_btn else "",
            "    </div>",
            "  </div>",
            "</article>",
        ]
    )


def _alumno_html(a: dict) -> str:
    nombre = a["alumno"]
    n = a["cantidad_producciones"]
    conteo = f"{n} producción" if n == 1 else f"{n} producciones"
    gh = ""
    if a.get("github_perfil"):
        gh = (
            f'<a class="alumno__github" href="{_esc(a["github_perfil"])}" target="_blank"'
            f' rel="noopener noreferrer" aria-label="Perfil de GitHub de {_esc(nombre)}'
            ' (se abre en una pestaña nueva)">'
            + SVG_GH
            + '<span class="alumno__github-label">Perfil de GitHub</span></a>'
        )
    tarjetas = "\n".join(_tarjeta_html(p) for p in a["producciones"])
    return "\n".join(
        [
            f'<section class="alumno" id="alumno-{a["slug"]}" data-nombre="{_esc(_norm(nombre))}" tabindex="-1">',
            '  <div class="alumno__cabecera">',
            '    <div class="alumno__identidad">',
            f'      <h2 class="alumno__nombre">{_esc(nombre)}</h2>',
            ("      " + gh) if gh else "",
            "    </div>",
            f'    <span class="alumno__conteo">{conteo}</span>',
            "  </div>",
            '  <div class="alumno__proyectos">',
            tarjetas,
            "  </div>",
            "</section>",
        ]
    )


def _reemplazar(contenido: str, ini: str, fin: str, nuevo: str) -> str:
    import re

    patron = re.compile(re.escape(ini) + r".*?" + re.escape(fin), re.DOTALL)
    reemplazo = ini + "\n" + nuevo + "\n" + fin
    nuevo_contenido, n = patron.subn(lambda _m: reemplazo, contenido)
    if n == 0:
        raise ValueError(f"No se encontraron los marcadores {ini} ... {fin} en index.html")
    return nuevo_contenido


def escribir_html(modelo: dict) -> None:
    """Inyecta estadísticas, contador, filtros y galería en docs/index.html.

    Así la página se ve completa con JavaScript desactivado; el JS queda como
    mejora (búsqueda y filtros).
    """
    index = comun.DIR_DOCS / "index.html"
    contenido = index.read_text(encoding="utf-8")

    stats = modelo["estadisticas"]
    alumnos = modelo["alumnos"]

    tags_presentes = {t for a in alumnos for p in a["producciones"] for t in p.get("tags", [])}
    galeria = "\n".join(_alumno_html(a) for a in alumnos)

    contenido = _reemplazar(contenido, "<!-- STATS:INICIO -->", "<!-- STATS:FIN -->", _stats_html(stats))
    contenido = _reemplazar(
        contenido, "<!-- CONTADOR:INICIO -->", "<!-- CONTADOR:FIN -->",
        _contador_html(stats["aplicaciones"], stats["alumnos"]),
    )
    contenido = _reemplazar(contenido, "<!-- FILTROS:INICIO -->", "<!-- FILTROS:FIN -->", _filtros_html(tags_presentes))
    contenido = _reemplazar(contenido, "<!-- GALERIA:INICIO -->", "<!-- GALERIA:FIN -->", galeria)

    index.write_text(contenido, encoding="utf-8")


def main() -> None:
    comun.DIR_DATOS_WEB.mkdir(parents=True, exist_ok=True)
    modelo = construir_modelo()
    with comun.ARCHIVO_PORTFOLIO.open("w", encoding="utf-8") as fh:
        json.dump(modelo, fh, ensure_ascii=False, indent=2)
    escribir_html(modelo)

    stats = modelo["estadisticas"]
    capturas_ok = sum(
        1 for a in modelo["alumnos"] for p in a["producciones"] if p["captura_ok"]
    )
    print(f"Datos del portfolio escritos en: {comun.ARCHIVO_PORTFOLIO}")
    print(
        f"  Alumnos: {stats['alumnos']} | Aplicaciones: {stats['aplicaciones']} | "
        f"Enlaces GitHub: {stats['github']} | Capturas OK: {capturas_ok}/{stats['aplicaciones']}"
    )


if __name__ == "__main__":
    main()
