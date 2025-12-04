export type Store =
  | "Jumbo"
  | "Unimarc"
  | "Opera"
  | "Liquidos"
  | "Lider"
  | "Oxxo"
  | "OKmarket"
  | string;

export type Item = {
  nombre: string;
  precio_text?: string;
  precio_num?: number | string;
  precio?: number | null;
  url?: string;
  categoria: string;
  scraped_at?: string;
  Tienda: Store;
  marca?: string;
  marca_base?: string;
  vol_ml_unit?: number | null;
  pack_count?: number;
  vol_ml_total?: number | null;
  price_per_l?: number | null;
};

export type Theme = {
  bg: string;
  chip: string;
  text: string;
  link: string;
  badge_bg?: string;
};
