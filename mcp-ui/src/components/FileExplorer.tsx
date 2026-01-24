import { useState, useEffect } from 'react';
import { FileCode, FileText, RefreshCw, Eye } from 'lucide-react';

interface FileNode {
    name: string;
    path: string;
    size: number;
}

interface FileExplorerProps {
    onFileSelect: (file: FileNode) => void;
    refreshTrigger?: number;
}

export default function FileExplorer({ refreshTrigger, onFileSelect }: FileExplorerProps) {
    const [files, setFiles] = useState<FileNode[]>([]);
    const [loading, setLoading] = useState(false);

    const fetchFiles = async () => {
        setLoading(true);
        try {
            const res = await fetch('http://localhost:8000/files');
            const data = await res.json();
            setFiles(data);
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchFiles();
    }, [refreshTrigger]);

    return (
        <div className="flex flex-col h-full">
            <div className="flex items-center justify-between p-2 mb-2">
                <span className="text-xs font-semibold text-slate-500 uppercase">Workspace</span>
                <button onClick={fetchFiles} className="p-1 hover:bg-slate-800 rounded text-slate-400">
                    <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
                </button>
            </div>

            <div className="flex-1 overflow-y-auto space-y-1 px-2 custom-scrollbar">
                {files.length === 0 ? (
                    <div className="text-center text-slate-600 text-xs mt-4 italic">
                        Workspace is empty
                    </div>
                ) : (
                    files.map((file) => (
                        <button
                            key={file.path}
                            onClick={() => onFileSelect(file)}
                            className="w-full text-left p-2 rounded hover:bg-slate-800 flex items-center gap-2 group transition-colors"
                        >
                            {file.name.endsWith('.py') || file.name.endsWith('.js') || file.name.endsWith('.ts') ? (
                                <FileCode className="w-4 h-4 text-blue-400" />
                            ) : (
                                <FileText className="w-4 h-4 text-slate-400" />
                            )}
                            <div className="flex-1 min-w-0">
                                <p className="text-sm text-slate-300 truncate">{file.name}</p>
                                <p className="text-[10px] text-slate-600 truncate">{file.path}</p>
                            </div>
                            <Eye className="w-3 h-3 opacity-0 group-hover:opacity-100 text-slate-500" />
                        </button>
                    ))
                )}
            </div>
        </div>
    );
}