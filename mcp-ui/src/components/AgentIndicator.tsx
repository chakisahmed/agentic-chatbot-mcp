import { Bot, Code2, Search, Database, BrainCircuit, Loader2 } from 'lucide-react';
import { AgentStatus } from '@/hooks/useMCP';

const AGENT_CONFIG = {
    supervisor: { name: 'Supervisor', color: 'bg-purple-600', icon: BrainCircuit },
    coder: { name: 'Coder Agent', color: 'bg-blue-600', icon: Code2 },
    researcher: { name: 'Researcher', color: 'bg-amber-600', icon: Search },
    analyst: { name: 'Data Analyst', color: 'bg-emerald-600', icon: Database },
    idle: { name: 'System', color: 'bg-slate-700', icon: Bot },
};

export default function AgentIndicator({ status }: { status: AgentStatus }) {
    if (status.agent === 'idle' && !status.message) return null;

    const config = AGENT_CONFIG[status.agent] || AGENT_CONFIG.idle;
    const Icon = config.icon;

    return (
        <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 animate-in slide-in-from-top-4 fade-in duration-300">
            <div className="flex items-center gap-3 bg-slate-900/90 backdrop-blur border border-slate-700 p-2 pr-4 rounded-full shadow-2xl">
                {/* Icon Circle */}
                <div className={`w-8 h-8 rounded-full ${config.color} flex items-center justify-center shadow-lg relative`}>
                    <Icon className="w-4 h-4 text-white" />
                    {status.agent !== 'idle' && (
                        <div className="absolute -bottom-1 -right-1">
                            <span className="relative flex h-2.5 w-2.5">
                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-white opacity-75"></span>
                                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-green-400"></span>
                            </span>
                        </div>
                    )}
                </div>

                {/* Text Info */}
                <div className="flex flex-col">
                    <span className={`text-[10px] font-bold uppercase tracking-wider ${config.color.replace('bg-', 'text-')}`}>
                        {config.name} Working
                    </span>
                    <span className="text-xs text-slate-300 max-w-[200px] truncate">
                        {status.message.replace(/^(🤖|👔).*?:\s*/, '')} {/* Clean up prefixes */}
                    </span>
                </div>

                {status.agent !== 'idle' && (
                    <Loader2 className="w-3 h-3 text-slate-500 animate-spin ml-2" />
                )}
            </div>
        </div>
    );
}