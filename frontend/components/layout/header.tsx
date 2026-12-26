"use client";

import { Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/shared/theme-toggle";

type HeaderProps = { onToggle: () => void; pathname: string };

export function Header({ onToggle, pathname }: HeaderProps) {
  const titles: Record<string, string> = { "/dashboard": "Overview", "/workflow": "AI Workflow", "/datasets": "Datasets", "/dashboards": "Dashboards", "/reports": "Reports", "/history": "Execution History", "/settings": "Settings" };
  const title = titles[pathname] ?? pathname.split("/")[1]?.replaceAll("-", " ") ?? "Overview";
  const pageTitle = title.replace(/\b\w/g, (char) => char.toUpperCase());
  return <header className="relative z-30 flex h-16 shrink-0 items-center justify-between border-b border-border bg-background px-4 sm:px-6">
    <div className="flex min-w-0 items-center gap-3"><Button aria-label="Toggle sidebar" className="hidden lg:inline-flex" onClick={onToggle} size="icon" variant="ghost"><Menu /></Button><Button aria-label="Buka navigasi" className="lg:hidden" onClick={onToggle} size="icon" variant="ghost"><Menu /></Button><div className="min-w-0"><div className="flex items-center gap-2 text-xs text-muted-foreground"><span>DataPilot AI</span><span>/</span><span className="capitalize">{pageTitle}</span></div><h1 className="truncate text-base font-semibold sm:text-lg">{pageTitle}</h1></div></div>
    <div className="flex items-center gap-2"><ThemeToggle /></div>
  </header>;
}
