import type { PendingToolCall } from '../types';

interface ToolStatusProps {
  tool: PendingToolCall;
  status: 'running' | 'completed';
}

export function ToolStatus({ tool, status }: ToolStatusProps) {
  const isRunning = status === 'running';

  return (
    <div className="my-2 flex items-start gap-2 px-4 py-2 text-sm">
      <div className="flex items-center gap-2">
        {isRunning ? (
          <span className="relative flex h-3 w-3">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-orange-400 opacity-75"></span>
            <span className="relative inline-flex h-3 w-3 rounded-full bg-orange-500"></span>
          </span>
        ) : (
          <span className="inline-flex h-3 w-3 rounded-full bg-green-500"></span>
        )}
      </div>
      <div className="flex-1">
        <div className="flex items-center gap-2">
          <span className="font-mono text-xs font-semibold text-gray-700">
            {tool.tool_name}
          </span>
          <span className={`text-xs ${isRunning ? 'text-orange-600' : 'text-green-600'}`}>
            {isRunning ? 'executing...' : 'completed'}
          </span>
        </div>
        {Object.keys(tool.tool_input).length > 0 && (
          <div className="mt-1 rounded bg-gray-100 px-2 py-1">
            <pre className="text-xs text-gray-600 overflow-x-auto whitespace-pre-wrap">
              {JSON.stringify(tool.tool_input, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
