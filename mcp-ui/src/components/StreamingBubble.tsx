// src/components/StreamingBubble.tsx
import { Bot, Sparkles } from 'lucide-react';

interface StreamingBubbleProps {
    content: string;
    agentName?: string;
}

export default function StreamingBubble({ content, agentName = 'Agent' }: StreamingBubbleProps) {
    if (!content) return null;

    return (
        <div className="flex gap-4 mb-6 animate-in fade-in slide-in-from-bottom-2 duration-300">
            {/* Avatar */}
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-purple-600 to-blue-600 flex items-center justify-center flex-shrink-0 shadow-lg shadow-purple-500/20">
                <Bot className="w-5 h-5 text-white" />
                {/* Pulsing indicator */}
                <span className="absolute -bottom-0.5 -right-0.5 flex h-3 w-3">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-purple-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-3 w-3 bg-purple-500"></span>
                </span>
            </div>

            {/* Content Wrapper */}
            <div className="flex flex-col max-w-[85%] items-start">
                {/* Label */}
                <div className="flex items-center gap-1.5 mb-1 text-xs text-purple-400">
                    <Sparkles className="w-3 h-3" />
                    <span className="font-medium">{agentName} is thinking...</span>
                </div>

                {/* Streaming Text Bubble */}
                <div className="px-4 py-3 rounded-2xl shadow-md bg-gradient-to-br from-slate-800 to-slate-900 border border-purple-500/30 text-slate-200">
                    <div className="text-sm leading-relaxed font-mono">
                        {content}
                        {/* Blinking cursor */}
                        <span className="inline-block w-2 h-4 ml-1 bg-purple-400 animate-pulse rounded-sm" />
                    </div>
                </div>

                {/* Shimmer effect bar */}
                <div className="mt-2 h-1 w-24 bg-gradient-to-r from-purple-600/0 via-purple-500/50 to-purple-600/0 rounded-full animate-pulse" />
            </div>
        </div>
    );
}
