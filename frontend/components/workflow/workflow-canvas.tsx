"use client";

import { useCallback, useMemo } from "react";
import { AlertCircle, BarChart3, CheckCircle2, CircleDot, Database, FileCheck2, LayoutDashboard, LoaderCircle, Sparkles, WandSparkles } from "lucide-react";
import { Background, Controls, MarkerType, Panel, Position, ReactFlow, Handle, useEdgesState, useNodesState, type Node, type NodeProps } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Button } from "@/components/ui/button";
import { workflowEdges, workflowNodes, type WorkflowNodeData } from "@/lib/workflow-mock";

const nodeWidth = 132;
const nodeGap = 96;
const categoryStyle: Record<string, string> = { Input: "bg-blue-500/10 text-blue-600 dark:text-blue-400", "Data Quality": "bg-sky-500/10 text-sky-600 dark:text-sky-400", Preprocessing: "bg-amber-500/10 text-amber-600 dark:text-amber-400", Analysis: "bg-violet-500/10 text-violet-600 dark:text-violet-400", Visualization: "bg-teal-500/10 text-teal-600 dark:text-teal-400", Output: "bg-slate-500/10 text-slate-600 dark:text-slate-300" };
const categoryIcon: Record<string, typeof Database> = { Input: Database, "Data Quality": FileCheck2, Preprocessing: WandSparkles, Analysis: BarChart3, Visualization: LayoutDashboard, Output: Sparkles };
const statusIcon = { pending: CircleDot, awaiting: AlertCircle, running: LoaderCircle, success: CheckCircle2, failed: AlertCircle, skipped: CircleDot, cancelled: AlertCircle };
const statusClass = { pending: "text-muted-foreground", awaiting: "text-warning", running: "text-primary", success: "text-success", failed: "text-destructive", skipped: "text-muted-foreground", cancelled: "text-warning" };
const statusLabel = { pending: "Pending", awaiting: "Awaiting approval", running: "Running", success: "Success", failed: "Failed", skipped: "Skipped", cancelled: "Cancelled" };

function compactLayout(nodes: Node<WorkflowNodeData>[]) { return nodes.map((node, index) => ({ ...node, position: { x: 80 + index * (nodeWidth + nodeGap), y: 150 } })); }

function WorkflowNode({ data, selected }: NodeProps) {
  const nodeData = data as unknown as WorkflowNodeData;
  const Icon = categoryIcon[nodeData.category] ?? Database;
  const StatusIcon = statusIcon[nodeData.status];
  return <div title={`${nodeData.label}: ${nodeData.description}`} className={`group flex w-[132px] flex-col items-center outline-none ${selected ? "rounded-2xl ring-2 ring-primary ring-offset-2 ring-offset-background" : ""}`}><div className={`relative flex size-[88px] items-center justify-center rounded-2xl border border-border/80 bg-card shadow-md transition-shadow group-hover:shadow-lg ${selected ? "border-primary" : ""}`}><Handle type="target" position={Position.Left} className="!left-0 !size-2.5 !border-2 !border-background !bg-primary" /><span className={`flex size-14 items-center justify-center rounded-xl ${categoryStyle[nodeData.category] ?? "bg-muted text-muted-foreground"}`}><Icon className="size-8" strokeWidth={1.8} /></span><span className={`absolute -right-1 -top-1 flex size-5 items-center justify-center rounded-full border-2 border-background bg-card ${statusClass[nodeData.status]}`}><StatusIcon className={`size-3 ${nodeData.status === "running" ? "animate-spin" : ""}`} /></span><Handle type="source" position={Position.Right} className="!right-0 !size-2.5 !border-2 !border-background !bg-primary" /></div><p className="mt-2 line-clamp-2 min-h-8 w-full text-center text-xs font-semibold leading-4 text-foreground">{nodeData.label}</p><p className={`mt-1 max-w-full truncate text-[10px] font-medium ${statusClass[nodeData.status]}`}>{statusLabel[nodeData.status]}</p></div>;
}

export function WorkflowCanvas({ onSelect }: { onSelect: (data: WorkflowNodeData) => void }) {
  const initialNodes = useMemo(() => compactLayout(workflowNodes.map((node) => ({ ...node, data: { ...node.data } }))), []);
  const initialEdges = useMemo(() => workflowEdges.map((edge) => ({ ...edge, type: "smoothstep", animated: edge.animated, style: { stroke: edge.animated ? "var(--primary)" : "var(--border)", strokeWidth: 2 }, markerEnd: { type: MarkerType.ArrowClosed, color: edge.animated ? "var(--primary)" : "var(--muted-foreground)" } })), []);
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, , onEdgesChange] = useEdgesState(initialEdges);
  const autoLayout = useCallback(() => setNodes((current) => compactLayout(current)), [setNodes]);
  return <div className="h-full min-h-[520px] w-full"><ReactFlow nodes={nodes} edges={edges} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} nodeTypes={{ workflow: WorkflowNode }} fitView fitViewOptions={{ padding: 0.2, minZoom: 0.35, maxZoom: 1 }} onNodeClick={(_, node) => onSelect(node.data as WorkflowNodeData)} proOptions={{ hideAttribution: true }}><Background color="var(--border)" gap={20} size={1} /><Controls /><Panel position="top-right"><Button size="sm" variant="outline" className="bg-card/95 shadow-sm" onClick={autoLayout}><WandSparkles /> Auto Layout</Button></Panel></ReactFlow></div>;
}
