import csv
import time
import re
from datetime import datetime
from pathlib import Path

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

OPERA_BASE = "https://operals.cl"

CATEGORIAS = [
    ("piscos", "https://operals.cl/collections/pisco"),
    ("cervezas", "https://operals.cl/collections/cervezas"),
    ("coca_cola", "https://operals.cl/search?type=product&options%5Bprefix%5D=last&options%5Bunavailable_products%5D=last&q=Coca-Cola"),
]

chrome_options = Options()
chrome_options.add_argument("--headless")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--window-size=1920,1080")

# ================================================================
# CONFIGURAR DRIVER
# ================================================================

try:
    print("🔍 Instalando/actualizando ChromeDriver para Opera...")
    driver_path = ChromeDriverManager().install()
    print(f"✅ Driver en: {driver_path}")

    service = Service(executable_path=driver_path)
    driver = webdriver.Chrome(service=service, options=chrome_options)
except Exception as e:
    print(f"❌ Error al iniciar ChromeDriver: {e}")
    print("👉 Sugerencia: elimina la carpeta del webdriver manager y vuelve a correr el script.")
    raise SystemExit(1)

# ================================================================
# FUNCIONES
# ================================================================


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
    return f"{OPERA_BASE}{href}"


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


def es_coca_cola_valido(nombre: str) -> bool:
    if not nombre:
        return False
    texto = nombre.lower()
    if "coca cola" not in texto and "coca-cola" not in texto:
        return False
    bloqueadas = [
        "vaso",
        "vasos",
        "taza",
        "jarra",
        "exfoliante",
        "aceite",
        "crema",
    ]
    return not any(p in texto for p in bloqueadas)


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


def extraer_productos(categoria: str):
    """Extrae productos visibles en la página actual de operals.cl."""
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, "a[href*='/products/']"))
        )
    except Exception:
        time.sleep(2)

    selectores_cards = [
        "div.product-item",  # estructura actual de OperaLS
        "div.card-wrapper",
        "li.grid__item",
        "div.product-grid div.grid__item",
    ]

    cards = []
    for sel in selectores_cards:
        cards = driver.find_elements(By.CSS_SELECTOR, sel)
        if cards:
            break

    if not cards:
        return []

    data = []

    for card in cards:
        # Nombre
        nombre = "Sin nombre"
        selectores_nombre = [
            "a.product-item__title",
            "a.full-unstyled-link",
            "a.card__heading",
            "h3.card__heading",
        ]
        for sel in selectores_nombre:
            try:
                nombre = card.find_element(By.CSS_SELECTOR, sel).text.strip()
                if nombre:
                    break
            except Exception:
                continue

        if nombre and nombre != "Sin nombre":
            nombre = " ".join(nombre.split())

        categoria_base = categoria

        if categoria_base == "cervezas" and es_sin_alcohol(nombre):
            continue

        if categoria_base == "coca_cola" and not es_coca_cola_valido(nombre):
            continue

        if es_bebida_excluida(nombre):
            continue

        # URL
        url = ""
        try:
            href = card.find_element(By.CSS_SELECTOR, "a[href*='/products/']").get_attribute("href")
            url = abs_url(href)
        except Exception:
            try:
                href = card.find_element(By.CSS_SELECTOR, "a[href]").get_attribute("href")
                url = abs_url(href)
            except Exception:
                url = ""

        # Precio
        precio_text = "No disponible"
        selectores_precio = [
            "div.product-item__price-list span.price.price--highlight",
            "div.product-item__price-list span.price",
            "span.price-item--regular",
            "span.price__regular",
            "span.price",
        ]
        for sel in selectores_precio:
            try:
                precio_text = card.find_element(By.CSS_SELECTOR, sel).text.strip()
                if precio_text:
                    break
            except Exception:
                continue

        if precio_text and precio_text != "No disponible":
            texto = " ".join(precio_text.split())
            token_con_dolar = None
            for parte in texto.split():
                if "$" in parte:
                    token_con_dolar = parte
                    break
            precio_text = token_con_dolar or texto

        categoria_tmp = clasificar_categoria_promos(nombre, categoria_base)
        categoria_tmp = ajustar_categoria_cervezas(nombre, categoria_tmp)
        categoria_final = ajustar_categoria_piscos(nombre, categoria_tmp)

        data.append(
            {
                "nombre": nombre,
                "precio_text": precio_text,
                "precio_num": limpiar_precio(precio_text),
                "url": url,
                "categoria": categoria_final,
                "scraped_at": datetime.utcnow().isoformat(),
            }
        )

    return data


# ================================================================
# SCRAPING PRINCIPAL
# ================================================================

productos_totales = []
max_iter = 30

for categoria, url in CATEGORIAS:
    pagina = 1

    driver.get(url)
    time.sleep(5)

    while True:
        print(f"🔎 Opera: Scrapeando categoría {categoria}, página/bloque {pagina}...")
        productos = extraer_productos(categoria)

        clave = {(x.get("url"), x.get("nombre")) for x in productos_totales}
        nuevos = [x for x in productos if (x.get("url"), x.get("nombre")) not in clave]
        productos_totales.extend(nuevos)

        if pagina >= max_iter:
            print("⚠️ Tope de iteraciones alcanzado; deteniendo.")
            break

        try:
            boton_siguiente = driver.find_element(
                By.XPATH,
                "//a[@rel='next' or contains(@class,'pagination__item--next')]",
            )
            if boton_siguiente and boton_siguiente.is_enabled():
                driver.execute_script("arguments[0].click();", boton_siguiente)
                pagina += 1
                time.sleep(4)
                continue
        except Exception:
            pass

        print("✅ No hay más páginas para esta categoría en Opera.")
        break

# ================================================================
# GUARDAR RESULTADOS
# ================================================================

existing_rows = []
if CSV_PATH.exists():
    with open(CSV_PATH, "r", newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row.get("Tienda") != "Opera":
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
        row["Tienda"] = "Opera"
        writer.writerow(row)

print(f"\n✅ Opera: Se guardaron {len(productos_totales)} productos en '{CSV_PATH}'")

driver.quit()
