import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        "clinical-record": {
          DEFAULT: "#0284C7",
          light: "#E0F2FE",
          dark: "#0369A1",
        },
        "ai-advisory": {
          DEFAULT: "#7C3AED",
          light: "#EDE9FE",
          dark: "#6D28D9",
        },
        "ood-guard": {
          DEFAULT: "#475569",
          light: "#F1F5F9",
          dark: "#334155",
        },
        "acuity-low": {
          DEFAULT: "#059669",
          light: "#D1FAE5",
          dark: "#047857",
        },
        "acuity-medium": {
          DEFAULT: "#F59E0B",
          light: "#FEF3C7",
          dark: "#D97706",
        },
        "acuity-high": {
          DEFAULT: "#E11D48",
          light: "#FFE4E6",
          dark: "#BE123C",
        },
        emergency: {
          DEFAULT: "#E11D48",
          light: "#FFE4E6",
          dark: "#9F1239",
        },
      },
      fontFamily: {
        sans: [
          "var(--font-sans)",
          "Inter",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
        mono: [
          "var(--font-mono)",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "Monaco",
          "Consolas",
          "monospace",
        ],
      },
    },
  },
  plugins: [],
};

export default config;
