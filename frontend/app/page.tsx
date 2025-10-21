'use client';

import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';
import dynamic from 'next/dynamic';

const Chart = dynamic(() => import('@/components/Chart'), { ssr: false });
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface Message {
  role: 'user' | 'assistant' | 'system';
  content: string;
  streaming?: boolean;
  toolCalls?: ToolCall[];
  usage?: TokenUsage;
}

interface ToolCall {
  tool: string;
  arguments?: any;
  result?: any;
  success?: boolean;
  error?: string;
}

interface TokenUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

interface AgentActivity {
  type: 'thinking' | 'tool_call' | 'tool_response';
  message: string;
  timestamp: number;
}

export default function ChatPage() {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [toolCalls, setToolCalls] = useState<ToolCall[]>([]);
  const [expandedTools, setExpandedTools] = useState<Set<number>>(new Set());
  const [currentActivity, setCurrentActivity] = useState<AgentActivity[]>([]);
  const [currentTokens, setCurrentTokens] = useState<TokenUsage>({ prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 });
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage: Message = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);
    setToolCalls([]);
    setCurrentActivity([]);

    // Add placeholder for assistant message
    const assistantIndex = messages.length + 1;
    setMessages(prev => [...prev, {
      role: 'assistant',
      content: '',
      streaming: true,
    }]);

    try {
      const response = await fetch(`${API_URL}/api/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: input,
          session_id: sessionId,
        }),
      });

      if (!response.body) {
        throw new Error('No response body');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let assistantContent = '';
      const currentToolCalls: ToolCall[] = [];

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        let currentEvent = '';
        let currentDataLines: string[] = [];

        for (const line of lines) {
          if (line.startsWith('event: ')) {
            currentEvent = line.slice(7).trim();
          } else if (line.startsWith('data: ')) {
            // Accumulate data lines (SSE supports multi-line data)
            currentDataLines.push(line.slice(6));
          } else if (line === '' && currentEvent && currentDataLines.length > 0) {
            // Process complete event - join all data lines
            const currentData = currentDataLines.join('\n').trim();
            try {
              const data = JSON.parse(currentData);

              if (currentEvent === 'session_start') {
                setSessionId(data.session_id);
              } else if (currentEvent === 'agent_ready') {
                // Show system message about tools
                setMessages(prev => {
                  const updated = [...prev];
                  updated.splice(assistantIndex, 0, {
                    role: 'system',
                    content: `🔧 Agent ready with ${data.tools_count} tools available`
                  });
                  return updated;
                });
                setCurrentActivity(prev => [...prev, {
                  type: 'thinking',
                  message: `✅ Agent initialized with ${data.tools_count} tools`,
                  timestamp: Date.now()
                }]);
              } else if (currentEvent === 'run_started') {
                setCurrentActivity(prev => [...prev, {
                  type: 'thinking',
                  message: '🚀 Starting analysis...',
                  timestamp: Date.now()
                }]);
              } else if (currentEvent === 'thinking') {
                // Handle AI reasoning/thinking events
                const statusEmojis: Record<string, string> = {
                  'reasoning': '🤔',
                  'planning': '📋',
                  'composing': '✍️',
                  'executing': '⚙️'
                };
                const emoji = statusEmojis[data.status] || '💭';
                setCurrentActivity(prev => [...prev, {
                  type: 'thinking',
                  message: `${emoji} ${data.message}`,
                  timestamp: Date.now()
                }]);
              } else if (currentEvent === 'response_delta') {
                // Handle streaming response chunks
                const assistantMsg = messages[assistantIndex];
                if (assistantMsg && assistantMsg.role === 'assistant') {
                  assistantMsg.content += data.delta;
                  setMessages([...messages]);
                }
              } else if (currentEvent === 'run_completed') {
                setCurrentActivity(prev => [...prev, {
                  type: 'thinking',
                  message: '✅ Analysis complete',
                  timestamp: Date.now()
                }]);
              } else if (currentEvent === 'tool_call') {
                currentToolCalls.push({
                  tool: data.tool,
                  arguments: data.arguments,
                });
                setToolCalls([...currentToolCalls]);
                setCurrentActivity(prev => [...prev, {
                  type: 'tool_call',
                  message: `🔧 Calling ${data.tool}(${JSON.stringify(data.arguments).slice(0, 50)}${JSON.stringify(data.arguments).length > 50 ? '...' : ''})`,
                  timestamp: Date.now()
                }]);
              } else if (currentEvent === 'tool_response') {
                // Update last tool call with response
                const lastTool = currentToolCalls[currentToolCalls.length - 1];
                if (lastTool) {
                  lastTool.success = data.success;
                  lastTool.result = data.result;
                  lastTool.error = data.error;
                  setToolCalls([...currentToolCalls]);
                }
                const status = data.success ? '✅' : '❌';
                const msg = data.result?.warning ? '⚠️ Partial data' : 'Complete';
                setCurrentActivity(prev => [...prev, {
                  type: 'tool_response',
                  message: `${status} Tool response: ${msg}`,
                  timestamp: Date.now()
                }]);
              } else if (currentEvent === 'chunk') {
                // Streaming text chunk (if available)
                assistantContent += data.text || '';
                setMessages(prev => {
                  const updated = [...prev];
                  updated[assistantIndex + (currentToolCalls.length > 0 ? 1 : 0)] = {
                    role: 'assistant',
                    content: assistantContent,
                    streaming: true,
                  };
                  return updated;
                });
              } else if (currentEvent === 'final') {
                // Final response
                setMessages(prev => {
                  const updated = [...prev];
                  const finalIndex = assistantIndex + (currentToolCalls.length > 0 ? 1 : 0);
                  updated[finalIndex] = {
                    role: 'assistant',
                    content: data.response,
                    streaming: false,
                    toolCalls: currentToolCalls.length > 0 ? currentToolCalls : undefined,
                    usage: data.usage,
                  };
                  return updated;
                });
                // Update current context tokens (shows current session usage, not cumulative)
                if (data.usage) {
                  setCurrentTokens({
                    prompt_tokens: data.usage.prompt_tokens || 0,
                    completion_tokens: data.usage.completion_tokens || 0,
                    total_tokens: data.usage.total_tokens || 0,
                  });
                }
                setCurrentActivity(prev => [...prev, {
                  type: 'thinking',
                  message: '✅ Response complete',
                  timestamp: Date.now()
                }]);
              } else if (currentEvent === 'error') {
                setMessages(prev => {
                  const updated = [...prev];
                  updated[assistantIndex] = {
                    role: 'assistant',
                    content: `❌ Error: ${data.error}`,
                    streaming: false,
                  };
                  return updated;
                });
              }
            } catch (e) {
              console.error('Failed to parse event data:', e, 'Data was:', currentData);
            }

            // Reset for next event
            currentEvent = '';
            currentDataLines = [];
          }
        }
      }
    } catch (error) {
      console.error('Error:', error);
      setMessages(prev => {
        const updated = [...prev];
        updated[assistantIndex] = {
          role: 'assistant',
          content: `❌ Connection error: ${error}`,
          streaming: false,
        };
        return updated;
      });
    } finally {
      setLoading(false);
    }
  };

  const toggleToolExpanded = (index: number) => {
    setExpandedTools(prev => {
      const newSet = new Set(prev);
      if (newSet.has(index)) {
        newSet.delete(index);
      } else {
        newSet.add(index);
      }
      return newSet;
    });
  };

  const handleNewSession = () => {
    setMessages([]);
    setSessionId(null);
    setToolCalls([]);
    setExpandedTools(new Set());
    setCurrentActivity([]);
    setCurrentTokens({ prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 });
  };

  // Helper function to extract chart data from message content
  const extractChartData = (content: string) => {
    const charts: any[] = [];
    let remainingContent = content;

    // Look for JSON blocks marked with "chart"
    const chartRegex = /```json\s+chart\s*\n([\s\S]*?)```/gi;
    let match;

    while ((match = chartRegex.exec(content)) !== null) {
      try {
        const chartData = JSON.parse(match[1]);
        charts.push(chartData);
        // Remove the chart JSON from content
        remainingContent = remainingContent.replace(match[0], '');
      } catch (e) {
        console.error('Failed to parse chart data:', e);
      }
    }

    // Also look for CHART: JSON format
    const altChartRegex = /CHART:\s*(\{[\s\S]*?\})\s*(?=\n\n|$)/gi;
    while ((match = altChartRegex.exec(content)) !== null) {
      try {
        const chartData = JSON.parse(match[1]);
        charts.push(chartData);
        remainingContent = remainingContent.replace(match[0], '');
      } catch (e) {
        console.error('Failed to parse chart data:', e);
      }
    }

    return { charts, remainingContent: remainingContent.trim() };
  };

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b px-6 py-4 shadow-sm">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Analytics Agent</h1>
            <p className="text-sm text-gray-500">OpenAI Assistants + MCP</p>
          </div>
          <div className="flex items-center gap-4">
            {/* Token Counter with Limit Bar - Shows Current Context Usage */}
            {currentTokens.total_tokens > 0 && (
              <div className="px-3 py-2 bg-blue-50 border border-blue-200 rounded-lg min-w-[200px]">
                <div className="flex items-center justify-between gap-2 mb-1">
                  <div className="text-xs text-blue-600 font-medium">
                    🎯 {currentTokens.total_tokens.toLocaleString()} tokens
                  </div>
                  <div className="text-[10px] text-blue-500 font-medium">
                    {((currentTokens.total_tokens / 128000) * 100).toFixed(1)}%
                  </div>
                </div>
                {/* Progress Bar */}
                <div className="w-full bg-blue-100 rounded-full h-1.5 mb-1">
                  <div 
                    className={`h-1.5 rounded-full transition-all duration-300 ${
                      (currentTokens.total_tokens / 128000) > 0.8 ? 'bg-red-500' :
                      (currentTokens.total_tokens / 128000) > 0.6 ? 'bg-yellow-500' :
                      'bg-blue-500'
                    }`}
                    style={{ width: `${Math.min((currentTokens.total_tokens / 128000) * 100, 100)}%` }}
                  />
                </div>
                <div className="text-[10px] text-blue-400">
                  {currentTokens.prompt_tokens.toLocaleString()} in • {currentTokens.completion_tokens.toLocaleString()} out / 128K
                </div>
              </div>
            )}
            {sessionId && (
              <div className="text-xs text-gray-500">
                Session: {sessionId.slice(-8)}
              </div>
            )}
            <button
              onClick={handleNewSession}
              className="px-3 py-1 text-sm bg-gray-100 hover:bg-gray-200 rounded-lg"
            >
              New Chat
            </button>
          </div>
        </div>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-20">
            <h2 className="text-xl font-semibold mb-2">Welcome to Analytics Agent</h2>
            <p>Ask me anything about your data!</p>
            <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-4 max-w-2xl mx-auto">
              <button
                onClick={() => setInput('What data is available?')}
                className="p-4 bg-white border rounded-lg hover:shadow-md transition text-left"
              >
                <div className="font-medium text-gray-900">📊 Explore Data</div>
                <div className="text-sm text-gray-500 mt-1">What data is available?</div>
              </button>
              <button
                onClick={() => setInput('Show me revenue metrics')}
                className="p-4 bg-white border rounded-lg hover:shadow-md transition text-left"
              >
                <div className="font-medium text-gray-900">💰 Revenue</div>
                <div className="text-sm text-gray-500 mt-1">Show me revenue metrics</div>
              </button>
            </div>
          </div>
        )}

        {messages.map((message, i) => (
          <div key={i}>
            {message.role === 'user' ? (
              <div className="flex justify-end">
                <div className="bg-blue-600 text-white px-4 py-3 rounded-lg max-w-2xl">
                  {message.content}
                </div>
              </div>
            ) : message.role === 'system' ? (
              <div className="flex justify-center">
                <div className="bg-gray-100 text-gray-700 px-4 py-2 rounded-lg text-sm">
                  {message.content}
                </div>
              </div>
            ) : (
              <div className="flex justify-start">
                <div className="bg-white border rounded-lg p-4 max-w-4xl shadow-sm">
                  {/* Real-time Activity Stream */}
                  {message.streaming && currentActivity.length > 0 && (
                    <div className="mb-4 space-y-1 border-l-2 border-blue-400 pl-3 py-2 bg-blue-50 rounded">
                      <div className="text-xs font-semibold text-blue-700 mb-2">
                        🔄 Agent Activity
                      </div>
                      {currentActivity.map((activity, idx) => (
                        <div key={idx} className="text-xs text-gray-700 flex items-start gap-2 animate-fade-in">
                          <span className="opacity-50">
                            {new Date(activity.timestamp).toLocaleTimeString('en-US', { 
                              hour12: false, 
                              hour: '2-digit', 
                              minute: '2-digit', 
                              second: '2-digit' 
                            })}
                          </span>
                          <span className={
                            activity.type === 'tool_call' ? 'text-blue-600' :
                            activity.type === 'tool_response' ? 'text-green-600' :
                            'text-gray-600'
                          }>
                            {activity.message}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                  
                  {message.toolCalls && message.toolCalls.length > 0 && (
                    <div className="mb-4 space-y-2">
                      <div className="text-sm font-medium text-gray-700">
                        🔧 Tool Execution
                      </div>
                      {message.toolCalls.map((toolCall, idx) => (
                        <div key={idx} className="border rounded-lg bg-gray-50">
                          <button
                            onClick={() => toggleToolExpanded(idx)}
                            className="w-full px-3 py-2 flex items-center justify-between text-left hover:bg-gray-100"
                          >
                            <span className="text-sm">
                              {toolCall.success !== undefined ? (
                                toolCall.success ? '✅' : '❌'
                              ) : '⏳'}
                              {' '}
                              {toolCall.tool}
                            </span>
                            <span className="text-xs text-gray-500">
                              {expandedTools.has(idx) ? '▼' : '▶'}
                            </span>
                          </button>
                          {expandedTools.has(idx) && (
                            <div className="px-3 py-2 border-t bg-white text-xs">
                              {toolCall.arguments && (
                                <div className="mb-2">
                                  <div className="font-medium text-gray-700 mb-1">▼ Arguments:</div>
                                  <pre className="mt-1 p-3 bg-slate-800 text-slate-100 rounded overflow-x-auto text-xs font-mono border border-slate-700">
                                    {JSON.stringify(toolCall.arguments, null, 2)}
                                  </pre>
                                </div>
                              )}
                              {toolCall.result && (
                                <div>
                                  <div className="font-medium text-gray-700 mb-1">▼ Result:</div>
                                  <pre className="mt-1 p-3 bg-slate-800 text-slate-100 rounded overflow-x-auto max-h-60 text-xs font-mono border border-slate-700">
                                    {JSON.stringify(toolCall.result, null, 2)}
                                  </pre>
                                </div>
                              )}
                              {toolCall.error && (
                                <div className="mt-2 p-2 bg-red-50 border border-red-200 rounded">
                                  <div className="font-medium text-red-700">Error:</div>
                                  <div className="text-red-600 mt-1">{toolCall.error}</div>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                  
                  <div className="prose prose-sm max-w-none prose-pre:p-0 prose-pre:bg-transparent prose-code:text-sm">
                    {message.streaming && !message.content && currentActivity.length === 0 ? (
                      <div className="text-gray-500 italic">Connecting...</div>
                    ) : (() => {
                      const { charts, remainingContent } = extractChartData(message.content);
                      return (
                        <>
                          <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            rehypePlugins={[rehypeHighlight]}
                            components={{
                              code: ({node, inline, className, children, ...props}: any) => {
                                const match = /language-(\w+)/.exec(className || '');
                                return !inline ? (
                                  <code className={className} {...props}>
                                    {children}
                                  </code>
                                ) : (
                                  <code className="bg-gray-100 text-red-600 px-1.5 py-0.5 rounded text-sm" {...props}>
                                    {children}
                                  </code>
                                );
                              }
                            }}
                          >
                            {remainingContent}
                          </ReactMarkdown>
                          {charts.map((chartData, idx) => (
                            <Chart key={idx} chartData={chartData} />
                          ))}
                        </>
                      );
                    })()}
                  </div>
                  
                  {/* Token Usage for this message */}
                  {message.usage && (
                    <div className="mt-3 pt-3 border-t text-xs text-gray-500 flex items-center gap-4">
                      <span>🎯 Tokens: {message.usage.total_tokens.toLocaleString()}</span>
                      <span className="opacity-60">
                        ({message.usage.prompt_tokens.toLocaleString()} in / {message.usage.completion_tokens.toLocaleString()} out)
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        ))}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <footer className="bg-white border-t px-6 py-4 shadow-sm">
        <form onSubmit={handleSubmit} className="flex space-x-3 max-w-4xl mx-auto">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={loading ? "Thinking..." : "Ask a question about your data..."}
            className="flex-1 border rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
            disabled={loading}
          />
          <button
            type="submit"
            className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed font-medium"
            disabled={loading || !input.trim()}
          >
            {loading ? '⏳' : 'Send'}
          </button>
        </form>
      </footer>
    </div>
  );
}
