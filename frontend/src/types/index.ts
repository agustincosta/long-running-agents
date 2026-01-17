export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'tool';
  content: string;
  tool_call_id: string | null;
  sequence_number: number;
  created_at: string;
}

export interface ConversationHistory {
  conversation_id: string;
  messages: Message[];
  has_pending_tools: boolean;
  pending_tool_calls: PendingToolCall[];
}

export interface ConversationSummary {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationListResponse {
  conversations: ConversationSummary[];
  total: number;
}

export interface PendingToolCall {
  tool_call_id: string;
  tool_name: string;
  tool_input: Record<string, unknown>;
  celery_task_id: string | null;
}

export interface ChatResponse {
  conversation_id: string;
  message: string | null;
  is_complete: boolean;
  pending_tool_calls: PendingToolCall[];
}

export interface ToolDefinition {
  name: string;
  description: string;
  input_schema: Record<string, unknown>;
}

export interface ToolsListResponse {
  tools: ToolDefinition[];
}
