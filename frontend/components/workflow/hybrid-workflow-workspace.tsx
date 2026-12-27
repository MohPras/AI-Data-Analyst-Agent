"use client";
import { predictSchemas, choices, type Column } from "@/lib/workflow-schema";

import { useEffect, useMemo, useState } from "react";
import { Background, Controls, Handle, MarkerType, Position, ReactFlow, addEdge, useEdgesState, useNodesState, type Edge, type Connection, type Node, type NodeProps } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { CircleCheck, CircleX, TriangleAlert, Clock, Database, Download, MessageSquare, Play, Save, Send, Settings2, Sparkles, Square, X } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Button } from "@/components/ui/button";
import { agentApi } from "@/lib/api/agent";
import { datasetApi } from "@/lib/api/datasets";
import { ApiError } from "@/lib/api/client";
import { categoryLabels, operatorCatalog, type OperatorDefinition } from "@/lib/workflow-catalog";
import type { OperatorCategory, WorkflowDraft, WorkflowDraftNode } from "@/types/workflow";
import type { ToolExecutionMetadata } from "@/types/agent";
import { OperatorLibrary } from "@/components/workflow/operator-library";
import { ColumnMultiSelect } from "@/components/workflow/column-multi-select";
import { type ConfigStatus, validateConfiguration } from "@/lib/workflow-config-validation";

const statusIcons = {
  Valid: [CircleCheck, "text-success"],
  Invalid: [CircleX, "text-destructive"],
  Incomplete: [TriangleAlert, "text-warning"],
  "Pending Validation": [Clock, "text-muted-foreground"],
} as const;

function StatusIndicator({status}: {status: ConfigStatus}) {
  const [Icon, color] = statusIcons[status];
  return <span className="inline-flex items-center gap-1"><Icon aria-hidden className={`size-3 ${color}`} />{status}</span>;
}
type CanvasData = WorkflowDraftNode & {status?: ConfigStatus};
type ChatMessage = { role: "user" | "assistant"; content: string; tools?: ToolExecutionMetadata[] };

const categoryClasses: Record<OperatorCategory, string> = { dataset: "text-blue-600 bg-blue-500/10", preprocessing: "text-teal-600 bg-teal-500/10", analysis: "text-violet-600 bg-violet-500/10", visualization: "text-amber-600 bg-amber-500/10", output: "text-slate-600 bg-slate-500/10" };

function DraftNode({ data, selected }: NodeProps<Node<CanvasData>>) {
  const Icon = data.category === "dataset" ? Database : Settings2;
  return <div className={`w-44 rounded-xl border bg-card p-3 shadow-sm ${selected ? "border-primary ring-2 ring-primary/20" : "border-border"}`}><Handle type="target" position={Position.Left} className="!size-2.5" /><div className="flex items-start gap-2"><span className={`rounded-lg p-2 ${categoryClasses[data.category]}`}><Icon className="size-4" /></span><div className="min-w-0"><p className="truncate text-xs font-semibold">{data.label}</p><p className="truncate text-[10px] text-muted-foreground">{categoryLabels[data.category]}</p></div></div><p className="mt-2 truncate text-[10px] text-muted-foreground"><StatusIndicator status={data.status ?? "Incomplete"} /></p><Handle type="source" position={Position.Right} className="!size-2.5" /></div>;
}

const makeNode = (definition: OperatorDefinition, id: string, position: { x: number; y: number }, datasetFilename: string | null): Node<CanvasData> => ({ id, type: "draft", position, data: { id, category: definition.category, operator: definition.id, label: definition.label, parameters: definition.id === "load_dataset" && datasetFilename ? { filename: datasetFilename } : {}, configured: definition.id === "load_dataset" && Boolean(datasetFilename), position } });

export function HybridWorkflowWorkspace() {
  const [tab, setTab] = useState<"ai" | "manual">("ai");
  const [draft, setDraft] = useState<WorkflowDraft>({ id: "workflow_draft", name: "Untitled Workflow", origin: "manual", revision: 1, datasetFilename: null, nodes: [], edges: [], validationStatus: "pending", approvalStatus: "not_requested" });
  const [datasets, setDatasets] = useState<string[]>([]);
  const [datasetMetadata, setDatasetMetadata] = useState<{ filename: string; format: string; rows: number; columns: number; missing: number; duplicates: number } | null>(null);
  const [datasetMetadataLoading, setDatasetMetadataLoading] = useState(false);
  const [source, setSource] = useState<{filename:string; columns:Column[] | null}>();
  const [mapping,setMapping] = useState<Record<string,string>>({});
  const [datasetMetadataError, setDatasetMetadataError] = useState<string | null>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState<Node<CanvasData>>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [resultsOpen, setResultsOpen] = useState(false); const [selectedId, setSelectedId] = useState<string | null>(null); const [dialog, setDialog] = useState<OperatorDefinition | null>(null); const [form, setForm] = useState<Record<string, string | string[]>>({});
  const [messages, setMessages] = useState<ChatMessage[]>([]); const [prompt, setPrompt] = useState(""); const [chatLoading, setChatLoading] = useState(false); const [chatError, setChatError] = useState<string | null>(null);

  useEffect(() => { const params = new URLSearchParams(window.location.search); const requested = params.get("dataset"); void datasetApi.list(1, 100).then((response) => { const names = response.data.map((item) => item.filename); setDatasets(names); if (requested && names.includes(requested)) { const source = operatorCatalog[0]; setNodes(prev => prev.length ? prev : [makeNode(source,"source_1",{x:80,y:180},requested)]); setDraft((current) => ({ ...current, datasetFilename: requested, nodes: current.nodes.length ? current.nodes : [makeNode(source, "source_1", { x: 80, y: 180 }, requested).data] })); } }).catch(() => setDatasets([])); }, [setNodes]);
  const filename = draft.datasetFilename;
  useEffect(() => {
    if (!filename) return;
    let active = true;
    void datasetApi.columns(filename).then(({data}) => {
      if (active) setSource({filename,columns:data.columns.map(c => ({name:c.name,type:c.data_type}))});
    }).catch(() => { if (active) setSource({filename,columns:null}); });
    return () => { active = false; };
  },[filename]);
  const columns = source?.filename === filename ? source?.columns : undefined;
  const predictions = useMemo(() => predictSchemas(columns ?? null,nodes.map(n=>n.data),edges,operatorCatalog),[columns,nodes,edges]);
  const validations = useMemo(() => new Map(nodes.map(node => [node.id, validateConfiguration(node.data, predictions.get(node.id)?.input ?? null, operatorCatalog)])),[nodes,predictions]);
  const openNode = (id:string) => {
    const data = nodes.find(n=>n.id===id)?.data;
    const def = operatorCatalog.find(d=>d.id===data?.operator);
    if (!data || !def) return;
    const saved = data.parameters.mapping;
    setMapping(saved && typeof saved === "object" && !Array.isArray(saved) ? saved : {});
    const values:Record<string,string|string[]> = {};
    for (const field of def.parameters) {
      const v = data.parameters[field.name];
      values[field.name] = field.type === "multi" ? (Array.isArray(v) ? v : []) : String(v ?? field.options?.[0] ?? "");
    }
    setForm(values);
    setSelectedId(id);
    setDialog(def);
  };
  const input = form.source_reference ? null : predictions.get(selectedId ?? "")?.input;
  const fields = dialog?.parameters.map(field => {
    if (field.type !== "multi" && !["column","date_column","value_column","left","right","x_column","y_column"].includes(field.name)) return field;
    const options = choices(dialog.id,field.name,input ?? [],String(form.strategy)).map(c=>c.name);
    return {...field,type:field.type === "multi" ? "multi" as const : "select" as const,options};
  }) ?? [];
  const pending = dialog && dialog.category !== "dataset" && !input;
  const parameters: WorkflowDraftNode["parameters"] = dialog?.id === "rename_columns" ? {...form,mapping} : form;
  const validation = selectedId ? validations.get(selectedId) : undefined;
  const incomplete = fields.some(field => field.required && (!parameters[field.name] || (Array.isArray(parameters[field.name]) && !Object.keys(parameters[field.name]).length))) ||
    (dialog?.id === "rename_columns" && (!Object.keys(mapping).length || Object.values(mapping).some(v=>!v.trim()))) ||
    (dialog?.id === "create_calculated_column" && !form.right);
  // eslint-disable-next-line react-hooks/set-state-in-effect
  useEffect(() => { if (dialog?.id !== "load_dataset" || typeof form.filename !== "string" || !form.filename) { setDatasetMetadata(null); setDatasetMetadataError(null);  return; } let active = true; setDatasetMetadataLoading(true); setDatasetMetadataError(null); void Promise.all([datasetApi.detail(form.filename), datasetApi.profile(form.filename)]).then(([detailResponse, profileResponse]) => { if (!active) return; setDatasetMetadata({ filename: detailResponse.data.filename, format: detailResponse.data.format, rows: detailResponse.data.rows, columns: detailResponse.data.columns, missing: profileResponse.data.quality.total_missing_values, duplicates: profileResponse.data.quality.duplicate_rows }); }).catch(() => { if (active) { setDatasetMetadata(null);  setDatasetMetadataError("Metadata dataset tidak dapat dimuat."); } }).finally(() => { if (active) setDatasetMetadataLoading(false); }); return () => { active = false; }; }, [dialog, form.filename]);
  const addOperator = (definition: OperatorDefinition) => { if (definition.category === "dataset" && draft.nodes.some((node) => node.category === "dataset")) return; const id = `${definition.id}_${Date.now()}`; const position = { x: 120 + draft.nodes.length * 210, y: 180 }; const node = makeNode(definition, id, position, draft.datasetFilename); setNodes((current) => [...current, node]); setDraft((current) => ({ ...current, origin: tab === "ai" ? "hybrid" : "manual", nodes: [...current.nodes, node.data], validationStatus: "pending", approvalStatus: "not_requested", revision: current.revision + 1 })); };
  const onDrop = (event: React.DragEvent) => { event.preventDefault(); const id = event.dataTransfer.getData("operator"); const definition = operatorCatalog.find((item) => item.id === id); if (definition) addOperator(definition); };
  const onConnect = (connection: Connection) => { if (!connection.source || !connection.target || connection.source === connection.target || edges.some((edge) => edge.source === connection.target && edge.target === connection.source)) return; const edge = { ...connection, id: `edge_${Date.now()}`, type: "smoothstep", markerEnd: { type: MarkerType.ArrowClosed } }; setEdges((current) => addEdge<Edge>(edge, current)); setDraft((current) => ({ ...current, edges: [...current.edges, { id: edge.id, source: connection.source!, target: connection.target! }], validationStatus: "pending", approvalStatus: "not_requested", revision: current.revision + 1 })); };
  const saveConfiguration = () => { if (!dialog || !selectedId) return; setNodes((current) => current.map((node) => node.id === selectedId ? { ...node, data: { ...node.data, operator: dialog.id, label: dialog.label, parameters, configured: true } } : node)); setDraft((current) => ({ ...current, datasetFilename: dialog.id === "load_dataset" ? (typeof form.filename === "string" && form.filename ? form.filename : current.datasetFilename) : current.datasetFilename, nodes: current.nodes.map((node) => node.id === selectedId ? { ...node, operator: dialog.id, label: dialog.label, parameters, configured: true } : node), validationStatus: "pending", approvalStatus: "not_requested", revision: current.revision + 1 })); setDialog(null); setSelectedId(null); };
  const sendMessage = async () => { const content = prompt.trim(); if (!content || chatLoading) return; setPrompt(""); setChatError(null); setMessages((current) => [...current, { role: "user", content }]); setChatLoading(true); try { const response = await agentApi.chat({ message: content, ...(draft.datasetFilename ? { dataset_filename: draft.datasetFilename } : {}) }); setMessages((current) => [...current, { role: "assistant", content: response.data.message, tools: response.data.tool_executions }]); } catch (cause) { const error = cause instanceof ApiError ? cause.message : "Backend belum tersedia."; setChatError(error); } finally { setChatLoading(false); } };
  return <div className="mx-auto flex min-h-0 max-w-[1800px] flex-col gap-3"><header className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-card p-3"><div><input value={draft.name} onChange={(event) => setDraft((current) => ({ ...current, name: event.target.value }))} className="bg-transparent text-lg font-semibold outline-none" aria-label="Nama workflow" /><p className="text-xs text-muted-foreground">{draft.datasetFilename ? `Dataset: ${draft.datasetFilename}` : "Belum ada dataset source"} · Draft revision {draft.revision}</p></div><div className="flex flex-wrap gap-2"><Button size="sm" variant="outline" disabled><Save />Simpan Draft</Button><Button size="sm" variant="outline" disabled>Validasi</Button><Button size="sm" variant="outline" disabled><Play />Run</Button><Button size="sm" variant="outline"><Download />Export JSON</Button></div></header><div className="flex gap-1 rounded-lg border border-border bg-card p-1"><button className={`rounded-md px-4 py-2 text-sm ${tab === "ai" ? "bg-primary text-primary-foreground" : "hover:bg-muted"}`} onClick={() => setTab("ai")}>AI Workflow</button><button className={`rounded-md px-4 py-2 text-sm ${tab === "manual" ? "bg-primary text-primary-foreground" : "hover:bg-muted"}`} onClick={() => setTab("manual")}>Manual Builder</button><span className="ml-auto self-center pr-3 text-xs text-muted-foreground">{tab === "ai" ? "AI generation planned · conversational mode aktif" : "Draft manual · execution planned"}</span></div><div className="grid min-h-0 gap-3 xl:h-[calc(100vh-15rem)] xl:grid-cols-[220px_minmax(0,1fr)_340px]"><OperatorLibrary open={true} onAdd={addOperator} /><section className="relative min-h-[520px] overflow-hidden rounded-xl border border-border bg-card" onDragOver={(event) => event.preventDefault()} onDrop={onDrop}><ReactFlow nodes={nodes.map(n=>({...n,data:{...n.data,status: validations.get(n.id)?.status}}))} edges={edges} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} onConnect={onConnect} onNodeClick={(_, node) => openNode(node.id)} onNodesDelete={(deleted) => { const ids = new Set(deleted.map((node) => node.id)); setDraft((current) => ({ ...current, datasetFilename: deleted.some(n=>n.data.category==='dataset') ? null : current.datasetFilename, nodes: current.nodes.filter((node) => !ids.has(node.id)), validationStatus: "pending", approvalStatus: "not_requested" })); }} deleteKeyCode={["Backspace", "Delete"]} nodeTypes={{ draft: DraftNode }} fitView><Background gap={20} color="var(--border)" /><Controls /></ReactFlow>{nodes.length === 0 && <div className="pointer-events-none absolute inset-0 flex items-center justify-center"><div className="text-center text-sm text-muted-foreground"><Sparkles className="mx-auto mb-2 size-6" /><p>Canvas kosong</p><p className="text-xs">Tambahkan node dari Node Library</p></div></div>}</section><aside className="flex min-h-0 flex-col rounded-xl border border-border bg-card"><div className="shrink-0 border-b border-border p-4"><div className="flex items-center gap-2"><MessageSquare className="size-4 text-primary" /><h2 className="font-semibold">AI Assistant</h2><span className="ml-auto rounded-full bg-primary/10 px-2 py-1 text-[10px] text-primary">API aktif</span></div><p className="mt-1 text-xs text-muted-foreground">Pertanyaan data aktif tersedia. Workflow generation masih planned.</p></div><div className="min-h-0 flex-1 space-y-3 overflow-y-auto p-3">{messages.length === 0 && <p className="rounded-md bg-muted p-3 text-xs text-muted-foreground">Tanyakan sesuatu tentang dataset terpilih.</p>}{messages.map((message, index) => <div key={index} className="min-w-0 rounded-md bg-muted p-3 text-xs break-words"><ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>{message.tools?.map((tool) => <p key={tool.tool_name} className="mt-2 text-muted-foreground">{tool.tool_name} · {tool.status}</p>)}</div>)}{chatLoading && <p className="text-xs text-muted-foreground">Agent sedang berpikir...</p>}</div><div className="shrink-0 border-t border-border p-3">{chatError && <p className="mb-2 text-xs text-destructive">{chatError}</p>}<div className="flex gap-2"><textarea value={prompt} onChange={(event) => setPrompt(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void sendMessage(); } }} rows={2} className="min-h-10 min-w-0 flex-1 resize-none rounded-md border border-input bg-background p-2 text-xs" placeholder="Tanya AI Assistant..." aria-label="Pesan AI Assistant" /><Button size="icon-sm" onClick={() => void sendMessage()} disabled={!prompt.trim() || chatLoading} aria-label="Kirim"><Send /></Button></div></div></aside></div><button className="flex items-center gap-2 rounded-xl border border-border bg-card px-4 py-3 text-sm" onClick={() => setResultsOpen((value) => !value)}><Square className="size-3" />Execution & Results · {resultsOpen ? "Tutup" : "Planned"}</button>{resultsOpen && <div className="rounded-xl border border-border bg-card p-4 text-sm text-muted-foreground">Workflow execution belum tersedia. Tidak ada execution log atau fake result yang ditampilkan.</div>}{dialog && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" role="presentation" onMouseDown={() => setDialog(null)}><div role="dialog" aria-modal="true" aria-labelledby="workflow-config-title" onMouseDown={(event) => event.stopPropagation()} className="max-h-[90vh] w-full max-w-[460px] overflow-y-auto rounded-xl border border-border bg-card p-5 shadow-2xl"><div className="flex items-start justify-between"><div><p className="text-xs text-primary">{categoryLabels[dialog.category]}</p><h2 id="workflow-config-title" className="font-semibold">{dialog.label}</h2><p className="mt-1 text-xs text-muted-foreground">{dialog.description}</p></div><button onClick={() => setDialog(null)} aria-label="Tutup konfigurasi"><X className="size-4" /></button></div><div className="mt-5 space-y-4">{validation && <section aria-label="Validasi konfigurasi tersimpan" className="text-xs"><StatusIndicator status={validation.status}/>{validation.issues.map(issue => <p key={issue.parameter+issue.message}>{issue.parameter} · {issue.message}</p>)}</section>}{dialog.id === "load_dataset" ? <div><label className="block text-sm font-medium">Dataset *</label><select value={form.filename ?? ""} onChange={(event) => setForm((current) => ({ ...current, filename: event.target.value }))} className="mt-1 h-10 w-full rounded-md border border-input bg-background px-3 text-sm"><option value="">Pilih dataset...</option>{datasets.map((item) => <option key={item} value={item}>{item}</option>)}</select>{datasets.length === 0 && <p className="mt-2 text-xs text-muted-foreground">Belum ada dataset. Silakan upload dataset melalui halaman Datasets.</p>}{datasetMetadataLoading && <p className="mt-2 text-xs text-muted-foreground">Memuat metadata dataset...</p>}{datasetMetadataError && <p className="mt-2 text-xs text-destructive">{datasetMetadataError}</p>}{datasetMetadata && <div className="mt-3 rounded-lg border border-border bg-muted/40 p-3 text-xs"><p className="font-medium">{datasetMetadata.filename}</p><p className="mt-1 text-muted-foreground">{datasetMetadata.format.toUpperCase()} · {datasetMetadata.rows.toLocaleString("id-ID")} baris · {datasetMetadata.columns} kolom</p><p className="mt-1 text-muted-foreground">Missing values: {datasetMetadata.missing} · Duplicate rows: {datasetMetadata.duplicates}</p></div>}</div> : <>
      {pending && <p role="status" className="text-sm text-muted-foreground">Pending Validation · {columns === null ? "Gagal memuat kolom" : filename && !columns ? "Memuat kolom..." : "Skema input belum tersedia"}</p>}
      {fields.map((parameter) => parameter.name === "mapping" ? <div key="mapping" className="space-y-2">
        <ColumnMultiSelect value={Object.keys(mapping)} options={(input ?? []).map(c=>c.name)} onChange={keys=>setMapping(Object.fromEntries(keys.map(k=>[k,Object.prototype.hasOwnProperty.call(mapping,k)?mapping[k]:""])))} required />
        {Object.entries(mapping).map(([key,value])=><label key={key} className="block text-sm">{key}
          <input className="block w-full rounded border bg-background p-2" placeholder="Nama baru" value={value} onChange={e=>setMapping({...mapping,[key]:e.target.value})}/>
        </label>)}
      </div> : <div key={parameter.name} className="block text-sm"><span className="mb-1 block font-medium">{parameter.label}{parameter.required ? " *" : ""}</span>{parameter.type === "select" ? <select value={form[parameter.name] ?? ""} onChange={(event) => setForm((current) => ({ ...current, [parameter.name]: event.target.value }))} className="h-9 w-full rounded-md border border-input bg-background px-2 text-sm"><option value="">Pilih...</option>{typeof form[parameter.name] === "string" && form[parameter.name] && !parameter.options?.includes(String(form[parameter.name])) && <option disabled value={String(form[parameter.name])}>{form[parameter.name]} · Pending Validation</option>}{parameter.options?.map((option) => <option key={option}>{option}</option>)}</select> : parameter.type === "multi" ? <ColumnMultiSelect value={Array.isArray(form[parameter.name]) ? form[parameter.name] as string[] : []} options={parameter.options ?? []} onChange={(value) => setForm((current) => ({ ...current, [parameter.name]: value }))} required={parameter.required} loading={Boolean(filename && !columns && columns !== null)} /> : <input value={String(form[parameter.name] ?? "")} onChange={(event) => setForm((current) => ({ ...current, [parameter.name]: event.target.value }))} className="h-9 w-full rounded-md border border-input bg-background px-2 text-sm" />}</div>)}</>}</div><div className="mt-6 flex justify-end gap-2"><Button variant="outline" onClick={() => setDialog(null)}>Batal</Button><Button onClick={saveConfiguration} disabled={Boolean(pending || incomplete) || dialog.id === "load_dataset" && (!form.filename || datasetMetadataLoading || Boolean(datasetMetadataError))}>Simpan Konfigurasi</Button></div></div></div>}</div>;
}
