"use client";

import { useMemo, useState } from "react";
import { Check, X } from "lucide-react";

type Props = {
  value: string[];
  options: string[];
  onChange: (value: string[]) => void;
  required?: boolean;
  loading?: boolean;
  emptyMessage?: string;
};

export function ColumnMultiSelect({ value, options, onChange, required = false, loading = false, emptyMessage = "Belum ada kolom tersedia." }: Props) {
  const [query, setQuery] = useState("");
  const filtered = useMemo(() => options.filter((option) => option.toLowerCase().includes(query.toLowerCase())), [options, query]);
  const toggle = (column: string) => onChange(value.includes(column) ? value.filter((item) => item !== column) : [...value, column]);
  return <div className="space-y-2 rounded-md border border-input bg-background p-2">
    <div className="flex flex-wrap gap-1">
      {value.map((column) => <button key={column} type="button" onClick={() => toggle(column)} className="inline-flex items-center gap-1 rounded-full bg-primary/10 px-2 py-1 text-xs text-primary" aria-label={`Hapus ${column}`}><span>{column}</span><X className="size-3" /></button>)}
      {value.length > 0 && <button type="button" onClick={() => onChange([])} className="ml-auto text-xs text-muted-foreground hover:text-foreground">Hapus semua</button>}
    </div>
    <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Cari kolom..." className="h-8 w-full rounded border border-input bg-transparent px-2 text-sm outline-none focus:ring-2 focus:ring-ring" aria-label="Cari kolom" />
    <div className="max-h-36 space-y-1 overflow-y-auto" role="listbox" aria-multiselectable="true" aria-required={required}>
      {loading && <p className="p-2 text-xs text-muted-foreground">Memuat kolom...</p>}
      {!loading && filtered.map((column) => <button key={column} type="button" onClick={() => toggle(column)} className="flex w-full items-center gap-2 rounded px-2 py-1.5 text-left text-xs hover:bg-muted" role="option" aria-selected={value.includes(column)}><span className={`flex size-4 items-center justify-center rounded border ${value.includes(column) ? "border-primary bg-primary text-primary-foreground" : "border-input"}`}>{value.includes(column) && <Check className="size-3" />}</span>{column}</button>)}
      {!loading && filtered.length === 0 && <p className="p-2 text-xs text-muted-foreground">{emptyMessage}</p>}
    </div>
  </div>;
}
