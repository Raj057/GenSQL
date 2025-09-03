/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    container: { center: true, padding: "1rem" },
    extend: {
      colors: {
        border: "hsl(240 5% 84%)",
        input: "hsl(240 5% 96%)",
        ring: "hsl(240 5% 65%)",
        background: "hsl(0 0% 100%)",
        foreground: "hsl(240 10% 3.9%)",
        primary: { DEFAULT: "hsl(240 5% 10%)", foreground: "hsl(0 0% 100%)" },
        muted: { DEFAULT: "hsl(240 4% 95%)", foreground: "hsl(240 3.8% 46%)" },
      },
      borderRadius: {
        xl: "1rem",
        "2xl": "1.25rem",
      },
      boxShadow: {
        soft: "0 6px 20px rgba(0,0,0,0.06)",
      },
    },
  },
  plugins: [],
};
