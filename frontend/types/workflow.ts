export type WorkflowOrigin = "ai" | "manual" | "hybrid";
export type WorkflowTab = "ai" | "manual";
export type OperatorCategory = "dataset" | "preprocessing" | "analysis" | "visualization" | "output";
export type WorkflowDraftNode = { id: string; category: OperatorCategory; operator: string; label: string; parameters: Record<string, string | number | boolean | string[] | Record<string,string> | Array<Record<string,string>>>; resultName?: string | null; configured: boolean; position: { x: number; y: number } };
export type WorkflowDraftEdge = { id: string; source: string; target: string };
export type WorkflowDraft = { id: string; name: string; origin: WorkflowOrigin; revision: number; datasetFilename: string | null; nodes: WorkflowDraftNode[]; edges: WorkflowDraftEdge[]; validationStatus: "pending" | "invalid" | "valid"; approvalStatus: "not_requested" | "pending" | "approved" };
