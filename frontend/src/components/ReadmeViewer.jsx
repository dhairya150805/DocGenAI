import { FiBookOpen, FiLoader, FiCopy, FiCheck, FiRefreshCw } from 'react-icons/fi';
import { useState } from 'react';

export default function ReadmeViewer({ content, generating, onGenerate }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (!content && !generating) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <div className="w-20 h-20 rounded-3xl bg-gradient-to-br from-sky-500/20 to-blue-500/20 flex items-center justify-center mb-6 animate-float">
          <FiBookOpen size={32} className="text-sky-400" />
        </div>
        <h3 className="text-xl font-bold text-gray-200 mb-2">Generate README</h3>
        <p className="text-sm text-gray-500 mb-8 max-w-sm leading-relaxed">
          Use RAG-powered LLM to generate a comprehensive README for your project.
        </p>
        <button
          onClick={onGenerate}
          className="rounded-2xl px-8 py-3.5 text-sm font-semibold text-white bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 shadow-lg shadow-sky-900/40 hover:-translate-y-0.5 transition-all"
        >
          \u2728 Generate README
        </button>
      </div>
    );
  }

  if (generating) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <FiLoader size={36} className="text-sky-400 animate-spin mb-5" />
        <p className="text-sm text-gray-400 font-medium">Generating README with LLM…</p>
        <p className="text-xs text-gray-600 mt-1">This may take a moment</p>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <h3 className="text-lg font-bold text-gray-200">Generated README</h3>
        <div className="flex gap-2">
          <button onClick={handleCopy} className="flex items-center gap-1.5 rounded-xl bg-white/5 border border-white/10 px-3.5 py-2 text-xs font-medium text-gray-400 hover:bg-white/10 transition shadow-sm">
            {copied ? <FiCheck size={12} className="text-emerald-400" /> : <FiCopy size={12} />}
            {copied ? 'Copied' : 'Copy'}
          </button>
          <button onClick={onGenerate} className="flex items-center gap-1.5 rounded-xl bg-sky-500/15 border border-sky-500/20 px-3.5 py-2 text-xs font-medium text-sky-400 hover:bg-sky-500/25 transition">
            <FiRefreshCw size={12} /> Regenerate
          </button>
        </div>
      </div>
      <div className="markdown-body bg-white/3 rounded-2xl border border-white/6 p-6 text-sm text-gray-300 whitespace-pre-wrap leading-relaxed overflow-auto max-h-[600px]">
        {content}
      </div>
    </div>
  );
}
