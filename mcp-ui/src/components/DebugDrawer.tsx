import { useEffect, useRef, useState, useCallback } from 'react';
import { X, Terminal, ArrowUpRight, ArrowDownLeft } from 'lucide-react';

interface LogEntry {
    type: 'req' | 'res' | 'info';
    content: string;
    timestamp: number;
}

interface DebugDrawerProps {
    isOpen: boolean;
    logs: string[];
    onClose: () => void;
}

export default function DebugDrawer({ isOpen, logs, onClose }: DebugDrawerProps) {
    const endRef = useRef<HTMLDivElement>(null);
    const [height, setHeight] = useState(320);
    const [isDragging, setIsDragging] = useState(false);

    // Auto-scroll to bottom
    useEffect(() => {
        if (isOpen) {
            endRef.current?.scrollIntoView({ behavior: 'smooth' });
        }
    }, [logs, isOpen]);

    // Resize Logic
    const startResizing = useCallback((e: React.MouseEvent) => {
        setIsDragging(true);
        e.preventDefault(); // Prevent text selection
    }, []);

    const stopResizing = useCallback(() => {
        setIsDragging(false);
    }, []);

    const resize = useCallback((e: MouseEvent) => {
        if (isDragging) {
            // Height is distance from bottom (which is window.innerHeight) to mouse Y
            const newHeight = window.innerHeight - e.clientY;
            // Min height 100px, Max height window - 100px
            if (newHeight >= 100 && newHeight <= window.innerHeight - 100) {
                setHeight(newHeight);
            }
        }
    }, [isDragging]);

    useEffect(() => {
        if (isDragging) {
            window.addEventListener('mousemove', resize);
            window.addEventListener('mouseup', stopResizing);
        }

        return () => {
            // Clean up
            window.removeEventListener('mousemove', resize);
            window.removeEventListener('mouseup', stopResizing);
        };
    }, [isDragging, resize, stopResizing]);

    if (!isOpen) return null;

    // Parse raw strings into structured logs
    const parsedLogs: LogEntry[] = logs.map(log => {
        if (log.startsWith('DEBUG_REQ:')) {
            return { type: 'req', content: log.replace('DEBUG_REQ:', '').trim(), timestamp: Date.now() };
        }
        if (log.startsWith('DEBUG_RES:')) {
            return { type: 'res', content: log.replace('DEBUG_RES:', '').trim(), timestamp: Date.now() };
        }
        return { type: 'info', content: log, timestamp: Date.now() };
    });

    return (
        <div
            style={{ height: `${height}px` }}
            className="fixed bottom-0 left-0 right-0 bg-slate-950 border-t border-slate-700 shadow-2xl z-40 flex flex-col font-mono text-sm"
        >
            {/* Drag Handle */}
            <div
                onMouseDown={startResizing}
                className="h-2 w-full bg-slate-800 hover:bg-blue-600 transition-colors cursor-ns-resize flex items-center justify-center flex-shrink-0"
            >
                {/* Tiny grip indicator */}
                <div className="w-10 h-1 bg-slate-600 rounded-full opacity-50" />
            </div>

            {/* Header */}
            <div className="flex items-center justify-between px-4 py-2 bg-slate-900 border-b border-slate-800 flex-shrink-0">
                <div className="flex items-center gap-2 text-slate-400">
                    <Terminal className="w-4 h-4" />
                    <span className="font-bold text-xs uppercase tracking-wider">System Events / Debug Stream</span>
                </div>
                <button onClick={onClose} className="text-slate-500 hover:text-white">
                    <X className="w-4 h-4" />
                </button>
            </div>

            {/* Log Stream */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
                {parsedLogs.length === 0 && (
                    <div className="text-slate-600 italic text-center mt-10">No logs yet...</div>
                )}

                {parsedLogs.map((log, i) => (
                    <div key={i} className="flex gap-3">
                        {/* Icon */}
                        <div className="flex-shrink-0 mt-0.5">
                            {log.type === 'req' && <ArrowUpRight className="w-3 h-3 text-blue-500" />}
                            {log.type === 'res' && <ArrowDownLeft className="w-3 h-3 text-green-500" />}
                            {log.type === 'info' && <div className="w-1.5 h-1.5 rounded-full bg-slate-600 mt-1.5" />}
                        </div>

                        {/* Content */}
                        <div className="flex-1 break-all whitespace-pre-wrap text-xs">
                            {log.type === 'req' && <span className="text-blue-400 font-bold block mb-1">TOOL CALL</span>}
                            {log.type === 'res' && <span className="text-green-400 font-bold block mb-1">RETURN VALUE</span>}

                            <span className={
                                log.type === 'req' ? 'text-blue-300' :
                                    log.type === 'res' ? 'text-slate-300' :
                                        'text-slate-500'
                            }>
                                {log.content}
                            </span>
                        </div>
                    </div>
                ))}
                <div ref={endRef} />
            </div>
        </div>
    );
}