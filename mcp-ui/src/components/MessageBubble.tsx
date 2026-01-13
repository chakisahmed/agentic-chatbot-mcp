// src/components/MessageBubble.tsx
import { useState } from 'react';
import { Message } from '@/types/chat';
import { User, Bot, Terminal, CheckCircle2, XCircle, ChevronDown, ChevronRight, Activity } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import remarkGfm from 'remark-gfm';

export default function MessageBubble({ message }: { message: Message }) {
    const isUser = message.role === 'user';
    const [isToolsExpanded, setIsToolsExpanded] = useState(false);

    return (
        <div className={`flex gap-4 mb-6 ${isUser ? 'flex-row-reverse' : ''}`}>
            {/* Avatar */}
            <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${isUser ? 'bg-blue-600' : 'bg-emerald-600'}`}>
                {isUser ? <User className="w-5 h-5 text-white" /> : <Bot className="w-5 h-5 text-white" />}
            </div>

            {/* Content Wrapper */}
            <div className={`flex flex-col max-w-[85%] ${isUser ? 'items-end' : 'items-start'}`}>

                {/* 1. TEXT BUBBLE (Markdown + Code Highlighting) */}
                <div className={`px-4 py-3 rounded-2xl shadow-md ${isUser ? 'bg-blue-600 text-white' : 'bg-slate-800 text-slate-200 border border-slate-700'}`}>
                    <div className={`prose ${isUser ? 'prose-invert' : 'prose-invert'} max-w-none text-sm leading-relaxed`}>
                        <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            components={{
                                // Custom renderer for code blocks
                                code({ node, inline, className, children, ...props }: any) {
                                    const match = /language-(\w+)/.exec(className || '');
                                    return !inline && match ? (
                                        <div className="rounded-md overflow-hidden my-2 border border-slate-700">
                                            <div className="bg-slate-900 px-3 py-1 text-xs text-slate-400 border-b border-slate-700 font-mono flex justify-between">
                                                <span>{match[1]}</span>
                                            </div>
                                            <SyntaxHighlighter
                                                {...props}
                                                style={vscDarkPlus}
                                                language={match[1]}
                                                PreTag="div"
                                                customStyle={{ margin: 0, padding: '1rem', background: '#0f172a' }} // Matches slate-900
                                            >
                                                {String(children).replace(/\n$/, '')}
                                            </SyntaxHighlighter>
                                        </div>
                                    ) : (
                                        <code className={`${isUser ? 'bg-blue-700' : 'bg-slate-700'} px-1 py-0.5 rounded text-xs font-mono`} {...props}>
                                            {children}
                                        </code>
                                    );
                                }
                            }}
                        >
                            {message.content}
                        </ReactMarkdown>
                    </div>
                </div>

                {/* 2. COLLAPSIBLE TOOL LOGS ("Thinking Process") */}
                {message.toolCalls && message.toolCalls.length > 0 && (
                    <div className="mt-2 w-full">
                        <button
                            onClick={() => setIsToolsExpanded(!isToolsExpanded)}
                            className="flex items-center gap-2 text-xs text-slate-500 hover:text-slate-300 transition-colors mb-2 ml-1"
                        >
                            {isToolsExpanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                            <Activity className="w-3 h-3" />
                            <span>
                                {isToolsExpanded ? 'Hide' : 'Show'} Thinking Process ({message.toolCalls.length} Steps)
                            </span>
                        </button>

                        {isToolsExpanded && (
                            <div className="space-y-3 animate-in fade-in slide-in-from-top-2 duration-200">
                                {message.toolCalls.map((tool) => (
                                    <div key={tool.id} className="bg-slate-900/50 border border-slate-800 rounded-lg overflow-hidden text-sm">
                                        {/* Tool Header */}
                                        <div className="bg-slate-900 px-3 py-2 flex items-center justify-between border-b border-slate-800">
                                            <div className="flex items-center gap-2 text-blue-400">
                                                <Terminal className="w-4 h-4" />
                                                <span className="font-mono font-bold text-xs">{tool.name}</span>
                                            </div>
                                            <div className="flex items-center gap-2">
                                                {tool.status === 'completed' && <CheckCircle2 className="w-4 h-4 text-emerald-500" />}
                                                {tool.status === 'failed' && <XCircle className="w-4 h-4 text-red-500" />}
                                            </div>
                                        </div>

                                        {/* Arguments */}
                                        <div className="px-3 py-2 border-b border-slate-800/50 bg-slate-900/30">
                                            <div className="text-[10px] uppercase text-slate-500 font-semibold mb-1">Input</div>
                                            <pre className="text-xs text-slate-400 overflow-x-auto font-mono custom-scrollbar">
                                                {JSON.stringify(tool.args, null, 2)}
                                            </pre>
                                        </div>

                                        {/* Result */}
                                        {tool.result && (
                                            <div className="px-3 py-2 bg-black/20">
                                                <div className="text-[10px] uppercase text-slate-500 font-semibold mb-1">Output</div>
                                                <pre className="text-xs text-emerald-400/80 overflow-x-auto font-mono whitespace-pre-wrap custom-scrollbar max-h-40">
                                                    {tool.result}
                                                </pre>
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}