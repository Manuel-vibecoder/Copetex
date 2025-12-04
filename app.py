import pandas as pd
from flask import Flask, render_template
import os

app = Flask(__name__)

CSV_PATH = os.path.join(os.path.dirname(__file__), 'radar-ofertas', 'public', 'BaseDatos.csv')
# Fallback if path is different in dev
if not os.path.exists(CSV_PATH):
    CSV_PATH = 'BaseDatos.csv'

def load_data():
    if not os.path.exists(CSV_PATH):
        return []
    try:
        df = pd.read_csv(CSV_PATH)
        # Ensure numeric price for sorting
        df['precio_num'] = pd.to_numeric(df['precio_num'], errors='coerce').fillna(0)
        return df.to_dict('records')
    except Exception as e:
        print(f"Error loading CSV: {e}")
        return []

def get_top_5_cheapest(products):
    # Sort by price ascending and take top 5
    return sorted(products, key=lambda x: x['precio_num'])[:5]

@app.route('/')
def index():
    data = load_data()
    
    # --- PISCO TAB ---
    # Categories: piscos, piscos_1L, piscos_750, Promo pisco, coca_cola, Promo coca, hielo
    pisco_cats = ['piscos', 'piscos_1L', 'piscos_750', 'Promo pisco', 'coca_cola', 'Promo coca', 'hielo']
    pisco_data = {}
    
    for cat in pisco_cats:
        # Filter by category
        items = [p for p in data if p.get('categoria') == cat]
        # Get Top 5 cheapest
        pisco_data[cat] = get_top_5_cheapest(items)

    # --- PROMO TAB ---
    # Promos con coca: Promo 750 + coca, Promo 1L + coca, Promo 1.5L + coca
    # Promos con coca y hielo: Promo 750 + coca + hielo, Promo 1L + coca + hielo
    promo_cats = [
        'Promo 750 + coca', 'Promo 1L + coca', 'Promo 1.5L + coca',
        'Promo 750 + coca + hielo', 'Promo 1L + coca + hielo'
    ]
    promo_data = {}
    for cat in promo_cats:
        items = [p for p in data if p.get('categoria') == cat]
        promo_data[cat] = sorted(items, key=lambda x: x['precio_num'])

    # --- CERVEZAS TAB ---
    # cervezas, Cerveza_Grande, Cerveza_Gigante
    # Promo Pack: Pack_6_Cerveza, Pack_12_Cerveza, Pack_18_Cerveza, Pack_24_Cerveza
    # Promo pack Grande: Pack_6_Cerveza_Grande, Pack_12_Cerveza_Grande, Pack_24_Cerveza_Grande
    cerveza_cats = [
        'cervezas', 'Cerveza_Grande', 'Cerveza_Gigante',
        'Pack_6_Cerveza', 'Pack_12_Cerveza', 'Pack_18_Cerveza', 'Pack_24_Cerveza',
        'Pack_6_Cerveza_Grande', 'Pack_12_Cerveza_Grande', 'Pack_24_Cerveza_Grande'
    ]
    cerveza_data = {}
    for cat in cerveza_cats:
        items = [p for p in data if p.get('categoria') == cat]
        cerveza_data[cat] = sorted(items, key=lambda x: x['precio_num'])

    # --- STATS ---
    total_products = len(data)
    last_update = "Desconocido"
    if data:
        # Sort by scraped_at descending to get latest
        try:
            latest_item = max(data, key=lambda x: x.get('scraped_at', ''))
            # Format date nicely if possible, or just use raw string
            last_update = latest_item.get('scraped_at', '').split('T')[0]
        except:
            pass

    return render_template('index.html', 
                           pisco_data=pisco_data, 
                           promo_data=promo_data, 
                           cerveza_data=cerveza_data,
                           total_products=total_products,
                           last_update=last_update)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
