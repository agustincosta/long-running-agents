import type { Message } from '../types';

interface MessageBubbleProps {
  message: Message;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user';
  const isTool = message.role === 'tool';

  const baseClasses = 'max-w-[80%] rounded-lg px-4 py-2 break-words';

  let bubbleClasses = baseClasses;
  let containerClasses = 'flex mb-3';

  if (isUser) {
    bubbleClasses += ' bg-blue-500 text-white';
    containerClasses += ' justify-end';
  } else if (isTool) {
    bubbleClasses += ' bg-yellow-100 text-yellow-900 border border-yellow-300';
    containerClasses += ' justify-start';
  } else {
    bubbleClasses += ' bg-gray-200 text-gray-900';
    containerClasses += ' justify-start';
  }

  const formatContent = (content: string) => {
    // Try to parse as JSON for tool results
    if (isTool) {
      try {
        const parsed = JSON.parse(content);
        return (
          <pre className="text-xs overflow-x-auto whitespace-pre-wrap">
            {JSON.stringify(parsed, null, 2)}
          </pre>
        );
      } catch {
        // Not JSON, render as text
      }
    }
    return <span className="whitespace-pre-wrap">{content}</span>;
  };

  return (
    <div className={containerClasses}>
      <div className={bubbleClasses}>
        {isTool && (
          <div className="text-xs font-semibold mb-1 text-yellow-700">
            Tool Result {message.tool_call_id && `(${message.tool_call_id.slice(0, 8)}...)`}
          </div>
        )}
        {formatContent(message.content)}
      </div>
    </div>
  );
}
