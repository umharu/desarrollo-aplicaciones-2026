"""Genera el modelo de datos final que consume el sitio estático.

Combina:
  - el modelo normalizado de alumnos (scripts/comun.py), y
  - los metadatos de capturas (docs/data/capturas.json, si existen),

y produce docs/data/proyectos.json, que es lo único que lee el frontend.

El sitio no tiene backend ni base de datos: toda la información se precalcula aquí.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import comun  # noqa: E402


def construir_modelo() -> dict:
    alumnos = comun.procesar()
    capturas = comun.cargar_capturas_meta()

    salida_alumnos = []
    for a in alumnos:
        producciones = []
        for prod in a["producciones"]:
            meta = capturas.get(prod["id"], {})
            titulo = meta.get("titulo") or prod["titulo_neutral"]
            descripcion = meta.get("descripcion") or ""
            producciones.append(
                {
                    "id": prod["id"],
                    "titulo": titulo,
                    "descripcion": descripcion,
                    "url": prod["url"],
                    "codigo": prod["codigo"],
                    "captura": meta.get("captura"),
                    "captura_ok": bool(meta.get("ok")),
                }
            )
        salida_alumnos.append(
            {
                "alumno": a["alumno"],
                "slug": a["slug"],
                "github_perfil": a["github_perfil"],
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


def main() -> None:
    comun.DIR_DATOS_WEB.mkdir(parents=True, exist_ok=True)
    modelo = construir_modelo()
    with comun.ARCHIVO_PORTFOLIO.open("w", encoding="utf-8") as fh:
        json.dump(modelo, fh, ensure_ascii=False, indent=2)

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
