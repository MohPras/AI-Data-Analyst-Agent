export type AgentChatRequest = { message: string; dataset_filename?: string };
export type ToolExecutionMetadata = { tool_name: string; status: string; arguments?: Record<string, unknown> };
export type AgentChatData = { message: string; dataset_filename: string | null; tool_executions: ToolExecutionMetadata[]; tool_execution_count: number; execution_duration_ms: number; request_id: string };
export type AgentChatResponse = { success: true; message: string; data: AgentChatData };
