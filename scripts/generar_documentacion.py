"""Genera la documentación del repositorio a partir de los datos procesados.

Produce:
  - README.md principal (presentación, objetivos, estadísticas, índice de alumnos,
    tabla de producciones e instrucciones de uso).
  - proyectos/<slug>/README.md por alumno, con sus producciones y capturas.

La documentación se regenera de forma determinista; no se edita a mano.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import comun  # noqa: E402
from generar_portfolio import construir_modelo  # noqa: E402


def _ruta_captura_relativa(captura: str | None, profundidad: int) -> str | None:
    """Convierte 'assets/capturas/x.webp' (relativo a docs/) a una ruta usable
    desde proyectos/<slug>/README.md."""
    if not captura:
        return None
    return "../" * profundidad + f"docs/{captura}"


def _enlace_github_alumno(alumno: dict) -> str:
    """Texto markdown con el/los enlaces de GitHub del alumno."""
    partes = []
    for g in alumno["github"]:
        etiqueta = "Perfil de GitHub" if g["tipo"] == "perfil" else f"Código: {g.get('repo', 'repositorio')}"
        partes.append(f"[{etiqueta}]({g['url']})")
    return " · ".join(partes) if partes else "—"


def generar_readme_alumno(alumno: dict) -> str:
    nombre = alumno["alumno"]
    lineas = [
        f"# {nombre}",
        "",
        "> Producciones del ciclo lectivo 2026 — materia **Desarrollo de aplicaciones**.",
        "",
        f"- **GitHub:** {_enlace_github_alumno(alumno)}",
        f"- **Producciones:** {alumno['cantidad_producciones']}",
        "",
        "---",
        "",
    ]
    for n, prod in enumerate(alumno["producciones"], start=1):
        lineas.append(f"## {n}. {prod['titulo']}")
        lineas.append("")
        captura = _ruta_captura_relativa(prod["captura"], profundidad=2)
        if captura:
            lineas.append(f"![Captura de {prod['titulo']}]({captura})")
            lineas.append("")
        else:
            lineas.append("_Captura no disponible._")
            lineas.append("")
        if prod["descripcion"]:
            lineas.append(prod["descripcion"])
            lineas.append("")
        lineas.append(f"- 🔗 **Aplicación:** [{prod['url']}]({prod['url']})")
        if prod["codigo"]:
            lineas.append(f"- 💻 **Código fuente:** [{prod['codigo']}]({prod['codigo']})")
        lineas.append("")
    lineas.append("---")
    lineas.append("")
    lineas.append("<p align=\"center\">Made with love ❤️ by <strong>maximilian0.eth</strong></p>")
    lineas.append("")
    return "\n".join(lineas)


def generar_readme_principal(alumnos: list[dict], stats: dict) -> str:
    l = [
        "# Desarrollo de aplicaciones 2026",
        "",
        "### Portfolio de producciones estudiantiles",
        "",
        "Repositorio que reúne y documenta las aplicaciones web desarrolladas por los",
        "estudiantes de la materia **Desarrollo de aplicaciones** (nivel secundario)",
        "durante el ciclo lectivo 2026.",
        "",
        "El proyecto pone en valor el **aprendizaje**, la **creatividad**, la",
        "**resolución de problemas** y el desarrollo de aplicaciones reales mediante",
        "herramientas digitales, desde la idea hasta el despliegue en producción.",
        "",
        "### 🌐 Sitio en vivo",
        "",
        "**https://umharu.github.io/desarrollo-aplicaciones-2026/**",
        "",
        "## 🎯 Objetivos",
        "",
        "- Visibilizar y celebrar el trabajo realizado por cada estudiante.",
        "- Ofrecer un acceso ordenado a las aplicaciones desplegadas y a su código.",
        "- Documentar las producciones de forma clara, accesible y mantenible.",
        "- Promover una cultura de portfolio profesional desde la escuela secundaria.",
        "",
        "## 📊 Estadísticas generales",
        "",
        "| Alumnos | Aplicaciones desplegadas | Enlaces de GitHub | Ciclo lectivo |",
        "|:-------:|:------------------------:|:-----------------:|:-------------:|",
        f"| {stats['alumnos']} | {stats['aplicaciones']} | {stats['github']} | {stats['ciclo']} |",
        "",
        "## 👥 Índice de alumnos",
        "",
    ]
    for a in alumnos:
        n = a["cantidad_producciones"]
        etiqueta = "producción" if n == 1 else "producciones"
        l.append(
            f"- [{a['alumno']}](proyectos/{a['slug']}/README.md) — {n} {etiqueta}"
        )
    l += [
        "",
        "## 🗂️ Tabla de producciones",
        "",
        "| Alumno | Proyecto | Aplicación | Código fuente |",
        "|--------|----------|------------|---------------|",
    ]
    for a in alumnos:
        for prod in a["producciones"]:
            codigo = f"[ver]({prod['codigo']})" if prod["codigo"] else "—"
            titulo = prod["titulo"].replace("|", "\\|")
            l.append(
                f"| {a['alumno']} | {titulo} | [abrir]({prod['url']}) | {codigo} |"
            )
    l += [
        "",
        "## 🔗 Enlaces",
        "",
        "Cada estudiante cuenta con su perfil o repositorio de GitHub y una o más",
        "aplicaciones desplegadas en Vercel. El detalle completo, con capturas, está",
        "en el README individual de cada alumno (ver índice) y en el portfolio web.",
        "",
        "## 💻 Cómo visualizar el portfolio",
        "",
        "El portfolio ya está publicado en **GitHub Pages**:",
        "",
        "👉 **https://umharu.github.io/desarrollo-aplicaciones-2026/**",
        "",
        "El sitio es estático (HTML, CSS y JavaScript) y vive en la carpeta `docs/`.",
        "",
        "### Localmente",
        "",
        "```bash",
        "python3 -m http.server 8000 --directory docs",
        "# luego abrir http://localhost:8000",
        "```",
        "",
        "### Regenerar el portfolio",
        "",
        "Cuando se agreguen o modifiquen producciones en el archivo de datos de origen:",
        "",
        "```bash",
        "python3 -m venv .venv && source .venv/bin/activate",
        "pip install -r requirements.txt",
        "playwright install chromium",
        "",
        "python scripts/capturar_webs.py         # capturas (usa --force para rehacer)",
        "python scripts/generar_portfolio.py     # datos del sitio (docs/data/proyectos.json)",
        "python scripts/generar_documentacion.py # README principal y por alumno",
        "```",
        "",
        "## 🔒 Privacidad",
        "",
        "- Sólo se publica el **nombre de pila y la inicial del apellido** de cada estudiante.",
        "- No se publican correos, identificadores institucionales ni credenciales.",
        "- No se modifican ni se copian íntegramente los repositorios originales.",
        "- Se conserva la autoría original de cada producción.",
        "",
        "## 🗂️ Estructura del proyecto",
        "",
        "```",
        "desarrollo-aplicaciones-2026/",
        "├── README.md                 ← este archivo (generado)",
        "├── CLAUDE.md                 ← contexto y convenciones del proyecto",
        "├── requirements.txt",
        "├── scripts/                  ← automatización (capturas, portfolio, docs)",
        "├── proyectos/                ← un README por alumno (generado)",
        "└── docs/                     ← sitio estático para GitHub Pages",
        "    ├── index.html",
        "    ├── css/styles.css",
        "    ├── js/app.js",
        "    ├── data/proyectos.json   ← datos derivados (generado)",
        "    └── assets/capturas/      ← capturas de las aplicaciones",
        "```",
        "",
        "---",
        "",
        "<p align=\"center\">Made with love ❤️ by <strong>maximilian0.eth</strong></p>",
        "",
    ]
    return "\n".join(l)


def main() -> None:
    modelo = construir_modelo()
    alumnos = modelo["alumnos"]
    stats = modelo["estadisticas"]

    # README principal.
    readme = generar_readme_principal(alumnos, stats)
    (comun.RAIZ / "README.md").write_text(readme, encoding="utf-8")
    print("README.md principal generado.")

    # README por alumno.
    comun.DIR_PROYECTOS.mkdir(parents=True, exist_ok=True)
    for a in alumnos:
        carpeta = comun.DIR_PROYECTOS / a["slug"]
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "README.md").write_text(generar_readme_alumno(a), encoding="utf-8")
    print(f"READMEs individuales generados: {len(alumnos)} en proyectos/")


if __name__ == "__main__":
    main()
