"use client";

import { useMemo, useState } from "react";
import { BarChart3, Database, GripVertical, LayoutDashboard, Search, Sparkles, WandSparkles } from "lucide-react";
import { categoryLabels, categoryOrder, operatorCatalog, type OperatorDefinition } from "@/lib/workflow-catalog";
import type { OperatorCategory } from "@/types/workflow";

const icons: Record<OperatorCategory, typeof Database> = { dataset: Database, preprocessing: WandSparkles, analysis: BarChart3, visualization: LayoutDashboard, output: Sparkles };
const colors: Record<OperatorCategory, string> = { dataset: "text-blue-600 bg-blue-500/10", preprocessing: "text-teal-600 bg-teal-500/10", analysis: "text-violet-600 bg-violet-500/10", visualization: "text-amber-600 bg-amber-500/10", output: "text-slate-600 bg-slate-500/10" };

type Props = { onAdd: (operator: OperatorDefinition) => void; open: boolean };

export function OperatorLibrary({ onAdd, open }: Props) {
  const [query, setQuery] = useState("");
  const [expanded, setExpanded] = useState<OperatorCategory[]>([]);
  const matching = useMemo(() => operatorCatalog.filter((item) => `${categoryLabels[item.category]} ${item.label} ${item.description}`.toLowerCase().includes(query.toLowerCase())), [query]);
  const isSearching = query.trim().length > 0;
  const toggle = (category: OperatorCategory) => setExpanded((current) => current.includes(category) ? current.filter((item) => item !== category) : [...current, category]);
  return <aside className={`${open ? "" : "hidden"} min-h-0 overflow-y-auto rounded-3xl border border-border bg-card p-5`} aria-label="Node Library"><div className="mb-5 flex items-center justify-between"><h2 className="text-2xl font-semibold tracking-tight">Node Library</h2></div><div className="relative mb-4"><Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" /><input value={query} onChange={(event) => { const value = event.target.value; setQuery(value); if (value.trim()) setExpanded(categoryOrder.filter((category) => operatorCatalog.some((item) => item.category === category && `${item.label} ${item.description}`.toLowerCase().includes(value.toLowerCase())))); else setExpanded([]); }} placeholder="Cari operator..." className="h-9 w-full rounded-lg border border-input bg-background pl-8 pr-2 text-sm outline-none focus:ring-2 focus:ring-ring" aria-label="Cari operator" /></div>{categoryOrder.map((category) => { const items = matching.filter((item) => item.category === category); if (isSearching && items.length === 0) return null; const CategoryIcon = icons[category]; const isOpen = expanded.includes(category); const total = operatorCatalog.filter((item) => item.category === category).length; return <div key={category}><button type="button" onClick={() => toggle(category)} className="flex min-h-14 w-full items-center gap-3 rounded-xl px-2 py-2 text-left transition-colors hover:bg-muted" aria-expanded={isOpen}><span className={`flex size-9 items-center justify-center rounded-lg ${colors[category]}`}><CategoryIcon className="size-5" /></span><span className="flex-1 text-base font-medium">{categoryLabels[category]}</span><span className="text-base text-muted-foreground">{total}</span></button>{isOpen && <div className="mb-2 ml-8 border-l border-border pl-3" role="list">{items.map((item) => <button key={item.id} type="button" draggable onDragStart={(event) => event.dataTransfer.setData("operator", item.id)} onClick={() => onAdd(item)} title={item.description} className="flex w-full items-center gap-2 rounded-lg px-2 py-2 text-left text-sm text-muted-foreground transition-colors hover:bg-muted hover:text-foreground" role="listitem"><GripVertical className="size-3 shrink-0" />{item.label}</button>)}</div>}</div>; })}{isSearching && matching.length === 0 && <p className="p-3 text-center text-sm text-muted-foreground">Operator tidak ditemukan.</p>}</aside>;
}
