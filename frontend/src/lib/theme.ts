export type Theme = "light" | "dark" | "system";

export function getInitialTheme(): Theme {
  const stored = localStorage.getItem("theme") as Theme | null;
  return stored ?? "system";
}

export function applyTheme(theme: Theme) {
  const root = document.documentElement;
  const isSystemDark =
    window.matchMedia &&
    window.matchMedia("(prefers-color-scheme: dark)").matches;

  const effective = theme === "system" ? (isSystemDark ? "dark" : "light") : theme;

  root.classList.toggle("dark", effective === "dark");
  localStorage.setItem("theme", theme);
}
