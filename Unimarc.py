import csv
import time
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# ================================================================
# CONFIGURACIÓN
# ================================================================

ROOT_DIR = Path.cwd()
CSV_PATH = ROOT_DIR / "radar-ofertas" / "public" / "BaseDatos.csv"

UNIMARC_BASE = "https://www.unimarc.cl"

CATEGORIAS = [
    ("cervezas", "https://www.unimarc.cl/category/bebidas-y-licores/cervezas"),
    ("piscos", "https://www.unimarc.cl/category/bebidas-y-licores/destilados-y-licores/piscos"),
    ("coca_cola", "https://www.unimarc.cl/search?q=coca-cola"),
    ("hielo", "https://www.unimarc.cl/search?q=bolsa-hielo"),
]

chrome_options = Options()
chrome_options.add_argument("--headless")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--window-size=1920,1080")


def build_url_with_page(base_url: str, page: int) -> str:
    parsed = urlparse(base_url)
    qs = parse_qs(parsed.query)
    qs["page"] = [str(page)]
    new_query = urlencode(qs, doseq=True)
    return urlunparse(parsed._replace(query=new_query))


def limpiar_precio(texto: str):
    if not texto:
        return None
    try:
        return int(
            texto.replace("$", "")
            .replace(".", "")
            .replace(",", "")
            .replace(" ", "")
            .strip()
        )
    except Exception:
        return None


def abs_url(href: str) -> str:
    if not href:
        return ""
    if href.startswith("http"):
        return href
    return f"{UNIMARC_BASE}{href}"


def es_sin_alcohol(nombre: str) -> bool:
    if not nombre:
        return False
    texto = nombre.lower()
    patrones = [
        "sin alcohol",
        "0.0%",
        "0,0%",
        "0.0",
        "0,0",
        "0 %",
        "0%",
    ]
    return any(p in texto for p in patrones)


def es_bebida_excluida(nombre: str) -> bool:
    if not nombre:
        return False
    texto = nombre.lower()
    patrones = [
        "whisky",
        "whiskey",
        "espumante",
        "jack & coke",
        "jack daniel",
        "jack daniels",
        "jack daniel's",
        "sour",
    ]
    return any(p in texto for p in patrones)


def es_coca_cola_valido(nombre: str) -> bool:
    if not nombre:
        return False
    texto = nombre.lower()
    if "coca cola" not in texto and "coca-cola" not in texto and "coca " not in texto:
        return False
    bloqueadas = [
        "vaso",
        "vasos",
        "taza",
        "jarra",
        "exfoliante",
        "aceite",
        "crema",
        "camarón",
        "camaron",
    ]
    return not any(p in texto for p in bloqueadas)


def obtener_volumen_ml(nombre: str):
    """Intenta extraer el volumen en ml/cc desde el nombre."""
    if not nombre:
        return None
    texto = nombre.lower()

    m = re.search(r"(\d{2,4})\s*(cc|ml)\b", texto)
    if m:
        try:
            return int(m.group(1))
        except Exception:
            return None

    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(l|lt|litro|litros)\b", texto)
    if m:
        try:
            num = float(m.group(1).replace(",", "."))
            return int(num * 1000)
        except Exception:
            return None

    return None


def ajustar_categoria_cervezas(nombre: str, categoria_actual: str) -> str:
    """Ajusta la categoría para cervezas (normal/chica, grande, gigante y packs)."""
    if not nombre:
        return categoria_actual

    if categoria_actual not in ("cervezas", "Pack_Cerveza"):
        return categoria_actual

    texto = nombre.lower()
    volumen = obtener_volumen_ml(nombre)
    es_gigante = volumen is not None and volumen > 700
    es_grande = volumen is not None and 400 < volumen <= 700

    tamaños_pack = ["6", "12", "18", "24"]
    pack_n = None
    for n in tamaños_pack:
        patrones_tamaño = [
            f" {n} ",
            f" {n}u",
            f" {n} un",
            f"x{n}",
            f"{n}x",
        ]
        if any(p in texto for p in patrones_tamaño):
            pack_n = n
            break

    if pack_n is not None:
        if es_gigante:
            return f"Pack_{pack_n}_Cerveza_Gigante"
        if es_grande:
            return f"Pack_{pack_n}_Cerveza_Grande"
        return f"Pack_{pack_n}_Cerveza"

    if es_gigante:
        return "Cerveza_Gigante"
    if es_grande:
        return "Cerveza_Grande"

    return categoria_actual


def ajustar_categoria_piscos(nombre: str, categoria_actual: str) -> str:
    """Divide piscos en piscos_750 y piscos_1L según volumen."""
    if categoria_actual != "piscos":
        return categoria_actual

    volumen = obtener_volumen_ml(nombre)
    if volumen is None:
        return categoria_actual

    if 700 <= volumen <= 800:
        return "piscos_750"
    if 900 <= volumen <= 1100:
        return "piscos_1L"

    return categoria_actual


def clasificar_categoria_promos(nombre: str, categoria_base: str) -> str:
    if not nombre:
        return categoria_base
    texto = nombre.lower()
    tiene_pisco = "pisco" in texto
    tiene_coca = "coca cola" in texto or "coca-cola" in texto or "coca " in texto or "bebida" in texto or "Bebida" in texto
    tiene_hielo = "hielo" in texto
    volumen_pisco = obtener_volumen_ml(nombre)
    es_750 = volumen_pisco is not None and 700 <= volumen_pisco <= 800
    es_1000 = volumen_pisco is not None and 900 <= volumen_pisco <= 1100
    es_1500 = volumen_pisco is not None and 1400 <= volumen_pisco <= 1600

    patrones_pack = ["bipack", "bi pack", "6x", "x6", "pack", "promo","caja 6 un","caja 6 un."]
    es_pack_pisco = tiene_pisco and any(p in texto for p in patrones_pack)

    if tiene_pisco and tiene_coca and tiene_hielo:
        if es_750:
            return "Promo 750 + coca + hielo"
        if es_1000:
            return "Promo 1L + coca + hielo"
        if es_1500:
            return "Promo 1.5L + coca + hielo"
        return "Promo coca + hielo"

    if tiene_pisco and tiene_coca:
        if es_750:
            return "Promo 750 + coca"
        if es_1000:
            return "Promo 1L + coca"
        if es_1500:
            return "Promo 1.5L + coca"
        return "Promo coca"
    if es_pack_pisco:
        return "Promo pisco"

    return categoria_base


def extraer_productos(driver, categoria_base: str):
    """Extrae productos de la página actual de unimarc.cl."""
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "a[href*='/product/'], a[href*='/producto/']")
            )
        )
    except Exception:
        time.sleep(2)

    anchors = driver.find_elements(By.CSS_SELECTOR, "a[href*='/product/'], a[href*='/producto/']")
    if not anchors:
        return []

    data = []
    for a in anchors:
        try:
            nombre = a.text.strip() or "Sin nombre"
            nombre = " ".join(nombre.split())
            if nombre == "Sin nombre":
                continue

            # Evitar filas que son solo medida/unidad (ej. "470 ml", "710 ml", "2 Kg")
            # Muchas de estas empiezan directamente con un número y la unidad.
            if re.match(r"^\s*\d", nombre):
                continue

            # Evitar filas de precio por litro u otros textos técnicos sin nombre real
            if re.match(r"^[\d\.,]+\s*(litro|litros|lt|l)\b", nombre.lower()):
                continue

            if categoria_base == "cervezas" and es_sin_alcohol(nombre):
                continue

            if es_bebida_excluida(nombre):
                continue

            if categoria_base == "coca_cola" and not es_coca_cola_valido(nombre):
                continue

            url = abs_url(a.get_attribute("href") or "")

            # Buscar precio: primero un <p> específico, luego fallback a texto del contenedor
            precio_text = "No disponible"
            try:
                # Muchos precios vienen en un <p id="listPrice__...">$11.890</p>
                price_p = a.find_element(
                    By.XPATH,
                    ".//following::p[contains(@id,'listPrice__')][1]",
                )
                precio_text = price_p.text.strip()
            except Exception:
                try:
                    card = a.find_element(By.XPATH, "./ancestor::div[1]")
                    texto = card.text
                    match = re.search(r"\$[\d\.]+", texto)
                    if match:
                        precio_text = match.group(0).strip()
                except Exception:
                    pass

            precio_num = limpiar_precio(precio_text)
            categoria_tmp = clasificar_categoria_promos(nombre, categoria_base)
            categoria_tmp = ajustar_categoria_cervezas(nombre, categoria_tmp)
            categoria_final = ajustar_categoria_piscos(nombre, categoria_tmp)

            data.append(
                {
                    "nombre": nombre,
                    "precio_text": precio_text,
                    "precio_num": precio_num,
                    "url": url,
                    "categoria": categoria_final,
                    "scraped_at": datetime.utcnow().isoformat(),
                }
            )
        except Exception:
            continue

    return data


def main():
    print("=" * 80)
    print("🛒 SCRAPER DE UNIMARC → BaseDatos.csv")
    print("=" * 80)

    try:
        driver_path = ChromeDriverManager().install()
        service = Service(executable_path=driver_path)
        driver = webdriver.Chrome(service=service, options=chrome_options)
    except Exception as e:
        print(f"❌ Error al iniciar ChromeDriver: {e}")
        return

    productos_totales = []
    max_iter = 30

    try:
        for categoria_base, base_url in CATEGORIAS:
            print("\n" + "=" * 80)
            print(f"🔎 Unimarc: categoría {categoria_base}")
            print("=" * 80)

            for page in range(1, max_iter + 1):
                url = build_url_with_page(base_url, page)
                print(f"\n🔹 Navegando a página {page}: {url}")
                driver.get(url)
                time.sleep(5)

                productos = extraer_productos(driver, categoria_base)

                if not productos:
                    print("✅ No hay más productos en esta categoría/página.")
                    break

                clave_existente = {(x.get("url"), x.get("nombre")) for x in productos_totales}
                nuevos = [x for x in productos if (x.get("url"), x.get("nombre")) not in clave_existente]

                if not nuevos:
                    print("✅ Esta página no tiene productos nuevos (solo duplicados); fin para esta categoría.")
                    break

                productos_totales.extend(nuevos)

                print(f"   🔹 Nuevos productos: {len(nuevos)}")
                print(f"   🔹 Total acumulado (todas las categorías): {len(productos_totales)}")

    finally:
        print("\n🛑 Cerrando navegador...")
        try:
            driver.quit()
        except Exception:
            pass

    print("\n" + "=" * 80)
    print("💾 GUARDANDO RESULTADOS EN BaseDatos.csv")
    print("=" * 80)

    if productos_totales:
        existing_rows = []
        if CSV_PATH.exists():
            with open(CSV_PATH, "r", newline="", encoding="utf-8") as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    if row.get("Tienda") != "Unimarc":
                        existing_rows.append(row)

        with open(CSV_PATH, "w", newline="", encoding="utf-8") as csvfile:
            fieldnames = [
                "nombre",
                "precio_text",
                "precio_num",
                "url",
                "categoria",
                "scraped_at",
                "Tienda",
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for row in existing_rows:
                writer.writerow(row)
            for row in productos_totales:
                row = dict(row)
                row["Tienda"] = "Unimarc"
                writer.writerow(row)

        print(f"✅ ÉXITO: Guardados {len(productos_totales)} productos de Unimarc en '{CSV_PATH}'")
    else:
        print("❌ No se encontraron productos de Unimarc para guardar.")


if __name__ == "__main__":
    main()
