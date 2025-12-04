import type { Theme } from "./types";

export const DEFAULT_THEME: Theme = {
  bg: "#F3DD92",
  chip: "#d8c99b",
  text: "#000000",
  link: "#d0b80a",
};

export const STORE_THEMES: Record<string, Theme> = {
  Jumbo: {
    bg: "linear-gradient(135deg, #2ccb43 0%, #2ccb43 50%, #ffffff 100%)",
    chip: "#17d136",
    text: "#0b1d0f",
    link: "#02921a",
  },
  Unimarc: {
    bg: "linear-gradient(135deg, #f32840 0%, #f32840 40%, #ffffff 100%)",
    chip: "#ec1329",
    text: "#43080b",
    link: "#f32840",
  },
  Opera: {
    bg: "linear-gradient(135deg, #ffeab0 0%, #ffeab0 35%, #9cc6ff 100%)",
    chip: "#cfc75ce6",
    badge_bg: "linear-gradient(135deg, #ffeab0, #9cc6ff)",
    text: "#1a2d5a",
    link: "#28488c",
  },
  Liquidos: {
    bg: "linear-gradient(150deg, #ffe05d 0%, #0a0a0a 80%)",
    chip: "#ffc107",
    badge_bg: "linear-gradient(135deg, #ffc107, #0a0a0a)",
    text: "#111111",
    link: "#070600",
  },
  Lider: {
    bg: "linear-gradient(135deg, #2878ff 0%, #2878ff 50% , #ffffff 100%)",
    chip: "#04378a",
    text: "#000000",
    link: "#000000",
  },
  Oxxo: {
    bg: "linear-gradient(135deg, #ffd4d4, #ffe66d)",
    chip: "#ce1f1f",
    text: "#4a0f0f",
    link: "#ce1f1f",
  },
  OKmarket: {
    bg: "linear-gradient(135deg, #d8ffd8, #e6d6ff)",
    chip: "#3aaf58",
    text: "#1a1a1a",
    link: "#6a1b9a",
  },
};

export const LIDER_URL =
  "https://www.lider.cl/inicio?utm_source=google&utm_medium=search&utm_campaign=walp_ce_cl_brand_conversion_pure-brand-ce&utm_content=brand_search_black&gclsrc=aw.ds&gad_source=1&gad_campaignid=21327522873&gbraid=0AAAAAo2ym9hNKnrnuhWJQOHqfPxI5wrPm&gclid=CjwKCAiAlfvIBhA6EiwAcErpySmowCAx78hC1_gs8MAB7ZetKBTSd_qUfY81rEAFLo2L0rb5e5NU3xoCcj0QAvD_BwE";
