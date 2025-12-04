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

LIQUIDOS_BASE = "https://www.liquidos.cl"

CATEGORIAS = [
    ("piscos", "https://www.liquidos.cl/categorias/piscos?pisco_type=piscos"),
    ("piscos", "https://www.liquidos.cl/categorias/piscos?pisco_type=promos"),
    ("piscos", "https://www.liquidos.cl/categorias/piscos?pisco_type=packs"),
    (
        "cervezas",
        "https://www.liquidos.cl/categorias/cervezas?beer_style=ale,amber,lager,ipa,stout,trigo,otras,sin%20gluten,importada",
    ),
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
    print("Instalando/actualizando ChromeDriver para Liquidos...")
    driver_path = ChromeDriverManager().install()
    print(f"Driver en: {driver_path}")

    service = Service(executable_path=driver_path)
    driver = webdriver.Chrome(service=service, options=chrome_options)
except Exception as e:
    print(f"Error al iniciar ChromeDriver: {e}")
    print("Sugerencia: elimina la carpeta del webdriver manager y vuelve a correr el script.")
    raise SystemExit(1)


# ================================================================
# FUNCIONES COMUNES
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
    return f"{LIQUIDOS_BASE}{href}"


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

    # Formatos '470 cc', '470cc', '470 ml', '470ml'
    m = re.search(r"(\d{2,4})\s*(cc|ml)\b", texto)
    if m:
        try:
            return int(m.group(1))
        except Exception:
            return None

    # Formatos en litros: '1 l', '1,5 l', '1.5 litros', etc.
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(l|lt|litro|litros)\b", texto)
    if m:
        try:
            num = float(m.group(1).replace(",", "."))
            return int(num * 1000)
        except Exception:
            return None

    return None


def ajustar_categoria_cervezas(nombre: str, categoria_actual: str) -> str:
    """Ajusta la categoría para cervezas (normal/chica, grande, gigante y sus packs)."""
    if not nombre:
        return categoria_actual

    # Solo tocamos las que ya eran cervezas o packs genéricos de cerveza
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

    # Promos especiales por tamaño de pisco (750 / 1L / 1,5L) + coca (+ opcional hielo)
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


# ================================================================
# EXTRACCIÓN DE PRODUCTOS
# ================================================================


def extraer_productos(categoria: str):
    """Extrae productos visibles en la página actual de liquidos.cl."""
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "a.jss419[href*='/productos/']")
            )
        )
    except Exception:
        time.sleep(2)

    anchors = driver.find_elements(By.CSS_SELECTOR, "a.jss419[href*='/productos/']")
    if not anchors:
        return []

    data = []

    for a in anchors:
        # Nombre del producto
        nombre = a.text.strip() or "Sin nombre"
        nombre = " ".join(nombre.split())

        categoria_base = categoria

        if categoria_base == "cervezas" and es_sin_alcohol(nombre):
            continue

        if es_bebida_excluida(nombre):
            continue

        # URL absoluta
        url = abs_url(a.get_attribute("href"))

        # Precio: contenedor siguiente al nombre
        precio_text = "No disponible"
        try:
            cont_nombre = a.find_element(
                By.XPATH, "./ancestor::div[contains(@class,'jss418')][1]"
            )
            cont_precio = cont_nombre.find_element(
                By.XPATH,
                "following-sibling::div[contains(@class,'jss420')][1]",
            )
            nodo_precio = cont_precio.find_element(
                By.XPATH,
                ".//div[contains(text(),'$')]",
            )
            precio_text = nodo_precio.text.strip()
        except Exception:
            pass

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
# PAGINACIÓN / BOTÓN "VER MÁS PRODUCTOS"
# ================================================================


def click_ver_mas(timeout: int = 5) -> bool:
    """Intenta hacer clic en 'VER MÁS PRODUCTOS'. Devuelve True si hizo clic."""
    try:
        boton = WebDriverWait(driver, timeout).until(
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    "//button[.//span[contains(., 'VER MÁS PRODUCTOS') or contains(., 'VER MAS PRODUCTOS')]]",
                )
            )
        )
        driver.execute_script("arguments[0].click();", boton)
        time.sleep(4)
        return True
    except Exception:
        return False


# ================================================================
# SCRAPING PRINCIPAL
# ================================================================


def main():
    productos_totales = []
    vistos = set()
    max_iter = 50

    for categoria, url in CATEGORIAS:
        print(f"Categoría Liquidos: {categoria} -> {url}")
        driver.get(url)
        time.sleep(5)

        pagina = 1
        while True:
            if pagina > max_iter:
                print("Tope de iteraciones alcanzado en Liquidos; deteniendo.")
                break

            productos = extraer_productos(categoria)
            if not productos:
                print(
                    f"Liquidos: sin productos nuevos visibles en página {pagina} para categoría {categoria}."
                )
                break

            nuevos_contador = 0
            for p in productos:
                key = (p.get("url"), p.get("nombre"))
                if key in vistos:
                    continue
                vistos.add(key)
                productos_totales.append(p)
                nuevos_contador += 1

            print(
                f"Liquidos: página {pagina} categoría {categoria} -> {len(productos)} extraídos, {nuevos_contador} nuevos, total acumulado {len(productos_totales)}"
            )

            pagina += 1
            if not click_ver_mas():
                print(
                    f"Liquidos: no se encontró más botón 'VER MÁS PRODUCTOS' para categoría {categoria}."
                )
                break

    return productos_totales


# ================================================================
# GUARDAR RESULTADOS
# ================================================================


def guardar_en_csv(productos_totales):
    existing_rows = []
    if CSV_PATH.exists():
        with open(CSV_PATH, "r", newline="", encoding="utf-8") as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                if row.get("Tienda") != "Liquidos":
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
            row["Tienda"] = "Liquidos"
            writer.writerow(row)

    print(
        f"\nLiquidos: Se guardaron {len(productos_totales)} productos en '{CSV_PATH}'"
    )


if __name__ == "__main__":
    try:
        productos = main()
        guardar_en_csv(productos)
    finally:
        driver.quit()
