import { useEffect, useMemo, useState } from "react";
import {
  CERVEZA_CATS,
  CATEGORY_LABELS,
  PISCO_CATS,
  PROMO_COCA_CATS,
  PROMO_COCA_HIELO_CATS,
  fetchData,
  formatPrice,
} from "./data";
import { DEFAULT_THEME, LIDER_URL, STORE_THEMES } from "./theme";
import type { Item } from "./types";

type TabId = "pisco" | "promo" | "beer";

const tabConfig: Record<
  TabId,
  { title: string; categories: string[] }
> = {
  pisco: {
    title: "Piscos",
    categories: PISCO_CATS,
  },
  promo: { title: "Promos", categories: [...PROMO_COCA_CATS, ...PROMO_COCA_HIELO_CATS] },
  beer: { title: "Cervezas", categories: CERVEZA_CATS },
};

const storeThemeFor = (store: string) => STORE_THEMES[store] ?? DEFAULT_THEME;
const cardTheme = DEFAULT_THEME;

const STORE_LOGOS: Record<string, string> = {
  Jumbo: "/jumbo.png",
  Unimarc: "/Unimarc.png",
  Opera: "/Opera.png",
  Liquidos: "/Liquidos.jpeg",
  Lider: "/Lider.png",
};

const TagIcon = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="currentColor">
    <path d="M20 13.59 10.41 4H4v6.41L13.59 20 20 13.59ZM22.54 12l-11-11H2v9.54l11 11L22.54 12ZM6 7a2 2 0 1 1 4 0 2 2 0 0 1-4 0Z" />
  </svg>
);

const ExternalIcon = () => (
  <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="currentColor">
    <path d="M14 4h6v6h-2V7.41l-9.29 9.3-1.42-1.42 9.3-9.29H14V4z" />
    <path d="M5 5h5V3H3v7h2V5zM5 19h5v2H3v-7h2v5zM19 19h-5v2h7v-7h-2v5z" />
  </svg>
);

const StarIcon = () => (
  <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" style={{ verticalAlign: "middle", marginRight: 8 }}>
    <path
      fill="currentColor"
      d="M12 2 14.9 8.4 22 9.3l-5 4.8 1.2 7L12 17.6 5.8 21l1.2-7-5-4.7 7-.9z"
    />
  </svg>
);

function Card({ item, rank }: { item: Item; rank?: number }) {
  const theme = cardTheme;
  const storeTheme = storeThemeFor(item.Tienda);
  const storeLogo = STORE_LOGOS[item.Tienda];
  const price = formatPrice((item.precio as number) ?? 0);
  const catLabel = CATEGORY_LABELS[item.categoria] || item.categoria;
  const link = item.Tienda === "Lider" ? LIDER_URL : item.url || "#";
  const badgeBg = storeTheme.badge_bg || `linear-gradient(135deg, ${storeTheme.chip}, #ffffff55)`;
  const ribbonColor = rank === 1 ? "#d4af37" : rank === 2 ? "#c0c0c0" : rank === 3 ? "#cd7f32" : "#2b3a42";
  const medalColor = rank === 1 ? "#d8af25" : rank === 2 ? "#c0c0c0" : rank === 3 ? "#db7713" : "#2b3a42";

  return (
    <article
      className="card"
      style={{
        background: `linear-gradient(135deg, ${theme.bg} 0%, rgba(255,255,255,0.12) 100%)`,
        color: theme.text,
        borderLeft: rank ? `10px solid ${ribbonColor}` : undefined,
        paddingLeft: rank ? 12 : 12,
      }}
    >
      {rank && (
        <span className="rank-icon">
          <svg viewBox="0 0 24 24" aria-hidden="true" width="24" height="24">
            <circle
              cx="12"
              cy="13"
              r="11"
              fill={medalColor}
              stroke="rgba(0,0,0,0.25)"
              strokeWidth="1"
            />
            <text x="12" y="17" textAnchor="middle" fontSize="11" fontWeight="800" fill="#0b0f0f">
              {rank}
            </text>
          </svg>
        </span>
      )}
      <div className="pill" style={{ background: theme.chip }}>
        <span className="icon">
          <TagIcon />
        </span>
        {catLabel}
      </div>
      <div className="title">{item.nombre}</div>
      <div className="price">{price}</div>
      <div className="store-row">
        <span className="store-badge" style={{ background: badgeBg, color: storeTheme.text, border: "1px solid #000" }}>
          {storeLogo ? (
            <img src={storeLogo} alt={item.Tienda} className="store-logo" loading="lazy" />
          ) : (
            item.Tienda
          )}
        </span>
        <a className="store-link" href={link} target="_blank" rel="noreferrer" style={{ color: storeTheme.text }}>
          <span className="icon">
            <ExternalIcon />
          </span>{" "}
          Ver en tienda
        </a>
      </div>
    </article>
  );
}

function CategoryBlock({
  title,
  items,
  cokeMin,
  onCokeMinChange,
}: {
  title: string;
  items: Item[];
  cokeMin?: number;
  onCokeMinChange?: (v: number) => void;
}) {
  if (!items.length) return null;
  const filtered = title === CATEGORY_LABELS.coca_cola && cokeMin ? items.filter((i) => (i.precio as number) > cokeMin) : items;
  const top = filtered.slice(0, 4);
  if (!top.length) return null;

  return (
    <details className="expander">
      <summary>{title}</summary>
      {title === CATEGORY_LABELS.coca_cola && onCokeMinChange && (
        <div className="field">
          <label>Precio minimo Coca Cola</label>
          <input
            type="number"
            min={0}
            step={100}
            defaultValue={cokeMin ?? 1000}
            onChange={(e) => onCokeMinChange(Number(e.target.value))}
          />
        </div>
      )}
      <div className="grid">
        {top.map((item, idx) => (
          <Card key={`${item.nombre}-${idx}`} item={item} rank={idx + 1 <= 4 ? idx + 1 : undefined} />
        ))}
      </div>
    </details>
  );
}

function parseBrandInput(value: string | undefined): string[] {
  if (!value) return [];
  return value
    .split(/[;,]+/)
    .map((v) => v.trim().toLowerCase())
    .filter(Boolean);
}

export default function App() {
  const [data, setData] = useState<Item[]>([]);
  const [activeTab, setActiveTab] = useState<TabId>("pisco");
  const [storeFilter, setStoreFilter] = useState<Record<TabId, string>>({ pisco: "Todas", promo: "Todas", beer: "Todas" });
  const [brandSearch, setBrandSearch] = useState<Record<TabId, string>>({ pisco: "", promo: "", beer: "" });
  const [cokeMinPrice, setCokeMinPrice] = useState(1000);

  useEffect(() => {
    fetchData().then(setData).catch((e) => console.error(e));
  }, []);

  const stores = useMemo(() => ["Todas", ...Array.from(new Set(data.map((d) => d.Tienda))).sort()], [data]);
  const filteredByTab = useMemo(() => {
    const activeCategories = tabConfig[activeTab].categories;
    const subset = storeFilter[activeTab] === "Todas" ? data : data.filter((d) => d.Tienda === storeFilter[activeTab]);
    const searchTerms = parseBrandInput(brandSearch[activeTab]);
    const byCategory = subset.filter((d) => activeCategories.includes(d.categoria));
    if (!searchTerms.length) return byCategory;
    return byCategory.filter((d) => {
      const brand = (d.marca_base || "").toLowerCase();
      return searchTerms.some((term) => brand.includes(term));
    });
  }, [data, activeTab, storeFilter, brandSearch]);

  const brandOptions = useMemo(() => {
    const options = new Set<string>();
    filteredByTab.forEach((d) => {
      if (d.marca_base) options.add((d.marca_base || "").toLowerCase());
    });
    return Array.from(options)
      .map((b) => b.replace(/^\w/, (c) => c.toUpperCase()))
      .sort();
  }, [filteredByTab]);

  const sections = tabConfig[activeTab].categories.map((cat) => ({
    key: cat,
    title: CATEGORY_LABELS[cat] || cat,
    items: filteredByTab.filter((d) => d.categoria === cat).sort((a, b) => ((a.precio as number) ?? 0) - ((b.precio as number) ?? 0)),
  }));

  const topBeer = useMemo(() => {
    if (activeTab !== "beer") return [] as Item[];
    return filteredByTab
      .filter((d) => d.price_per_l && d.vol_ml_total)
      .sort((a, b) => ((a.price_per_l as number) ?? 0) - ((b.price_per_l as number) ?? 0))
      .slice(0, 4);
  }, [filteredByTab, activeTab]);

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">
            <img src="/Copetex.png" alt="Copetex" />
          </div>
        </div>
        <nav className="nav">
          {(Object.keys(tabConfig) as TabId[]).map((id) => (
            <button
              key={id}
              className={`nav-item ${activeTab === id ? "active" : ""}`}
              onClick={() => setActiveTab(id)}
            >
              <span>{tabConfig[id].title}</span>
              <span className="nav-dot" />
            </button>
          ))}
        </nav>
      </aside>

      <div className="page">
        <header className="hero">
          <div className="hero-text">
            <p className="eyebrow">Radar de ofertas</p>
            <h1>Bebidas y promos con estilo</h1>
            <p className="subtitle">Busca los mejores precios por tienda.</p>
            <div className="hero-line">Curado para inspirar compras inteligentes, al estilo Knasta.</div>
          </div>
        </header>

        <section className="controls">
          <div className="field">
            <label>Filtrar por tienda</label>
            <select
              value={storeFilter[activeTab]}
              onChange={(e) => setStoreFilter({ ...storeFilter, [activeTab]: e.target.value })}
            >
              {stores.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Buscar por marca (separadas por coma)</label>
            <input
              type="text"
              list={`brands-${activeTab}`}
              placeholder="Ej: Mistral, Alto del Carmen"
              value={brandSearch[activeTab] || ""}
              onChange={(e) => setBrandSearch({ ...brandSearch, [activeTab]: e.target.value })}
            />
            <datalist id={`brands-${activeTab}`}>
              {brandOptions.map((b) => (
                <option key={b} value={b} />
              ))}
            </datalist>
          </div>
        </section>

        {activeTab === "beer" && topBeer.length > 0 && (
          <section>
            <h2 className="section-title">
              <StarIcon /> Top 4 cervezas por precio/L
            </h2>
          <div className="grid">
            {topBeer.map((item, idx) => (
              <Card key={`${item.nombre}-${idx}`} item={item} rank={idx + 1} />
            ))}
          </div>
        </section>
      )}

        <section>
          {sections.map((sec) => (
            <CategoryBlock
              key={sec.key}
              title={sec.title}
              items={sec.items}
              cokeMin={cokeMinPrice}
              onCokeMinChange={sec.key === "coca_cola" ? (v) => setCokeMinPrice(v) : undefined}
            />
          ))}
        </section>
      </div>
    </div>
  );
}
