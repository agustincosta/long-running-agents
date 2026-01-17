import type {
  ChatResponse,
  ConversationHistory,
  ConversationListResponse,
  ToolsListResponse,
} from '../types';

const API_BASE = '/api/v1';

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(error || `HTTP ${response.status}`);
  }

  return response.json();
}

export async function listConversations(
  limit = 50,
  offset = 0
): Promise<ConversationListResponse> {
  return fetchJson<ConversationListResponse>(
    `${API_BASE}/conversations?limit=${limit}&offset=${offset}`
  );
}

export async function deleteConversation(conversationId: string): Promise<void> {
  await fetchJson<{ success: boolean }>(
    `${API_BASE}/conversations/${conversationId}`,
    { method: 'DELETE' }
  );
}

export async function sendMessage(
  message: string,
  conversationId?: string
): Promise<ChatResponse> {
  return fetchJson<ChatResponse>(`${API_BASE}/chat`, {
    method: 'POST',
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
    }),
  });
}

export async function getConversationHistory(
  conversationId: string
): Promise<ConversationHistory> {
  return fetchJson<ConversationHistory>(
    `${API_BASE}/chat/${conversationId}/history`
  );
}

export async function listTools(): Promise<ToolsListResponse> {
  return fetchJson<ToolsListResponse>(`${API_BASE}/tools`);
}
