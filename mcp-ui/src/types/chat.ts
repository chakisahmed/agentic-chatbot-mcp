// src/types/chat.ts
export type Role = 'user' | 'assistant' | 'system';

export interface ToolCall {
    id: string;
    name: string;
    args: Record<string, any>;
    status: 'running' | 'completed' | 'failed';
    result?: string;
}

export interface Message {
    id: string;
    role: Role;
    content: string;
    toolCalls?: ToolCall[];
    timestamp: number;
}

export interface ChatSession {
    id: string;
    title: string;
    messages: Message[];
    updatedAt: number;
}