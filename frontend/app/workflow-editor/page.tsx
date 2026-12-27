import { HybridWorkflowWorkspace } from "@/components/workflow/hybrid-workflow-workspace";

export default function WorkflowEditorPage() {
  return (
    <main className="min-h-screen bg-background p-4 text-foreground lg:p-6">
      <div className="mx-auto mb-3 flex max-w-[1800px] items-center justify-between">
        <a href="/dashboard" className="text-sm text-muted-foreground transition-colors hover:text-foreground">
          ← Kembali ke Dashboard
        </a>
        <span className="rounded-full border border-border px-3 py-1 text-xs text-muted-foreground">AI Workflow Workspace</span>
      </div>
      <HybridWorkflowWorkspace />
    </main>
  );
}
