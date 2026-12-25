"use client";

import { usePathname } from "next/navigation";
import { Suspense } from "react";
import { useState } from "react";
import { Header } from "@/components/layout/header";
import { Sidebar } from "@/components/layout/sidebar";

function AppShellContent({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  return <div className="flex min-h-screen bg-background"><Sidebar collapsed={collapsed} mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} pathname={pathname} /><div className="flex min-w-0 flex-1 flex-col"><Header onToggle={() => (window.innerWidth < 1024 ? setMobileOpen(true) : setCollapsed((value) => !value))} pathname={pathname} /><main className="min-w-0 flex-1 overflow-x-hidden p-4 sm:p-6">{children}</main></div></div>;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return <Suspense fallback={<div className="min-h-screen bg-background" />}>{<AppShellContent>{children}</AppShellContent>}</Suspense>;
}
