import { clsx } from "clsx";

type Props = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "default" | "outline";
  size?: "sm" | "md";
};

export default function Button({
  className,
  variant = "default",
  size = "md",
  ...rest
}: Props) {
  const base =
    "inline-flex items-center justify-center rounded-lg text-sm font-medium transition-colors " +
    "disabled:opacity-50 disabled:pointer-events-none";

  const sizes = size === "sm" ? "px-3 py-1.5" : "px-4 py-2";

  const variants = {
    // dark mode: white bg, dark text (always visible)
    default:
      "bg-neutral-900 text-white hover:bg-neutral-800 " +
      "dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200",
    // dark mode: transparent bg, white text (always visible) + border
    outline:
      "bg-transparent border border-neutral-300 text-neutral-900 hover:bg-neutral-100 " +
      "dark:border-neutral-700 dark:text-white dark:hover:bg-neutral-800",
  } as const;

  return (
    <button className={clsx(base, sizes, variants[variant], className)} {...rest} />
  );
}
