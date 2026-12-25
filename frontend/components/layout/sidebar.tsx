"use client";

import Link from "next/link";
import { LogOut, Sparkles, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { navigationItems } from "@/components/layout/navigation";

type SidebarProps = { collapsed: boolean; mobileOpen: boolean; onClose: () => void; pathname: string };

export function Sidebar({ collapsed, mobileOpen, onClose, pathname }: SidebarProps) {
  return (
    <>
      {mobileOpen && <button aria-label="Tutup navigasi" className="fixed inset-0 z-40 bg-slate-950/40 lg:hidden" onClick={onClose} />}
      <aside className={cn(
        "fixed inset-y-0 left-0 z-50 flex w-60 flex-col border-r border-sidebar-border bg-sidebar transition-[transform,width] duration-200 lg:static lg:z-auto lg:translate-x-0",
        collapsed && "lg:w-16",
        mobileOpen ? "translate-x-0" : "-translate-x-full",
      )} aria-label="Navigasi utama">
        <div className="flex h-16 shrink-0 items-center border-b border-sidebar-border px-4">
          <Link href="/dashboard" className="flex min-w-0 items-center gap-3 rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-ring" onClick={onClose}>
            <span className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-sidebar-primary text-sidebar-primary-foreground"><Sparkles className="size-4" /></span>
            {!collapsed && <span className="truncate text-base font-semibold text-sidebar-foreground">DataPilot AI</span>}
          </Link>
          <button className="ml-auto rounded-md p-2 text-muted-foreground hover:bg-sidebar-accent lg:hidden" aria-label="Tutup navigasi" onClick={onClose}><X className="size-4" /></button>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto p-3" aria-label="Menu aplikasi">
          {navigationItems.map(({ label, href, icon: Icon }) => {
            const active = pathname === href || pathname.startsWith(`${href}/`);
            return <Link key={href} href={href} onClick={onClose} aria-current={active ? "page" : undefined} title={collapsed ? label : undefined} className={cn("flex h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium text-sidebar-foreground/75 outline-none transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground focus-visible:ring-2 focus-visible:ring-ring", active && "bg-sidebar-primary/10 text-sidebar-primary", collapsed && "justify-center px-0")}><Icon className="size-4 shrink-0" /><span className={cn(collapsed && "lg:hidden")}>{label}</span></Link>;
          })}
        </nav>
        <div className="border-t border-sidebar-border p-3"><button type="button" title={collapsed ? "Keluar" : undefined} className={cn("flex h-10 w-full items-center gap-3 rounded-lg px-3 text-sm font-medium text-sidebar-foreground/75 outline-none hover:bg-sidebar-accent hover:text-sidebar-accent-foreground focus-visible:ring-2 focus-visible:ring-ring", collapsed && "justify-center px-0")} onClick={() => window.alert("Logout simulasi berhasil.")}><LogOut className="size-4 shrink-0" /><span className={cn(collapsed && "lg:hidden")}>Logout</span></button></div>
      </aside>
    </>
  );
}
