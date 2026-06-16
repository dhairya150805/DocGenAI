import { FiCpu, FiPackage, FiTool, FiLoader, FiCopy, FiCheck, FiRefreshCw } from 'react-icons/fi';
import { useState } from 'react';

const SECTIONS = [
  { key: 'frameworks', label: 'Frameworks', icon: FiCpu, gradient: 'from-indigo-500 to-blue-500', bg: 'bg-indigo-500/15', text: 'text-indigo-400', chip: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/20' },
  { key: 'libraries', label: 'Libraries', icon: FiPackage, gradient: 'from-emerald-500 to-teal-500', bg: 'bg-emerald-500/15', text: 'text-emerald-400', chip: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/20' },
  { key: 'ai_ml', label: 'AI / ML', icon: FiCpu, gradient: 'from-sky-500 to-cyan-500', bg: 'bg-sky-500/15', text: 'text-sky-400', chip: 'bg-sky-500/15 text-sky-300 border-sky-500/20' },
  { key: 'tools', label: 'Dev Tools', icon: FiTool, gradient: 'from-amber-500 to-orange-500', bg: 'bg-amber-500/15', text: 'text-amber-400', chip: 'bg-amber-500/15 text-amber-300 border-amber-500/20' },
];

export default function TechStack({ techStack, generatedContent, generating, onGenerate }) {
  const [copied, setCopied] = useState(false);
  const handleCopy = () => { navigator.clipboard.writeText(generatedContent); setCopied(true); setTimeout(() => setCopied(false), 2000); };

  const languages = techStack?.languages || [];
  const hasData = SECTIONS.some(s => (techStack?.[s.key] || []).length > 0) || languages.length > 0;

  return (
    <div>
      <h3 className="text-lg font-bold text-gray-200 mb-5">Tech Stack</h3>

      {languages.length > 0 && (
        <div className="mb-6">
          <p className="text-sm font-semibold text-gray-400 mb-2.5">Languages</p>
          <div className="flex flex-wrap gap-2">
            {languages.map(l => (
              <span key={l} className="px-3.5 py-1.5 rounded-xl bg-blue-500/15 text-blue-300 text-xs font-semibold border border-blue-500/20">{l}</span>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6 stagger">
        {SECTIONS.map(({ key, label, icon: Icon, bg, text, chip }) => {
          const items = techStack?.[key] || [];
          if (items.length === 0) return null;
          return (
            <div key={key} className="rounded-2xl bg-white/5 border border-white/8 p-5">
              <div className="flex items-center gap-2.5 mb-3">
                <div className={`w-8 h-8 rounded-xl ${bg} flex items-center justify-center`}>
                  <Icon size={15} className={text} />
                </div>
                <p className="text-sm font-bold text-gray-300">{label}</p>
                <span className="text-xs text-gray-500 ml-auto font-mono">{items.length}</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {items.map(item => (
                  <span key={item} className={`px-3 py-1 rounded-xl text-xs font-medium border ${chip}`}>{item}</span>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {!hasData && !generatedContent && !generating && (
        <p className="text-sm text-gray-500 text-center py-6">No tech stack detected.</p>
      )}

      <div className="border-t border-white/8 pt-6">
        <div className="flex items-center justify-between mb-4">
          <p className="text-sm font-bold text-gray-300">AI-Generated Documentation</p>
          <div className="flex gap-2">
            {generatedContent && (
              <button onClick={handleCopy} className="flex items-center gap-1.5 rounded-xl bg-white/5 border border-white/10 px-3.5 py-2 text-xs font-medium text-gray-400 hover:bg-white/10 transition shadow-sm">
                {copied ? <FiCheck size={12} className="text-emerald-500" /> : <FiCopy size={12} />}
                {copied ? 'Copied' : 'Copy'}
              </button>
            )}
            <button onClick={onGenerate} disabled={generating} className="flex items-center gap-1.5 rounded-xl bg-sky-500/15 border border-sky-500/20 px-3.5 py-2 text-xs font-medium text-sky-400 hover:bg-sky-500/25 transition disabled:opacity-50">
              {generating ? <FiLoader size={12} className="animate-spin" /> : <FiRefreshCw size={12} />}
              {generatedContent ? 'Regenerate' : 'Generate with AI'}
            </button>
          </div>
        </div>
        {generating && (
          <div className="flex items-center justify-center py-10">
            <FiLoader size={28} className="text-sky-500 animate-spin" />
          </div>
        )}
        {generatedContent && !generating && (
          <div className="markdown-body bg-white/3 rounded-2xl border border-white/6 p-5 text-sm text-gray-300 whitespace-pre-wrap leading-relaxed overflow-auto max-h-[400px]">
            {generatedContent}
          </div>
        )}
      </div>
    </div>
  );
}
