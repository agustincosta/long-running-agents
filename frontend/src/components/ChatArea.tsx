import { useEffect, useRef } from 'react';
import type { Message, PendingToolCall } from '../types';
import { MessageBubble } from './MessageBubble';
import { MessageInput } from './MessageInput';
import { ToolStatus } from './ToolStatus';

interface ChatAreaProps {
  messages: Message[];
  pendingTools: PendingToolCall[];
  onSendMessage: (message: string) => void;
  loading?: boolean;
  conversationId: string | null;
}

export function ChatArea({
  messages,
  pendingTools,
  onSendMessage,
  loading,
  conversationId,
}: ChatAreaProps) {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, pendingTools]);

  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 overflow-y-auto p-4">
        {!conversationId && messages.length === 0 ? (
          <div className="flex h-full items-center justify-center">
            <div className="text-center text-gray-500">
              <h2 className="mb-2 text-xl font-semibold">Welcome!</h2>
              <p>Start a new conversation by typing a message below.</p>
            </div>
          </div>
        ) : (
          <>
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}

            {pendingTools.map((tool) => (
              <ToolStatus key={tool.tool_call_id} tool={tool} status="running" />
            ))}

            {loading && pendingTools.length === 0 && (
              <div className="my-2 flex items-center gap-2 px-4 py-2 text-sm text-gray-500">
                <span className="inline-flex items-center gap-1">
                  <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400"></span>
                  <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400" style={{ animationDelay: '0.1s' }}></span>
                  <span className="h-2 w-2 animate-bounce rounded-full bg-gray-400" style={{ animationDelay: '0.2s' }}></span>
                </span>
                <span>Thinking...</span>
              </div>
            )}

            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      <MessageInput onSend={onSendMessage} disabled={loading} />
    </div>
  );
}
