// src/components/Sidebar.tsx
import { useEffect, useState } from 'react';
import { MessageSquarePlus, History, Settings, Box, Trash2, MessageSquare, FolderOpen, Terminal } from 'lucide-react';
import FileExplorer from './FileExplorer';

interface Session {
    id: string;
    title: string;
    created_at: string;
}

interface SidebarProps {
    currentSessionId: string | null;
    onSessionSelect: (id: string) => void;
    refreshTrigger?: number;
    onFileSelect: (file: any) => void;
    onToggleDebug: () => void;
}

export default function Sidebar({ currentSessionId, onSessionSelect, refreshTrigger, onFileSelect, onToggleDebug }: SidebarProps) {
    const [sessions, setSessions] = useState<Session[]>([]);
    const [activeTab, setActiveTab] = useState<'chats' | 'files'>('chats');

    // 1. Fetch Sessions on Load
    useEffect(() => {
        fetchSessions();
    }, [currentSessionId, refreshTrigger]);

    const fetchSessions = async () => {
        try {
            const res = await fetch('http://localhost:8000/sessions');
            const data = await res.json();
            setSessions(data);
        } catch (e) {
            console.error("Failed to load sessions", e);
        }
    };

    // 2. Handle New Chat
    const handleNewChat = async () => {
        try {
            const res = await fetch('http://localhost:8000/sessions', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title: 'New Conversation' })
            });
            const newSession = await res.json();
            // Refresh list and select the new one
            setSessions([newSession, ...sessions]);
            onSessionSelect(newSession.id);
        } catch (e) {
            console.error("Failed to create session", e);
        }
    };

    // 3. Handle Delete
    const handleDelete = async (e: React.MouseEvent, id: string) => {
        e.stopPropagation(); // Prevent triggering the select click
        if (!confirm('Delete this chat?')) return;

        try {
            await fetch(`http://localhost:8000/sessions/${id}`, { method: 'DELETE' });
            setSessions(sessions.filter(s => s.id !== id));

            // If we deleted the active one, select the first available
            if (id === currentSessionId && sessions.length > 1) {
                onSessionSelect(sessions[0].id === id ? sessions[1].id : sessions[0].id);
            }
        } catch (e) {
            console.error("Failed to delete", e);
        }
    };

    return (
        <div className="w-64 bg-slate-900 text-slate-300 h-screen flex flex-col border-r border-slate-800 flex-shrink-0">
            {/* Header */}
            <div className="p-4 border-b border-slate-800 flex items-center gap-2 font-bold text-white">
                <Box className="w-6 h-6 text-blue-500" />
                <span>MCP Client UI</span>
            </div>

            {/* TAB SWITCHER */}
            <div className="flex border-b border-slate-800">
                <button
                    onClick={() => setActiveTab('chats')}
                    className={`flex-1 p-3 text-sm font-medium flex items-center justify-center gap-2 ${activeTab === 'chats' ? 'text-blue-400 border-b-2 border-blue-500 bg-slate-800/50' : 'text-slate-500 hover:text-slate-300'
                        }`}
                >
                    <MessageSquare className="w-4 h-4" /> Chats
                </button>
                <button
                    onClick={() => setActiveTab('files')}
                    className={`flex-1 p-3 text-sm font-medium flex items-center justify-center gap-2 ${activeTab === 'files' ? 'text-blue-400 border-b-2 border-blue-500 bg-slate-800/50' : 'text-slate-500 hover:text-slate-300'
                        }`}
                >
                    <FolderOpen className="w-4 h-4" /> Files
                </button>
            </div>

            {/* New Chat Button */}

            {activeTab === 'chats' ? (<>

                <div className="p-4">
                    <button
                        onClick={handleNewChat}
                        className="w-full bg-blue-600 hover:bg-blue-700 text-white rounded-lg p-3 flex items-center justify-center gap-2 transition-colors shadow-lg shadow-blue-900/20"
                    >
                        <MessageSquarePlus className="w-4 h-4" />
                        New Chat
                    </button>
                </div>

                {/* History List */}
                <div className="flex-1 overflow-y-auto px-2 custom-scrollbar">
                    <div className="text-xs font-semibold text-slate-500 uppercase px-2 mb-2">Recent</div>
                    <div className="space-y-1">
                        {sessions.map((session) => (
                            <button
                                key={session.id}
                                onClick={() => onSessionSelect(session.id)}
                                className={`w-full text-left p-2 rounded-lg flex items-center justify-between group transition-all ${currentSessionId === session.id
                                    ? 'bg-slate-800 text-blue-400 border border-slate-700'
                                    : 'hover:bg-slate-800/50 text-slate-400'
                                    }`}
                            >
                                <div className="flex items-center gap-2 overflow-hidden">
                                    <History className={`w-4 h-4 flex-shrink-0 ${currentSessionId === session.id ? 'text-blue-500' : 'opacity-50'}`} />
                                    <span className="truncate text-sm">{session.title}</span>
                                </div>

                                {/* Delete Button (Visible on Hover) */}
                                <div
                                    onClick={(e) => handleDelete(e, session.id)}
                                    className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-500/20 hover:text-red-400 rounded transition-all"
                                >
                                    <Trash2 className="w-3 h-3" />
                                </div>
                            </button>
                        ))}
                    </div>
                </div>

            </>) : (
                <div className="flex-1 p-2">
                    <FileExplorer
                        refreshTrigger={refreshTrigger}
                        onFileSelect={onFileSelect}
                    />
                </div>)}

            {/* Footer */}
            <div className="p-4 border-t border-slate-800 space-y-2">
                <button
                    onClick={onToggleDebug}
                    className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors w-full p-2 rounded hover:bg-slate-800"
                >
                    <Terminal className="w-4 h-4" />
                    Debug Console
                </button>
                <button className="flex items-center gap-2 text-sm hover:text-white transition-colors w-full p-2 rounded hover:bg-slate-800">
                    <Settings className="w-4 h-4" />
                    Settings
                </button>
            </div>
        </div>
    );
}