import Papa from "papaparse";
import type { Item } from "./types";

export const CATEGORY_LABELS: Record<string, string> = {
  piscos: "Piscos",
  piscos_1L: "Pisco Litro",
  piscos_750: "Pisco 750",
  "Promo pisco": "Promo Pisco",
  coca_cola: "Coca Cola",
  "Promo coca": "Promo Coca",
  hielo: "Hielo",
  "Promo 750 + coca": "Promo 750 + Coca",
  "Promo 1L + coca": "Promo 1L + Coca",
  "Promo 1.5L + coca": "Promo 1.5L + Coca",
  "Promo 750 + coca + hielo": "Promo 750 + Coca + Hielo",
  "Promo 1L + coca + hielo": "Promo 1L + Coca + Hielo",
  cervezas: "Cervezas",
  Cerveza_Grande: "Cerveza Grande",
  Cerveza_Gigante: "Cerveza Gigante",
  Pack_6_Cerveza: "Pack 6 Cerveza",
  Pack_12_Cerveza: "Pack 12 Cerveza",
  Pack_18_Cerveza: "Pack 18 Cerveza",
  Pack_24_Cerveza: "Pack 24 Cerveza",
  Pack_6_Cerveza_Grande: "Pack 6 Cerveza Grande",
  Pack_12_Cerveza_Grande: "Pack 12 Cerveza Grande",
  Pack_24_Cerveza_Grande: "Pack 24 Cerveza Grande",
};

export const PISCO_CATS = [
  "piscos_1L",
  "piscos_750",
  "Promo pisco",
  "coca_cola",
  "Promo coca",
  "hielo",
];

export const PROMO_COCA_CATS = ["Promo 750 + coca", "Promo 1L + coca", "Promo 1.5L + coca"];
export const PROMO_COCA_HIELO_CATS = ["Promo 750 + coca + hielo", "Promo 1L + coca + hielo"];
export const CERVEZA_CATS = [
  "cervezas",
  "Cerveza_Grande",
  "Cerveza_Gigante",
  "Pack_6_Cerveza",
  "Pack_12_Cerveza",
  "Pack_18_Cerveza",
  "Pack_24_Cerveza",
  "Pack_6_Cerveza_Grande",
  "Pack_12_Cerveza_Grande",
  "Pack_24_Cerveza_Grande",
];

const genericPrefixes = new Set([
  "pisco",
  "cerveza",
  "promo",
  "promocion",
  "promoción",
  "pack",
  "caja",
  "bebida",
  "combo",
]);

const brandStopWords = new Set([
  ...genericPrefixes,
  "coca",
  "cola",
  "hielo",
  "doble",
  "destilado",
  "destilada",
  "extra",
  "unidades",
  "unidad",
  "litro",
  "litros",
  "l",
  "lt",
  "ml",
  "cc",
]);

function normalizeTokens(name?: string): string[] {
  if (!name) return [];
  const text = name
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^\w ]+/g, " ")
    .toLowerCase();
  return text
    .split(" ")
    .map((t) => t.trim())
    .filter(Boolean);
}

function leadingBrandTokens(tokens: string[], limit = 3): string[] {
  const picked: string[] = [];
  for (const tok of tokens) {
    if (/^\d/.test(tok)) break;
    if (/^\d+(ml|cc|l|lt)?$/.test(tok)) break;
    if (brandStopWords.has(tok)) break;
    picked.push(tok);
    if (picked.length >= limit) break;
  }
  return picked;
}

export function parseVolumeMl(name?: string): number | null {
  if (!name) return null;
  const text = name.toLowerCase();
  const ml = text.match(/(\d{2,5})\s*(ml|cc)\b/);
  if (ml) return Number(ml[1]);
  const l = text.match(/(\d+(?:[.,]\d+)?)\s*(l|lt|litro|litros)\b/);
  if (l) {
    const num = parseFloat(l[1].replace(",", "."));
    if (!isNaN(num)) return Math.round(num * 1000);
  }
  return null;
}

export function parsePackCount(name?: string): number {
  if (!name) return 1;
  const text = name.toLowerCase();
  const patterns = [/\bpack\s*(\d{1,2})\b/, /\b(\d{1,2})\s*x\b/, /\bx\s*(\d{1,2})\b/, /\b(\d{1,2})\s*un\b/];
  for (const pat of patterns) {
    const m = text.match(pat);
    if (m) return Number(m[1]) || 1;
  }
  return 1;
}

export function extractBrand(name?: string): string {
  const tokens = normalizeTokens(name);
  while (tokens.length && genericPrefixes.has(tokens[0])) tokens.shift();
  const picked = leadingBrandTokens(tokens);
  if (picked.length) return picked.map((t) => t.replace(/^\w/, (c) => c.toUpperCase())).join(" ");
  return tokens[0] ? tokens[0].replace(/^\w/, (c) => c.toUpperCase()) : "";
}

export function brandBase(name?: string): string {
  const tokens = normalizeTokens(name);
  while (tokens.length && genericPrefixes.has(tokens[0])) tokens.shift();
  const picked = leadingBrandTokens(tokens);
  return picked.join(" ");
}

export function formatPrice(value: number): string {
  return new Intl.NumberFormat("es-CL", { style: "currency", currency: "CLP", maximumFractionDigits: 0 }).format(value);
}

function toNumber(raw: number | string | undefined): number | null {
  if (raw === undefined || raw === null) return null;
  const asStr = String(raw).replace(/[^\d.,-]/g, "");
  const normalized = asStr.includes(",") && asStr.lastIndexOf(",") > asStr.lastIndexOf(".")
    ? asStr.replace(/\./g, "").replace(",", ".")
    : asStr.replace(/,/g, "");
  const num = Number(normalized);
  return isNaN(num) ? null : num;
}

export async function fetchData(): Promise<Item[]> {
  return new Promise((resolve, reject) => {
    Papa.parse<Item>("/BaseDatos.csv", {
      download: true,
      header: true,
      dynamicTyping: false,
      skipEmptyLines: true,
      complete: (results: Papa.ParseResult<Item>) => {
        const parsed = results.data
          .filter((d: Item) => d && d.categoria && d.Tienda)
          .map((row: Item) => {
            const precio = toNumber(row.precio_num) ?? toNumber(row.precio_text);
            const volMlUnit = parseVolumeMl(row.nombre);
            const packCount = parsePackCount(row.nombre);
            const volMlTotal = volMlUnit ? volMlUnit * Math.max(packCount || 1, 1) : null;
            const ppl = volMlTotal && precio && precio > 0 ? precio / (volMlTotal / 1000) : null;
            const marca = extractBrand(row.nombre);
            const marca_base = brandBase(row.nombre);
            return {
              ...row,
              precio,
              marca,
              marca_base,
              vol_ml_unit: volMlUnit,
              pack_count: packCount,
              vol_ml_total: volMlTotal,
              price_per_l: ppl,
            } as Item;
          })
          .filter((r: Item) => (r.precio ?? 0) > 0 && r.categoria && r.Tienda);
        resolve(parsed);
      },
      error: (err: any) => reject(err as Error),
    });
  });
}
