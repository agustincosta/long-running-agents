import { useState } from 'react';
import type { ToolDefinition } from '../types';

interface ToolsPanelProps {
  tools: ToolDefinition[];
  loading?: boolean;
}

export function ToolsPanel({ tools, loading }: ToolsPanelProps) {
  const [isOpen, setIsOpen] = useState(true);
  const [expandedTool, setExpandedTool] = useState<string | null>(null);

  return (
    <div className="flex h-full flex-col border-l bg-gray-50">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center justify-between border-b bg-white p-3 font-medium text-gray-700 hover:bg-gray-50"
      >
        <span>Available Tools</span>
        <svg
          xmlns="http://www.w3.org/2000/svg"
          className={`h-5 w-5 transition-transform ${isOpen ? 'rotate-180' : ''}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {isOpen && (
        <div className="flex-1 overflow-y-auto">
          {loading ? (
            <div className="p-4 text-center text-gray-500">Loading tools...</div>
          ) : tools.length === 0 ? (
            <div className="p-4 text-center text-gray-500">No tools available</div>
          ) : (
            <ul className="divide-y">
              {tools.map((tool) => (
                <li key={tool.name} className="bg-white">
                  <button
                    onClick={() => setExpandedTool(expandedTool === tool.name ? null : tool.name)}
                    className="w-full p-3 text-left hover:bg-gray-50"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-sm font-medium text-blue-600">
                        {tool.name}
                      </span>
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        className={`h-4 w-4 text-gray-400 transition-transform ${
                          expandedTool === tool.name ? 'rotate-180' : ''
                        }`}
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </div>
                    {expandedTool !== tool.name && (
                      <p className="mt-1 truncate text-xs text-gray-500">
                        {tool.description}
                      </p>
                    )}
                  </button>

                  {expandedTool === tool.name && (
                    <div className="border-t bg-gray-50 p-3">
                      <p className="text-sm text-gray-600">{tool.description}</p>
                      {Object.keys(tool.input_schema).length > 0 && (
                        <div className="mt-2">
                          <div className="text-xs font-semibold text-gray-500">Schema:</div>
                          <pre className="mt-1 overflow-x-auto rounded bg-gray-100 p-2 text-xs">
                            {JSON.stringify(tool.input_schema, null, 2)}
                          </pre>
                        </div>
                      )}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
