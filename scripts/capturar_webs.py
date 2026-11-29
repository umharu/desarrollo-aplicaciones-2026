"""Captura automática de pantallas de las aplicaciones desplegadas en Vercel.

Usa Playwright (Chromium) para obtener una captura uniforme de cada aplicación y,
cuando es posible, extraer un título visible y una descripción breve del contenido
de la página. Las imágenes se optimizan a WebP con Pillow.

Garantías de seguridad y robustez:
  - Cada aplicación se abre en un contexto de navegación aislado y sin sesiones
    personales (sin cookies, sin almacenamiento compartido).
  - El contenido externo se trata como dato no confiable: sólo se extrae texto, que
    se sanitiza (se recorta y se colapsan espacios). No se ejecuta ni se sigue
    ninguna instrucción incrustada en las páginas de los alumnos.
  - No se ejecuta localmente el código fuente de los alumnos.
  - Si una captura falla, se registra el error y se continúa con las restantes.

Uso:
    python scripts/capturar_webs.py            # captura lo que falte
    python scripts/capturar_webs.py --force    # recaptura todo
    python scripts/capturar_webs.py --timeout 45000

Genera: docs/assets/capturas/<id>.webp  y  docs/data/capturas.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Permitir ejecutar el script directamente (python scripts/capturar_webs.py).
sys.path.insert(0, str(Path(__file__).resolve().parent))

import comun  # noqa: E402

try:
    from playwright.sync_api import sync_playwright, Error as PlaywrightError
except ImportError:  # pragma: no cover
    print(
        "ERROR: Playwright no está instalado. Ejecutá:\n"
        "  pip install -r requirements.txt\n"
        "  playwright install chromium",
        file=sys.stderr,
    )
    raise SystemExit(1)

try:
    from PIL import Image
    TIENE_PIL = True
except ImportError:  # pragma: no cover
    TIENE_PIL = False


ANCHO, ALTO = 1440, 900


def sanitizar(texto: str | None, maximo: int = 180) -> str:
    """Limpia texto proveniente de una página externa (dato no confiable)."""
    if not texto:
        return ""
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) > maximo:
        texto = texto[: maximo - 1].rstrip() + "…"
    return texto


def extraer_metadatos(page) -> tuple[str, str]:
    """Obtiene un título visible y una descripción breve de la página."""
    titulo = ""
    descripcion = ""

    # Título: <title>, si no, el primer encabezado visible.
    try:
        titulo = sanitizar(page.title(), maximo=80)
    except PlaywrightError:
        titulo = ""
    if not titulo:
        try:
            h1 = page.locator("h1").first
            if h1.count() > 0:
                titulo = sanitizar(h1.inner_text(timeout=2000), maximo=80)
        except PlaywrightError:
            pass

    # Descripción: meta[name=description] u og:description; si no, primer párrafo.
    for selector in (
        "meta[name='description']",
        "meta[property='og:description']",
    ):
        try:
            loc = page.locator(selector).first
            if loc.count() > 0:
                contenido = loc.get_attribute("content")
                descripcion = sanitizar(contenido)
                if descripcion:
                    break
        except PlaywrightError:
            continue
    if not descripcion:
        try:
            p = page.locator("p").first
            if p.count() > 0:
                descripcion = sanitizar(p.inner_text(timeout=2000))
        except PlaywrightError:
            pass

    return titulo, descripcion


def _es_imagen_en_blanco(ruta: Path) -> bool:
    """Heurística: una captura es "en blanco" si es prácticamente uniforme.

    Sirve para descartar páginas que no renderizaron contenido (p. ej. apps con
    un error de JavaScript propio) y usar en su lugar la imagen alternativa.
    """
    if not TIENE_PIL:
        return False
    try:
        with Image.open(ruta) as img:
            chico = img.convert("L").resize((64, 40))
        valores = list(chico.getdata())
        if not valores:
            return True
        media = sum(valores) / len(valores)
        varianza = sum((v - media) ** 2 for v in valores) / len(valores)
        # Desvío estándar muy bajo => imagen casi uniforme (en blanco o monocolor).
        return varianza ** 0.5 < 4.0
    except Exception:
        return False


def optimizar_a_webp(origen_png: Path, destino_webp: Path) -> None:
    """Convierte la captura PNG a WebP optimizado; si no hay Pillow, deja el PNG."""
    if not TIENE_PIL:
        destino_png = destino_webp.with_suffix(".png")
        origen_png.replace(destino_png)
        return
    with Image.open(origen_png) as img:
        img = img.convert("RGB")
        img.save(destino_webp, "WEBP", quality=80, method=6)
    origen_png.unlink(missing_ok=True)


def capturar_todo(force: bool = False, timeout: int = 40000) -> dict:
    alumnos = comun.procesar()
    comun.DIR_CAPTURAS.mkdir(parents=True, exist_ok=True)
    comun.DIR_DATOS_WEB.mkdir(parents=True, exist_ok=True)

    meta = comun.cargar_capturas_meta()
    tmp_dir = comun.DIR_CAPTURAS / "_tmp"
    tmp_dir.mkdir(exist_ok=True)

    producciones = [p for a in alumnos for p in a["producciones"]]
    total = len(producciones)
    exitos, fallos, omitidas = 0, 0, 0
    errores: list[dict] = []

    with sync_playwright() as pw:
        navegador = pw.chromium.launch(headless=True)
        try:
            for i, prod in enumerate(producciones, start=1):
                pid = prod["id"]
                url = prod["url"]
                destino = comun.DIR_CAPTURAS / f"{pid}.webp"
                destino_png = comun.DIR_CAPTURAS / f"{pid}.png"
                ya_existe = destino.exists() or destino_png.exists()

                if ya_existe and not force:
                    existente = destino if destino.exists() else destino_png
                    if not _es_imagen_en_blanco(existente):
                        omitidas += 1
                        print(f"[{i}/{total}] ↷ {pid}: captura existente, se omite")
                        continue
                    # La captura previa estaba en blanco: se intenta de nuevo.
                    print(f"[{i}/{total}] ⟳ {pid}: captura previa en blanco, se reintenta")
                    existente.unlink(missing_ok=True)

                print(f"[{i}/{total}] → {pid}: {url}")
                # Contexto aislado y sin sesiones personales por cada aplicación.
                contexto = navegador.new_context(
                    viewport={"width": ANCHO, "height": ALTO},
                    device_scale_factor=1,
                    ignore_https_errors=True,
                    user_agent=(
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/124.0 Safari/537.36 PortfolioBot/1.0"
                    ),
                )
                page = contexto.new_page()
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=timeout)
                    # Margen para que carguen estilos/fuentes/render del cliente.
                    try:
                        page.wait_for_load_state("networkidle", timeout=8000)
                    except PlaywrightError:
                        pass
                    # Recorrer la página para disparar contenido diferido/animaciones
                    # de aparición (reveal-on-scroll) y luego volver al inicio.
                    try:
                        page.evaluate(
                            """async () => {
                                const alto = document.body.scrollHeight;
                                for (let y = 0; y < alto; y += 600) {
                                    window.scrollTo(0, y);
                                    await new Promise(r => setTimeout(r, 120));
                                }
                                window.scrollTo(0, 0);
                            }"""
                        )
                    except PlaywrightError:
                        pass
                    page.wait_for_timeout(2500)

                    titulo, descripcion = extraer_metadatos(page)
                    tmp_png = tmp_dir / f"{pid}.png"
                    page.screenshot(path=str(tmp_png), clip={
                        "x": 0, "y": 0, "width": ANCHO, "height": ALTO,
                    })
                    optimizar_a_webp(tmp_png, destino)

                    usa_png = destino_png.exists() and not destino.exists()
                    final = destino_png if usa_png else destino

                    if _es_imagen_en_blanco(final):
                        # La página no renderizó contenido (p. ej. error de JS propio
                        # de la app). Se descarta y se usará la imagen alternativa.
                        final.unlink(missing_ok=True)
                        fallos += 1
                        meta[pid] = {
                            "url": url,
                            "titulo": titulo,
                            "descripcion": descripcion,
                            "captura": None,
                            "ok": False,
                            "error": "La página no renderizó contenido visible (captura en blanco).",
                        }
                        errores.append({"id": pid, "url": url, "error": "captura en blanco (la app no renderizó)"})
                        print("        ✗ captura en blanco: se usará imagen alternativa")
                    else:
                        archivo = f"assets/capturas/{pid}.png" if usa_png else f"assets/capturas/{pid}.webp"
                        meta[pid] = {
                            "url": url,
                            "titulo": titulo,
                            "descripcion": descripcion,
                            "captura": archivo,
                            "ok": True,
                        }
                        exitos += 1
                        print(f"        ✓ capturado  título={titulo!r}")
                except PlaywrightError as exc:
                    fallos += 1
                    mensaje = sanitizar(str(exc), maximo=140)
                    meta[pid] = {
                        "url": url,
                        "titulo": meta.get(pid, {}).get("titulo", ""),
                        "descripcion": meta.get(pid, {}).get("descripcion", ""),
                        "captura": None,
                        "ok": False,
                        "error": mensaje,
                    }
                    errores.append({"id": pid, "url": url, "error": mensaje})
                    print(f"        ✗ FALLÓ: {mensaje}")
                finally:
                    page.close()
                    contexto.close()
        finally:
            navegador.close()

    # Limpiar temporales.
    for sobrante in tmp_dir.glob("*"):
        sobrante.unlink(missing_ok=True)
    tmp_dir.rmdir()

    with comun.ARCHIVO_CAPTURAS_META.open("w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)

    resumen = {
        "total": total,
        "exitos": exitos,
        "fallos": fallos,
        "omitidas": omitidas,
        "errores": errores,
    }
    print("\n=== Resumen de capturas ===")
    print(f"Total producciones : {total}")
    print(f"Capturadas         : {exitos}")
    print(f"Omitidas (ya había): {omitidas}")
    print(f"Fallidas           : {fallos}")
    if errores:
        print("Fallos:")
        for e in errores:
            print(f"  - {e['id']} ({e['url']}): {e['error']}")
    return resumen


def main() -> None:
    parser = argparse.ArgumentParser(description="Captura de pantallas de las apps de Vercel.")
    parser.add_argument("--force", action="store_true", help="Recapturar aunque ya exista la imagen.")
    parser.add_argument("--timeout", type=int, default=40000, help="Timeout de navegación en ms.")
    args = parser.parse_args()
    capturar_todo(force=args.force, timeout=args.timeout)


if __name__ == "__main__":
    main()
