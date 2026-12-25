import type { LucideIcon } from "lucide-react";

export function PlaceholderPage({ title, description, icon: Icon }: { title: string; description: string; icon: LucideIcon }) {
  return <div className="mx-auto flex min-h-[calc(100vh-7rem)] max-w-5xl flex-col justify-center"><div className="rounded-2xl border border-border bg-card p-8 text-center shadow-sm sm:p-12"><span className="mx-auto flex size-14 items-center justify-center rounded-2xl bg-primary/10 text-primary"><Icon className="size-7" /></span><p className="mt-6 text-xs font-medium uppercase tracking-wider text-primary">DataPilot AI</p><h2 className="mt-2 text-2xl font-semibold">{title}</h2><p className="mx-auto mt-3 max-w-md text-sm leading-6 text-muted-foreground">{description}</p><div className="mx-auto mt-6 inline-flex rounded-full bg-muted px-3 py-1.5 text-xs text-muted-foreground">Halaman siap dikembangkan pada tahap berikutnya</div></div></div>;
}
