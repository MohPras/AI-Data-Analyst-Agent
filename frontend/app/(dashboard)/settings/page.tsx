"use client";

import { CheckCircle2, Info, Moon, Save, Sun } from "lucide-react";
import { useState, useSyncExternalStore } from "react";
import { useTheme } from "next-themes";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/shared/page-header";

const themes = [
  ["light", "Light Mode", Sun],
  ["dark", "Dark Mode", Moon],
  ["system", "System Mode", Info],
] as const;

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [saved, setSaved] = useState(false);
  const mounted = useSyncExternalStore(
    () => () => undefined,
    () => true,
    () => false,
  );
  return <div className="mx-auto max-w-4xl space-y-6">
    <PageHeader title="Settings" description="Atur preferensi tampilan workspace DataPilot AI." />
    <section className="rounded-xl border border-border bg-card p-5 sm:p-6">
      <h3 className="font-semibold">Appearance</h3>
      <p className="mt-1 text-sm text-muted-foreground">Pilih tampilan yang paling nyaman untuk bekerja.</p>
      <div className="mt-4 grid gap-3 sm:grid-cols-3">{themes.map(([value, label, Icon]) => { const active = mounted && theme === value; return <button key={value} onClick={() => setTheme(value)} className={`flex items-center gap-3 rounded-xl border p-4 text-left ${active ? "border-primary bg-primary/10" : "border-border hover:bg-muted"}`}><Icon className="size-5" /><span className="text-sm font-medium">{label}</span>{active && <CheckCircle2 className="ml-auto size-4 text-primary" />}</button>; })}</div>
    </section>
    <section className="rounded-xl border border-border bg-card p-5 sm:p-6"><div className="flex items-start gap-3"><Info className="mt-0.5 size-5 text-primary" /><div><h3 className="font-semibold">Tentang DataPilot AI</h3><p className="mt-2 text-sm leading-6 text-muted-foreground">DataPilot AI adalah workspace single-user untuk mengeksplorasi dataset, menjalankan analisis, dan berinteraksi dengan AI Data Analyst Agent. Semua data pada versi ini adalah mock/demo dan belum terhubung ke backend atau model AI production.</p></div></div></section>
    <div className="flex items-center gap-3"><Button onClick={() => { setSaved(true); window.setTimeout(() => setSaved(false), 2000); }}><Save /> Simpan preferensi</Button>{saved && <span className="text-sm text-success">Preferensi tersimpan dalam mode demo.</span>}</div>
  </div>;
}
