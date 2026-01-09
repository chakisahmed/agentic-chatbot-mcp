import { useState, useEffect, useRef, useCallback } from 'react';
import { Message } from '@/types/chat';
// Define the shape of our status
export interface AgentStatus {
    agent: 'supervisor' | 'coder' | 'researcher' | 'analyst' | 'idle';
    message: string;
}
export function useMCP(sessionId: string | null, onSessionUpdate?: () => void) {
    const [messages, setMessages] = useState<Message[]>([]);
    const [status, setStatus] = useState<'connecting' | 'connected' | 'disconnected'>('disconnected');

    const [agentStatus, setAgentStatus] = useState<AgentStatus>({ agent: 'idle', message: '' });
    const socketRef = useRef<WebSocket | null>(null);

    const [debugLogs, setDebugLogs] = useState<string[]>([]);

    // NEW: Track streaming content for live typing effect
    const [streamingContent, setStreamingContent] = useState<string>('');

    // 1. Fetch History when Session ID changes
    useEffect(() => {
        if (!sessionId) {
            setMessages([]);
            setDebugLogs([]);
            return;
        }

        async function fetchHistory() {
            try {
                const res = await fetch(`http://localhost:8000/sessions/${sessionId}/messages`);
                const data = await res.json();

                // Map DB format to UI format
                const history: Message[] = data.map((msg: any) => ({
                    id: msg.id.toString(),
                    role: msg.role,
                    content: msg.content,
                    // Parse tool_calls if they exist and are a string
                    toolCalls: typeof msg.tool_calls === 'string'
                        ? JSON.parse(msg.tool_calls)
                        : msg.tool_calls || [],
                    timestamp: new Date(msg.created_at).getTime(),
                }));
                setMessages(history);
            } catch (error) {
                console.error('Failed to load history:', error);
            }
        }

        fetchHistory();
    }, [sessionId]);

    // 2. WebSocket Connection
    useEffect(() => {
        if (!sessionId) return;

        // Connect to the specific session channel
        const ws = new WebSocket(`ws://localhost:8000/ws/${sessionId}`);
        socketRef.current = ws;
        setStatus('connecting');

        ws.onopen = () => {
            console.log(`✅ Connected to session: ${sessionId}`);
            setStatus('connected');
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);

                // Handle different message types from api_server.py
                if (data.type === 'message' && data.role === 'assistant') {

                    setAgentStatus({ agent: 'idle', message: '' });
                    // Final response from the agent
                    const newMessage: Message = {
                        id: Date.now().toString(),
                        role: 'assistant',
                        content: data.content,
                        timestamp: Date.now(),
                    };
                    setMessages((prev) => [...prev, newMessage]);
                }
                else if (data.type === 'session_renamed') {
                    // 🔥 TRIGGER REFRESH
                    console.log("Renamed event received, refreshing sidebar...");
                    if (onSessionUpdate) onSessionUpdate();
                }
                else if (data.type === 'log') {

                    setDebugLogs(prev => [...prev, data.content]);

                    // Parse log to detect agent
                    const content = data.content as string;
                    let activeAgent: AgentStatus['agent'] = 'idle';

                    if (content.includes('SUPERVISOR')) activeAgent = 'supervisor';
                    else if (content.includes('Coder')) activeAgent = 'coder';
                    else if (content.includes('Researcher')) activeAgent = 'researcher';
                    else if (content.includes('Analyst')) activeAgent = 'analyst';

                    // If we found an agent, update status. Otherwise keep previous agent.
                    if (activeAgent !== 'idle') {
                        setAgentStatus({ agent: activeAgent, message: content });
                    } else {
                        // Just update the message for the current agent
                        setAgentStatus(prev => ({ ...prev, message: content }));
                    }

                    // NEW: Detect streaming content (partial thoughts)
                    // Look for the "... " prefix which indicates streaming chunks
                    if (content.includes('  ...')) {
                        // Extract the streamed text after "... "
                        const streamMatch = content.match(/\.\.\. (.*)/);
                        if (streamMatch) {
                            setStreamingContent(streamMatch[1]);
                        }
                    } else if (content.includes('THOUGHT:')) {
                        // When we get the full THOUGHT, clear streaming
                        setStreamingContent('');
                    }

                    console.log('🤖 Agent Log:', content);
                }
                else if (data.type === 'status') {
                    setAgentStatus(prev => ({ ...prev, message: data.content }));
                }

            } catch (e) {
                console.error('Error parsing WebSocket message:', event.data, e);
            }
        };

        ws.onclose = () => {
            console.log('❌ Disconnected');
            setStatus('disconnected');
        };

        ws.onerror = (error) => {
            console.error('WebSocket Error:', error);
            setStatus('disconnected');
        };

        return () => {
            ws.close();
        };
    }, [sessionId]);

    const sendMessage = useCallback((content: string) => {
        if (socketRef.current && socketRef.current.readyState === WebSocket.OPEN) {
            // Send as plain text (backend handles wrapping it)
            socketRef.current.send(content);

            // Optimistically update UI
            const userMsg: Message = {
                id: Date.now().toString(),
                role: 'user',
                content: content,
                timestamp: Date.now(),
            };
            setMessages((prev) => [...prev, userMsg]);
        } else {
            console.error('WebSocket not connected');
        }
    }, []);

    return {
        messages,
        sendMessage,
        status,
        agentStatus,
        debugLogs,
        streamingContent  // NEW
    };
}