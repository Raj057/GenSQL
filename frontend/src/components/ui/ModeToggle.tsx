import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";
import Button from "./button";
import { applyTheme, getInitialTheme } from "../../lib/theme";
import type { Theme } from "../../lib/theme";

export default function ModeToggle() {
  const [theme, setTheme] = useState<Theme>(() => getInitialTheme());

  useEffect(() => {
    applyTheme(theme);
    const onChange = (e: MediaQueryListEvent) => {
      if (localStorage.getItem("theme") === "system") applyTheme("system");
    };
    const mql = window.matchMedia("(prefers-color-scheme: dark)");
    mql.addEventListener("change", onChange);
    return () => mql.removeEventListener("change", onChange);
  }, [theme]);

  return (
    <div className="flex items-center gap-2">
      <Button
        variant="outline"
        onClick={() => setTheme(theme === "light" ? "dark" : "light")}
        title="Toggle theme"
      >
        <Sun className="h-4 w-4 hidden dark:block" />
        <Moon className="h-4 w-4 dark:hidden" />
      </Button>
      <select
        className="input !h-9 !py-1 !px-2"
        value={theme}
        onChange={(e) => setTheme(e.target.value as Theme)}
        title="Theme"
      >
        <option value="system">System</option>
        <option value="light">Light</option>
        <option value="dark">Dark</option>
      </select>
    </div>
  );
}
