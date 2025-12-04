"""
Scraper de Lider.cl unificado para BaseDatos.csv
- undetected-chromedriver para evitar antibot
- Extraccion de precios y URLs
- Clasificacion de promos (pisco/coca/hielo)
- Paginacion completa en piscos y cervezas
"""
import csv
import time
import random
import re
import ssl
from datetime import datetime
from pathlib import Path

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Fix SSL certificate verification
ssl._create_default_https_context = ssl._create_unverified_context

ROOT_DIR = Path.cwd()
CSV_PATH = ROOT_DIR / "radar-ofertas" / "public" / "BaseDatos.csv"

URL_PISCOS = "https://www.lider.cl/browse/bebidas-y-licores/destilados/pisco/45297969_02390463_55366838"
URL_CERVEZAS = "https://www.lider.cl/browse/bebidas-y-licores/cervezas/45297969_64295593"

CATEGORIAS = [
    ("piscos", URL_PISCOS),
    ("cervezas", URL_CERVEZAS),
]


def esperar_humano(min_sec=2, max_sec=5):
    """Espera aleatoria para simular comportamiento humano."""
    time.sleep(random.uniform(min_sec, max_sec))


def scroll_suave(driver, scrolls=3):
    """Hace scroll suave como un humano."""
    last_height = driver.execute_script("return document.body.scrollHeight")

    for _ in range(scrolls):
        scroll_amount = random.randint(300, 700)
        for _ in range(5):
            driver.execute_script(f"window.scrollBy(0, {scroll_amount // 5});")
            time.sleep(random.uniform(0.1, 0.3))

        esperar_humano(0.5, 1.5)

        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height


def limpiar_precio(precio_texto: str):
    """Limpia el texto del precio y lo convierte a numero. Ej: '$38.990' -> 38990."""
    if not precio_texto or precio_texto == "No disponible":
        return None

    precio_limpio = re.sub(r"[^\d]", "", precio_texto)
    try:
        return int(precio_limpio)
    except Exception:
        return None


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
    """Extrae productos visibles en la pagina actual de Lider."""
    esperar_humano(3, 5)

    selectores_productos = [
        "div[data-testid='list-view']",
        "article[data-testid='product-item']",
        "div[data-automation-id='product-item']",
        "[class*='product-grid'] > div",
    ]

    productos = []
    for selector in selectores_productos:
        productos = driver.find_elements(By.CSS_SELECTOR, selector)
        if productos:
            print(f"   Usando selector de producto: {selector}")
            break

    if not productos:
        print("   No se encontraron productos con ningun selector")
        return []

    print(f"   Encontrados {len(productos)} elementos de productos")
    data = []

    for idx, p in enumerate(productos, 1):
        try:
            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", p)
                time.sleep(0.3)
            except Exception:
                pass

            # Nombre
            nombre = "Sin nombre"
            selectores_nombre = [
                "span[data-automation-id='product-title']",
                "[data-testid='product-title']",
                "h2[class*='product-title']",
                "a[class*='product-title']",
            ]

            titulo_elem = None
            for sel in selectores_nombre:
                try:
                    elem = p.find_element(By.CSS_SELECTOR, sel)
                    texto_nombre = elem.text.strip()
                    if texto_nombre:
                        nombre = texto_nombre
                        titulo_elem = elem
                        break
                except Exception:
                    continue

            if nombre == "Sin nombre":
                continue

            # Filtros de categoria
            if categoria_base == "cervezas" and es_sin_alcohol(nombre):
                continue

            if es_bebida_excluida(nombre):
                continue

            # URL
            url = ""
            if titulo_elem is not None:
                try:
                    if titulo_elem.tag_name.lower() == "a":
                        url = titulo_elem.get_attribute("href") or ""
                    else:
                        link = titulo_elem.find_element(By.XPATH, ".//ancestor::a[1]")
                        url = link.get_attribute("href") or ""
                except Exception:
                    url = ""
            else:
                try:
                    link = p.find_element(
                        By.CSS_SELECTOR,
                        "a[data-automation-id='product-title'], a[class*='product-title'], a[href*='/product/']",
                    )
                    url = link.get_attribute("href") or ""
                except Exception:
                    url = ""

            # Precio: buscar primer texto con '$'
            precio_texto = None
            try:
                texto_completo = p.text
                match = re.search(r"\$[\d\.]+", texto_completo)
                if match:
                    precio_texto = match.group(0)
            except Exception:
                pass

            precio_text = precio_texto or "No disponible"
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

            print(f"   [{idx}] {nombre[:70]}... | {precio_text} | {categoria_final}")

        except Exception as e:
            print(f"   Error al procesar producto {idx}: {e}")
            continue

    return data


def manejar_pagina_robot(driver):
    """Detecta la página 'Robot or human?' de Lider y permite al usuario resolverla."""
    try:
        titulo = driver.title or ""
        html = driver.page_source or ""
        if "Robot or human?" in titulo or "Robot or human?" in html:
            print("\n[AVISO] Lider mostró la página 'Robot or human?'.")
            print("Abre la ventana de Chrome, resuelve la verificación y luego vuelve a esta consola.")
            input("Cuando ya veas los productos en la página, pulsa Enter para continuar...")
    except Exception:
        pass


def main():
    print("=" * 80)
    print("SCRAPER DE LIDER.CL -> BaseDatos.csv")
    print("=" * 80)

    options = uc.ChromeOptions()
    options.add_argument("--window-size=1920,1080")

    driver = uc.Chrome(options=options, use_subprocess=True)

    try:
        # Home (antibot ligero)
        print("\nPaso 1: Navegando a pagina principal...")
        driver.get("https://www.lider.cl")
        esperar_humano(5, 8)

        scroll_suave(driver, 2)
        esperar_humano(3, 6)

        productos_totales = []
        max_paginas = 50

        for categoria_base, url in CATEGORIAS:
            pagina = 1

            print("\n" + "=" * 80)
            print(f"Categoria {categoria_base}")
            print("=" * 80)

            driver.get(url)
            manejar_pagina_robot(driver)
            esperar_humano(10, 15)
            scroll_suave(driver, 4)
            esperar_humano(2, 4)

            while True:
                print(f"\nPAGINA {pagina} - {categoria_base}")
                print("-" * 80)

                productos = extraer_productos(driver, categoria_base)

                if not productos:
                    print("No se encontraron productos en esta pagina")
                    break

                clave_existente = {(x.get("url"), x.get("nombre")) for x in productos_totales}
                nuevos = [x for x in productos if (x.get("url"), x.get("nombre")) not in clave_existente]
                productos_totales.extend(nuevos)

                print(f"   Nuevos productos: {len(nuevos)}")
                print(f"   Total acumulado (todas las categorias): {len(productos_totales)}")

                # Paginacion via boton "Siguiente"
                print("   Buscando boton 'Siguiente'...")
                try:
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    esperar_humano(2, 3)

                    selectores_siguiente = [
                        "button[aria-label*='siguiente' i]",
                        "button[aria-label*='Siguiente']",
                        "a[aria-label*='siguiente' i]",
                        "button[data-testid*='pagination-next']",
                        "[class*='pagination'] button[class*='next']",
                    ]

                    boton_encontrado = False
                    for selector in selectores_siguiente:
                        try:
                            botones = driver.find_elements(By.CSS_SELECTOR, selector)
                            for boton in botones:
                                if boton.is_displayed() and boton.is_enabled():
                                    driver.execute_script(
                                        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                                        boton,
                                    )
                                    esperar_humano(1, 2)
                                    driver.execute_script("arguments[0].click();", boton)

                                    pagina += 1
                                    esperar_humano(5, 8)
                                    scroll_suave(driver, 3)
                                    boton_encontrado = True
                                    break
                        except Exception:
                            continue

                        if boton_encontrado:
                            break

                    if not boton_encontrado:
                        print("   No hay mas paginas (no se encontro boton 'Siguiente')")
                        break

                except Exception as e:
                    print(f"   Fin de paginacion: {e}")
                    break

                if pagina >= max_paginas:
                    print("   Limite de paginas alcanzado")
                    break

        # Guardar resultados en BaseDatos.csv
        print("\n" + "=" * 80)
        print("GUARDANDO RESULTADOS EN BaseDatos.csv")
        print("=" * 80)

        if productos_totales:
            existing_rows = []
            if CSV_PATH.exists():
                with open(CSV_PATH, "r", newline="", encoding="utf-8") as csvfile:
                    reader = csv.DictReader(csvfile)
                    for row in reader:
                        if row.get("Tienda") != "Lider":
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
                    row["Tienda"] = "Lider"
                    writer.writerow(row)

            print(f"EXITO: Guardados {len(productos_totales)} productos de Lider en '{CSV_PATH}'")
        else:
            print("ERROR: No se pudo extraer ningun producto de Lider")

    finally:
        print("\nCerrando navegador...")
        time.sleep(5)
        driver.quit()
        print("Navegador cerrado")


if __name__ == "__main__":
    main()
