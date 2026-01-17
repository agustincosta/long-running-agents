import { useCallback, useEffect, useRef, useState } from 'react';
import {
  deleteConversation,
  getConversationHistory,
  listConversations,
  listTools,
  sendMessage,
} from './api/client';
import { ChatArea } from './components/ChatArea';
import { Sidebar } from './components/Sidebar';
import { ToolsPanel } from './components/ToolsPanel';
import { usePolling } from './hooks/usePolling';
import type {
  ConversationSummary,
  Message,
  PendingToolCall,
  ToolDefinition,
} from './types';

function App() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [pendingTools, setPendingTools] = useState<PendingToolCall[]>([]);
  const [tools, setTools] = useState<ToolDefinition[]>([]);
  const [loading, setLoading] = useState(false);
  const [conversationsLoading, setConversationsLoading] = useState(true);
  const [toolsLoading, setToolsLoading] = useState(true);

  // Track pending tools separately so loadHistory doesn't clear them
  const pendingToolsRef = useRef<PendingToolCall[]>([]);

  // Load conversations on mount
  useEffect(() => {
    loadConversations();
    loadTools();
  }, []);

  const loadConversations = async () => {
    try {
      setConversationsLoading(true);
      const response = await listConversations();
      setConversations(response.conversations);
    } catch (error) {
      console.error('Failed to load conversations:', error);
    } finally {
      setConversationsLoading(false);
    }
  };

  const loadTools = async () => {
    try {
      setToolsLoading(true);
      const response = await listTools();
      setTools(response.tools);
    } catch (error) {
      console.error('Failed to load tools:', error);
    } finally {
      setToolsLoading(false);
    }
  };

  // Check if conversation is complete (last message is from assistant, not tool or user)
  const isConversationComplete = useCallback((messages: Message[], hasPendingTools: boolean) => {
    if (hasPendingTools) return false;
    if (messages.length === 0) return true;

    const lastMessage = messages[messages.length - 1];
    // Complete only if last message is from assistant (not tool result)
    return lastMessage.role === 'assistant';
  }, []);

  // Poll when there are pending tools or conversation is not complete
  const pollCallback = useCallback(async () => {
    if (!activeConversationId) return;

    try {
      const history = await getConversationHistory(activeConversationId);
      setMessages(history.messages);

      const complete = isConversationComplete(history.messages, history.has_pending_tools);

      if (complete) {
        // Conversation truly complete - clear pending and refresh
        setPendingTools([]);
        pendingToolsRef.current = [];
        setLoading(false);
        // Refresh conversation list to update message counts
        loadConversations();
      } else if (history.has_pending_tools && history.pending_tool_calls.length > 0) {
        // Update pending tools with latest from server (may be new tool calls)
        setPendingTools(history.pending_tool_calls);
        pendingToolsRef.current = history.pending_tool_calls;
      } else if (!history.has_pending_tools) {
        // No pending tools but not complete - agent is processing, show generic indicator
        const processingIndicator: PendingToolCall = {
          tool_call_id: 'processing',
          tool_name: 'Processing response...',
          tool_input: {},
          celery_task_id: null,
        };
        setPendingTools([processingIndicator]);
        pendingToolsRef.current = [processingIndicator];
      }
    } catch (error) {
      console.error('Polling error:', error);
    }
  }, [activeConversationId, isConversationComplete]);

  // Keep polling while loading or there are pending tools
  usePolling(pollCallback, loading || pendingTools.length > 0);

  const handleSelectConversation = async (id: string) => {
    setActiveConversationId(id);
    setPendingTools([]);
    pendingToolsRef.current = [];
    setLoading(true);

    try {
      const history = await getConversationHistory(id);
      setMessages(history.messages);

      if (history.has_pending_tools) {
        // Use actual pending tools from history if available
        if (history.pending_tool_calls.length > 0) {
          setPendingTools(history.pending_tool_calls);
          pendingToolsRef.current = history.pending_tool_calls;
        } else {
          // Fallback to generic indicator
          const genericPending: PendingToolCall = {
            tool_call_id: 'unknown',
            tool_name: 'Processing...',
            tool_input: {},
            celery_task_id: null,
          };
          setPendingTools([genericPending]);
          pendingToolsRef.current = [genericPending];
        }
      }
    } catch (error) {
      console.error('Failed to load conversation:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleNewConversation = () => {
    setActiveConversationId(null);
    setMessages([]);
    setPendingTools([]);
    pendingToolsRef.current = [];
  };

  const handleDeleteConversation = async (id: string) => {
    if (!confirm('Are you sure you want to delete this conversation?')) {
      return;
    }

    try {
      await deleteConversation(id);
      if (activeConversationId === id) {
        handleNewConversation();
      }
      loadConversations();
    } catch (error) {
      console.error('Failed to delete conversation:', error);
    }
  };

  const handleSendMessage = async (message: string) => {
    setLoading(true);

    // Optimistically add user message
    const tempUserMessage: Message = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content: message,
      tool_call_id: null,
      sequence_number: messages.length + 1,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMessage]);

    try {
      const response = await sendMessage(message, activeConversationId || undefined);

      // Update conversation ID if new
      if (!activeConversationId) {
        setActiveConversationId(response.conversation_id);
      }

      // Load history to get proper messages and check for pending tools
      const history = await getConversationHistory(response.conversation_id);
      setMessages(history.messages);

      // Use pending tools from response first, then fall back to history
      if (!response.is_complete && response.pending_tool_calls.length > 0) {
        setPendingTools(response.pending_tool_calls);
        pendingToolsRef.current = response.pending_tool_calls;
      } else if (history.has_pending_tools && history.pending_tool_calls.length > 0) {
        setPendingTools(history.pending_tool_calls);
        pendingToolsRef.current = history.pending_tool_calls;
      } else if (!response.is_complete || history.has_pending_tools) {
        // Response not complete but no specific tools - show processing indicator
        const processingIndicator: PendingToolCall = {
          tool_call_id: 'processing',
          tool_name: 'Processing...',
          tool_input: {},
          celery_task_id: null,
        };
        setPendingTools([processingIndicator]);
        pendingToolsRef.current = [processingIndicator];
      } else {
        setPendingTools([]);
        pendingToolsRef.current = [];
        setLoading(false);
      }

      // Refresh conversation list
      loadConversations();
    } catch (error) {
      console.error('Failed to send message:', error);
      // Remove optimistic message on error
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMessage.id));
      setLoading(false);
    }
  };

  return (
    <div className="flex h-screen">
      <Sidebar
        conversations={conversations}
        activeConversationId={activeConversationId}
        onSelectConversation={handleSelectConversation}
        onNewConversation={handleNewConversation}
        onDeleteConversation={handleDeleteConversation}
        loading={conversationsLoading}
      />

      <div className="flex flex-1">
        <div className="flex-1">
          <ChatArea
            messages={messages}
            pendingTools={pendingTools}
            onSendMessage={handleSendMessage}
            loading={loading}
            conversationId={activeConversationId}
          />
        </div>

        <div className="w-72">
          <ToolsPanel tools={tools} loading={toolsLoading} />
        </div>
      </div>
    </div>
  );
}

export default App;
