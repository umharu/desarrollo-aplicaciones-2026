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


SITIO = "https://umharu.github.io/desarrollo-aplicaciones-2026/"

# Marcadores del bloque de estadísticas que este script mantiene dentro del
# README.md (de autoría manual). El resto del README no se toca.
MARCADOR_INICIO = "<!-- ESTADISTICAS:INICIO (generado por scripts/generar_documentacion.py) -->"
MARCADOR_FIN = "<!-- ESTADISTICAS:FIN -->"


def bloque_estadisticas(stats: dict) -> str:
    """Tabla de estadísticas actuales, calculada desde los datos del repo."""
    return "\n".join(
        [
            MARCADOR_INICIO,
            "",
            "| Alumnos | Aplicaciones desplegadas | Enlaces de GitHub | Ciclo lectivo |",
            "|:-------:|:------------------------:|:-----------------:|:-------------:|",
            f"| {stats['alumnos']} | {stats['aplicaciones']} |"
            f" {stats['github']} | {stats['ciclo']} |",
            "",
            MARCADOR_FIN,
        ]
    )


def actualizar_estadisticas_readme(stats: dict) -> bool:
    """Actualiza en el README el bloque entre los marcadores de estadísticas.

    No modifica ninguna otra parte del README. Devuelve True si pudo actualizar.
    """
    readme = comun.RAIZ / "README.md"
    if not readme.exists():
        return False
    texto = readme.read_text(encoding="utf-8")
    if MARCADOR_INICIO not in texto or MARCADOR_FIN not in texto:
        return False
    antes = texto.split(MARCADOR_INICIO)[0]
    despues = texto.split(MARCADOR_FIN)[1]
    nuevo = antes + bloque_estadisticas(stats) + despues
    readme.write_text(nuevo, encoding="utf-8")
    return True


def generar_catalogo(alumnos: list[dict], stats: dict) -> str:
    """Catálogo completo de producciones estudiantiles (PRODUCCIONES.md).

    Documento generado automáticamente a partir de los datos del repositorio.
    La narrativa técnica del proyecto vive en el README.md principal.
    """
    l = [
        "# Catálogo de producciones estudiantiles — 2026",
        "",
        "> Listado completo generado automáticamente a partir de los datos del",
        "> repositorio. Para la documentación técnica del proyecto, ver el",
        "> [README principal](README.md).",
        "",
        f"🌐 **Portfolio en vivo:** {SITIO}",
        "",
        "## Estadísticas generales",
        "",
        "| Alumnos | Aplicaciones desplegadas | Enlaces de GitHub | Ciclo lectivo |",
        "|:-------:|:------------------------:|:-----------------:|:-------------:|",
        f"| {stats['alumnos']} | {stats['aplicaciones']} | {stats['github']} | {stats['ciclo']} |",
        "",
        "## Índice de alumnos",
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
        "> Cada estudiante cuenta con su perfil o repositorio de GitHub y una o más",
        "> aplicaciones desplegadas en Vercel. El detalle, con capturas, está en el",
        "> README individual de cada alumno (ver índice) y en el portfolio web.",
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

    # Catálogo de producciones (datos derivados; el README es de autoría manual).
    catalogo = generar_catalogo(alumnos, stats)
    (comun.RAIZ / "PRODUCCIONES.md").write_text(catalogo, encoding="utf-8")
    print("PRODUCCIONES.md generado.")

    # Actualiza sólo el bloque de estadísticas dentro del README (si existe).
    if actualizar_estadisticas_readme(stats):
        print("README.md: bloque de estadísticas actualizado.")
    else:
        print("README.md: sin bloque de estadísticas para actualizar (se omite).")

    # README por alumno.
    comun.DIR_PROYECTOS.mkdir(parents=True, exist_ok=True)
    for a in alumnos:
        carpeta = comun.DIR_PROYECTOS / a["slug"]
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "README.md").write_text(generar_readme_alumno(a), encoding="utf-8")
    print(f"READMEs individuales generados: {len(alumnos)} en proyectos/")


if __name__ == "__main__":
    main()
