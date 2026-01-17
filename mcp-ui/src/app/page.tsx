'use client';

import { useState, useEffect, useRef } from 'react';
import Sidebar from '@/components/Sidebar';
import MessageBubble from '@/components/MessageBubble';
import AgentIndicator from '@/components/AgentIndicator';
import FileViewer from '@/components/FileViewer';
import StreamingBubble from '@/components/StreamingBubble';  // NEW
import { Send, Wifi, WifiOff, Loader2 } from 'lucide-react';
import { useMCP } from '@/hooks/useMCP';
import DebugDrawer from '@/components/DebugDrawer';

export default function Home() {
  // --- STATE ---
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [isCreatingSession, setIsCreatingSession] = useState(true);

  // Triggers updates in the Sidebar (e.g., when a chat is renamed)
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  // Controls the File Viewer Modal
  const [selectedFile, setSelectedFile] = useState<{ name: string, path: string } | null>(null);

  const [input, setInput] = useState('');

  const [isDebugOpen, setIsDebugOpen] = useState(false); // NEW

  // --- HOOKS ---

  // 1. MCP Hook with Callback
  // When 'session_renamed' happens, we increment refreshTrigger to update the sidebar
  const { messages, sendMessage, status, agentStatus, debugLogs, streamingContent } = useMCP(sessionId, () => {
    setRefreshTrigger(prev => prev + 1);
  });

  // 2. Auto-scroll logic (trigger on messages OR streaming updates)
  const messagesEndRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingContent]);

  // 3. Session Initialization on Mount
  useEffect(() => {
    async function initSession() {
      try {
        const res = await fetch('http://localhost:8000/sessions');
        const sessions = await res.json();

        if (sessions.length > 0) {
          // Load most recent existing session
          setSessionId(sessions[0].id);
        } else {
          // Create a fresh session
          const createRes = await fetch('http://localhost:8000/sessions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: 'New Conversation' })
          });
          const newSession = await createRes.json();
          setSessionId(newSession.id);
        }
      } catch (e) {
        console.error("Failed to init session", e);
      } finally {
        setIsCreatingSession(false);
      }
    }

    initSession();
  }, []);

  // --- HANDLERS ---

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || !sessionId) return;
    sendMessage(input);
    setInput('');
  };

  // --- RENDER ---

  if (isCreatingSession) {
    return (
      <div className="h-screen bg-slate-950 flex items-center justify-center text-slate-400">
        <Loader2 className="w-6 h-6 animate-spin mr-2" />
        Initializing Workspace...
      </div>
    );
  }

  return (
    <div className="flex h-screen bg-slate-950 text-slate-200 font-sans">

      {/* 1. Visual Agent Status Indicator (Floating Badge) */}
      <AgentIndicator status={agentStatus} />

      <DebugDrawer
        isOpen={isDebugOpen}
        logs={debugLogs}
        onClose={() => setIsDebugOpen(false)}
      />

      {/* 2. File Viewer Modal (Overlay) */}
      <FileViewer
        file={selectedFile}
        onClose={() => setSelectedFile(null)}
      />

      {/* 3. Sidebar (Chats & Files) */}
      <Sidebar
        currentSessionId={sessionId}
        onSessionSelect={setSessionId}
        refreshTrigger={refreshTrigger}
        onFileSelect={setSelectedFile}
        onToggleDebug={() => setIsDebugOpen(!isDebugOpen)}
      />

      {/* 4. Main Chat Area */}
      <main className="flex-1 flex flex-col h-screen relative">
        {/* Messages List */}
        <div className="flex-1 overflow-y-auto p-6 scroll-smooth">
          <div className="max-w-3xl mx-auto space-y-6 pb-32">
            {messages.length === 0 ? (
              <div className="text-center text-slate-500 mt-20">
                <p>Session: {sessionId?.slice(0, 8)}...</p>
                <p>Ready to code.</p>
              </div>
            ) : (
              messages.map((msg) => (
                <MessageBubble key={msg.id} message={msg} />
              ))
            )}

            {/* NEW: Show streaming bubble when AI is generating */}
            {streamingContent && (
              <StreamingBubble
                content={streamingContent}
                agentName={agentStatus.agent !== 'idle' ? agentStatus.agent : 'Agent'}
              />
            )}

            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Input Form */}
        <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-slate-950 via-slate-950 to-transparent pt-10 pb-6 px-6">
          <div className="max-w-3xl mx-auto">
            <form onSubmit={handleSubmit} className="relative flex items-end gap-2 bg-slate-900 border border-slate-700 rounded-xl p-2 shadow-2xl focus-within:border-blue-500/50 transition-colors">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask the agent to build something..."
                className="flex-1 bg-transparent border-none focus:ring-0 text-white placeholder-slate-500 resize-none max-h-32 min-h-[44px] py-2 px-2"
                rows={1}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSubmit(e);
                  }
                }}
              />
              <button
                type="submit"
                disabled={status !== 'connected' || !input.trim()}
                className="p-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                <Send className="w-5 h-5" />
              </button>
            </form>

            <div className="flex justify-center items-center gap-2 text-xs text-slate-600 mt-2">
              {status === 'connected' ? (
                <span className="flex items-center gap-1 text-emerald-500"><Wifi className="w-3 h-3" /> Online</span>
              ) : (
                <span className="flex items-center gap-1 text-red-500"><WifiOff className="w-3 h-3" /> Offline</span>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}