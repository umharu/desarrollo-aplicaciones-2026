"""Módulo común del portfolio *Desarrollo de aplicaciones 2026*.

Centraliza la lectura y el procesamiento del archivo de datos de origen para que
los tres scripts (capturas, portfolio y documentación) trabajen sobre un mismo
modelo normalizado y determinista.

Reglas de procesamiento (ver README/CLAUDE.md):
  - Se eliminan los enlaces exactamente duplicados.
  - Se respetan los nombres abreviados originales (nombre + inicial del apellido).
  - Las producciones se agrupan por alumno; cada aplicación de Vercel es una
    producción independiente.
  - Un enlace de GitHub a un perfil (github.com/usuario) se trata como "perfil";
    si apunta a un repositorio (github.com/usuario/repo) se trata como "código".
  - La correspondencia aplicación↔repositorio sólo se establece cuando es evidente
    por el nombre; nunca se inventa.

Los contenidos externos (URLs de alumnos) se tratan como datos no confiables: este
módulo sólo los normaliza como texto, nunca ejecuta ni sigue instrucciones de ellos.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

# --- Rutas base del proyecto -------------------------------------------------

RAIZ = Path(__file__).resolve().parent.parent

# Nombre real del archivo de origen. Se admite también el nombre de referencia
# documentado en la consigna por si se renombra en el futuro.
CANDIDATOS_ORIGEN = [
    RAIZ / "producciones-final-2026.json",
    RAIZ / "producciones-2026.json",
]

DIR_DOCS = RAIZ / "docs"
DIR_DATOS_WEB = DIR_DOCS / "data"
DIR_CAPTURAS = DIR_DOCS / "assets" / "capturas"
DIR_PROYECTOS = RAIZ / "proyectos"

# Datos curados a mano (editable, versionado): overrides de título, descripción,
# tags, repositorio y captura por producción (ver curado.json en la raíz).
ARCHIVO_CURADO = RAIZ / "curado.json"

# Datos derivados que genera la canalización.
ARCHIVO_CAPTURAS_META = DIR_DATOS_WEB / "capturas.json"   # metadatos de capturas
ARCHIVO_PORTFOLIO = DIR_DATOS_WEB / "proyectos.json"      # modelo final del sitio

CICLO_LECTIVO = 2026


# --- Utilidades --------------------------------------------------------------

def slugify(texto: str) -> str:
    """Convierte un texto en un identificador seguro para URLs y archivos."""
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    return texto.strip("-")


def _dedup_preservando_orden(items: list[str]) -> list[str]:
    """Elimina duplicados exactos conservando el orden de aparición."""
    vistos: set[str] = set()
    salida: list[str] = []
    for item in items:
        limpio = (item or "").strip()
        if not limpio or limpio in vistos:
            continue
        vistos.add(limpio)
        salida.append(limpio)
    return salida


def _clasificar_github(url: str) -> dict[str, str]:
    """Clasifica un enlace de GitHub como perfil o como repositorio (código)."""
    resto = re.sub(r"^https?://(www\.)?github\.com/", "", url.rstrip("/"))
    partes = [p for p in resto.split("/") if p]
    if len(partes) >= 2:
        return {"url": url, "tipo": "codigo", "repo": partes[1], "usuario": partes[0]}
    usuario = partes[0] if partes else ""
    return {"url": url, "tipo": "perfil", "usuario": usuario}


def _nombre_host(url: str) -> str:
    """Devuelve el subdominio base de una URL de Vercel para derivar nombres."""
    sin_esquema = re.sub(r"^https?://", "", url.rstrip("/"))
    host = sin_esquema.split("/")[0]
    return host


def _titulo_desde_host(url: str) -> str:
    """Genera un título neutral legible a partir del subdominio de la app."""
    host = _nombre_host(url)
    sub = host.split(".")[0]
    # Reconstrucción simple: capitalizar cada segmento del subdominio.
    limpias = [p for p in re.split(r"[-_]", sub) if p]
    bonitas = [p.capitalize() for p in limpias]
    return " ".join(bonitas) if bonitas else "Aplicación web"


def _emparejar_codigo(repos: list[dict[str, str]], url_app: str) -> str | None:
    """Intenta vincular una app con un repositorio cuando la correspondencia es
    evidente por el nombre (p. ej. repo 'stivi' ↔ 'stivi.vercel.app').

    No inventa correspondencias: si no hay coincidencia clara devuelve None.
    """
    host = _nombre_host(url_app)
    sub = host.split(".")[0]
    tokens_app = {t for t in re.split(r"[-_]", sub) if t}
    for repo in repos:
        nombre_repo = repo.get("repo", "")
        slug_repo = slugify(nombre_repo)
        tokens_repo = {t for t in slug_repo.split("-") if t}
        if not tokens_repo:
            continue
        # Coincidencia si el nombre del repo coincide con el subdominio o si todos
        # sus tokens están presentes en el subdominio de la app.
        if slug_repo == sub or tokens_repo.issubset(tokens_app):
            return repo["url"]
    return None


# --- Carga y procesamiento ---------------------------------------------------

def localizar_origen() -> Path:
    for candidato in CANDIDATOS_ORIGEN:
        if candidato.exists():
            return candidato
    raise FileNotFoundError(
        "No se encontró el archivo de datos de origen. Se esperaba uno de: "
        + ", ".join(str(c.name) for c in CANDIDATOS_ORIGEN)
    )


def cargar_datos_crudos() -> list[dict[str, Any]]:
    origen = localizar_origen()
    with origen.open(encoding="utf-8") as fh:
        return json.load(fh)


def procesar() -> list[dict[str, Any]]:
    """Devuelve la lista normalizada de alumnos, ordenada alfabéticamente.

    Cada alumno:
      {
        "alumno": str,
        "slug": str,
        "github": [ {url, tipo, ...} ],        # deduplicado y clasificado
        "github_perfil": str | None,
        "producciones": [ {id, slug, url, titulo, codigo} ],
        "cantidad_producciones": int,
      }
    """
    crudos = cargar_datos_crudos()
    alumnos: list[dict[str, Any]] = []

    for registro in crudos:
        nombre = (registro.get("alumno") or "").strip()
        if not nombre:
            continue
        slug_alumno = slugify(nombre)

        github_urls = _dedup_preservando_orden(registro.get("github", []) or [])
        github = [_clasificar_github(u) for u in github_urls]
        repos = [g for g in github if g["tipo"] == "codigo"]
        perfiles = [g for g in github if g["tipo"] == "perfil"]
        if perfiles:
            github_perfil = perfiles[0]["url"]
            github_perfil_derivado = False
        elif repos:
            # Sin enlace de perfil: se deriva desde el repositorio
            # (github.com/usuario/repo → github.com/usuario) sólo para mostrar.
            github_perfil = f"https://github.com/{repos[0]['usuario']}"
            github_perfil_derivado = True
        else:
            github_perfil = None
            github_perfil_derivado = False

        vercel_urls = _dedup_preservando_orden(registro.get("vercel", []) or [])
        producciones = []
        for indice, url in enumerate(vercel_urls, start=1):
            id_prod = f"{slug_alumno}-{indice}"
            producciones.append(
                {
                    "id": id_prod,
                    "slug": slug_alumno,
                    "indice": indice,
                    "url": url,
                    "titulo_neutral": _titulo_desde_host(url),
                    "codigo": _emparejar_codigo(repos, url),
                }
            )

        alumnos.append(
            {
                "alumno": nombre,
                "slug": slug_alumno,
                "github": github,
                "github_perfil": github_perfil,
                "github_perfil_derivado": github_perfil_derivado,
                "producciones": producciones,
                "cantidad_producciones": len(producciones),
            }
        )

    alumnos.sort(key=lambda a: slugify(a["alumno"]))
    return alumnos


def calcular_estadisticas(alumnos: list[dict[str, Any]]) -> dict[str, int]:
    cantidad_alumnos = len(alumnos)
    cantidad_apps = sum(a["cantidad_producciones"] for a in alumnos)
    cantidad_github = sum(len(a["github"]) for a in alumnos)
    perfiles = sum(1 for a in alumnos for g in a["github"] if g["tipo"] == "perfil")
    repos = sum(1 for a in alumnos for g in a["github"] if g["tipo"] == "codigo")
    return {
        "alumnos": cantidad_alumnos,
        "aplicaciones": cantidad_apps,
        "github": cantidad_github,
        "github_perfiles": perfiles,
        "github_repos": repos,
        "ciclo": CICLO_LECTIVO,
    }


def cargar_capturas_meta() -> dict[str, dict[str, Any]]:
    """Carga los metadatos de capturas (título/descr./archivo) si existen."""
    if ARCHIVO_CAPTURAS_META.exists():
        with ARCHIVO_CAPTURAS_META.open(encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def cargar_curado() -> dict[str, dict[str, Any]]:
    """Carga los datos curados a mano por producción (si existen).

    Las claves que empiezan con '_' son comentarios y se ignoran.
    """
    if ARCHIVO_CURADO.exists():
        with ARCHIVO_CURADO.open(encoding="utf-8") as fh:
            datos = json.load(fh)
        return {k: v for k, v in datos.items() if not k.startswith("_")}
    return {}


if __name__ == "__main__":
    datos = procesar()
    stats = calcular_estadisticas(datos)
    print(json.dumps({"estadisticas": stats, "alumnos": datos}, ensure_ascii=False, indent=2))
