"use client";

import { Check, Monitor, Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import { useSyncExternalStore } from "react";
import { Button } from "@/components/ui/button";

const themes = [
  { value: "light", label: "Terang", icon: Sun },
  { value: "dark", label: "Gelap", icon: Moon },
  { value: "system", label: "Sistem", icon: Monitor },
] as const;

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const mounted = useSyncExternalStore(
    () => () => undefined,
    () => true,
    () => false,
  );
  if (!mounted) return <Button aria-label="Pilih tema" size="icon" variant="outline" disabled />;
  return (
    <div className="flex items-center gap-1 rounded-lg border border-border bg-card p-1" aria-label="Pilih tema">
      {themes.map(({ value, label, icon: Icon }) => (
        <Button key={value} aria-label={`Gunakan tema ${label}`} aria-pressed={theme === value} onClick={() => setTheme(value)} size="icon-sm" variant={theme === value ? "secondary" : "ghost"}>
          <Icon /><span className="sr-only">{label}</span>
          {theme === value && <Check className="absolute -right-1 -top-1 size-3 rounded-full bg-primary text-primary-foreground" />}
        </Button>
      ))}
    </div>
  );
}
