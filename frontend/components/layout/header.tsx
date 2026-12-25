"use client";

import { Bell, ChevronDown, Menu } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/shared/theme-toggle";

type HeaderProps = { onToggle: () => void; pathname: string };

export function Header({ onToggle, pathname }: HeaderProps) {
  const [profileOpen, setProfileOpen] = useState(false);
  const title = pathname === "/dashboard" ? "Dashboard" : pathname.split("/")[1]?.replace("-", " ") ?? "Dashboard";
  const pageTitle = title.replace(/\b\w/g, (char) => char.toUpperCase());
  return <header className="relative z-30 flex h-16 shrink-0 items-center justify-between border-b border-border bg-background px-4 sm:px-6">
    <div className="flex min-w-0 items-center gap-3"><Button aria-label="Toggle sidebar" className="hidden lg:inline-flex" onClick={onToggle} size="icon" variant="ghost"><Menu /></Button><Button aria-label="Buka navigasi" className="lg:hidden" onClick={onToggle} size="icon" variant="ghost"><Menu /></Button><div className="min-w-0"><div className="flex items-center gap-2 text-xs text-muted-foreground"><span>DataPilot AI</span><span>/</span><span className="capitalize">{pageTitle}</span></div><h1 className="truncate text-base font-semibold sm:text-lg">{pageTitle}</h1></div></div>
    <div className="flex items-center gap-2"><ThemeToggle /><Button aria-label="Notifikasi" size="icon" variant="ghost"><Bell /></Button><div className="relative"><Button aria-expanded={profileOpen} aria-haspopup="menu" className="gap-2 px-2" onClick={() => setProfileOpen((value) => !value)} variant="ghost"><span className="flex size-8 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">AR</span><span className="hidden text-left text-sm sm:block">Ari Ramadhan</span><ChevronDown className="hidden size-4 sm:block" /></Button>{profileOpen && <div className="absolute right-0 top-11 w-48 rounded-xl border border-border bg-popover p-1 shadow-lg" role="menu"><div className="border-b border-border px-3 py-2"><p className="text-sm font-medium">Ari Ramadhan</p><p className="text-xs text-muted-foreground">ari@datapilot.ai</p></div><button className="mt-1 w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-muted" role="menuitem" onClick={() => setProfileOpen(false)}>Profil saya</button><button className="w-full rounded-lg px-3 py-2 text-left text-sm hover:bg-muted" role="menuitem" onClick={() => setProfileOpen(false)}>Pengaturan</button></div>}</div></div>
  </header>;
}
