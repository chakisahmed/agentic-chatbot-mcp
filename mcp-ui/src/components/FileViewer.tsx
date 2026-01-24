import { useEffect, useState } from 'react';
import { X, Copy, Check, Save, Edit2, Loader2 } from 'lucide-react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';

interface FileViewerProps {
    file: { name: string; path: string } | null;
    onClose: () => void;
}

export default function FileViewer({ file, onClose }: FileViewerProps) {
    const [content, setContent] = useState('');
    const [loading, setLoading] = useState(false);
    const [saving, setSaving] = useState(false); // New state
    const [copied, setCopied] = useState(false);
    const [isEditing, setIsEditing] = useState(false); // New state

    useEffect(() => {
        if (!file) return;

        const loadContent = async () => {
            setLoading(true);
            try {
                const res = await fetch(`http://localhost:8000/files/content?path=${encodeURIComponent(file.path)}`);
                const data = await res.json();
                setContent(data.content || 'Error loading file');
            } catch (e) {
                setContent('Error loading file');
            } finally {
                setLoading(false);
            }
        };

        loadContent();
        setIsEditing(false); // Reset edit mode on new file
    }, [file]);

    const handleSave = async () => {
        if (!file) return;
        setSaving(true);
        try {
            const res = await fetch('http://localhost:8000/files/save', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ path: file.path, content: content })
            });

            if (res.ok) {
                setIsEditing(false); // Exit edit mode on success
            } else {
                alert('Failed to save file');
            }
        } catch (e) {
            console.error(e);
            alert('Error saving file');
        } finally {
            setSaving(false);
        }
    };

    const handleCopy = () => {
        navigator.clipboard.writeText(content);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    if (!file) return null;

    return (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-6 animate-in fade-in duration-200">
            <div className="bg-slate-900 border border-slate-700 w-full max-w-4xl h-[80vh] rounded-xl flex flex-col shadow-2xl overflow-hidden">
                {/* Header */}
                <div className="flex items-center justify-between p-4 border-b border-slate-700 bg-slate-800">
                    <div className="flex items-center gap-3">
                        <div className="font-mono font-bold text-blue-400">{file.name}</div>
                        <div className="text-xs text-slate-500">{file.path}</div>
                        {isEditing && <span className="text-xs bg-amber-500/20 text-amber-400 px-2 py-0.5 rounded">EDITING</span>}
                    </div>

                    <div className="flex items-center gap-2">
                        {/* Edit / Save Controls */}
                        {isEditing ? (
                            <button
                                onClick={handleSave}
                                disabled={saving}
                                className="flex items-center gap-2 px-3 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors text-sm font-medium"
                            >
                                {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                                Save
                            </button>
                        ) : (
                            <button
                                onClick={() => setIsEditing(true)}
                                className="p-2 hover:bg-slate-700 rounded-lg text-slate-400 hover:text-white transition-colors"
                                title="Edit File"
                            >
                                <Edit2 className="w-4 h-4" />
                            </button>
                        )}

                        <div className="w-px h-6 bg-slate-700 mx-1" />

                        <button
                            onClick={handleCopy}
                            className="p-2 hover:bg-slate-700 rounded-lg text-slate-400 hover:text-white transition-colors"
                        >
                            {copied ? <Check className="w-4 h-4 text-green-500" /> : <Copy className="w-4 h-4" />}
                        </button>
                        <button
                            onClick={onClose}
                            className="p-2 hover:bg-red-500/20 hover:text-red-400 rounded-lg text-slate-400 transition-colors"
                        >
                            <X className="w-5 h-5" />
                        </button>
                    </div>
                </div>

                {/* Content Area */}
                <div className="flex-1 overflow-hidden bg-[#1e1e1e] relative">
                    {loading ? (
                        <div className="flex items-center justify-center h-full text-slate-500">
                            Loading content...
                        </div>
                    ) : isEditing ? (
                        // EDIT MODE: Textarea
                        <textarea
                            value={content}
                            onChange={(e) => setContent(e.target.value)}
                            className="w-full h-full bg-[#1e1e1e] text-slate-300 font-mono p-6 resize-none focus:outline-none text-sm leading-relaxed"
                            spellCheck={false}
                        />
                    ) : (
                        // VIEW MODE: Syntax Highlighter
                        <div className="h-full overflow-auto custom-scrollbar">
                            <SyntaxHighlighter
                                language={file.name.split('.').pop() || 'text'}
                                style={vscDarkPlus}
                                customStyle={{ margin: 0, padding: '1.5rem', background: 'transparent', fontSize: '14px', minHeight: '100%' }}
                                showLineNumbers={true}
                            >
                                {content}
                            </SyntaxHighlighter>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}