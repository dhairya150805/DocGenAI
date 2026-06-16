import { useState } from 'react';
import MermaidRenderer from './MermaidRenderer';

function DiagramCard({ title, subtitle, code, gradient, badge }) {
  const [showCode, setShowCode] = useState(false);
  const [expanded, setExpanded] = useState(false);

  const copyCode = () => {
    navigator.clipboard.writeText('```mermaid\n' + code + '\n```');
  };

  const nodeCount = (code.match(/\w+[\[({"]/g) || []).length;
  const arrowCount = (code.match(/-->/g) || []).length;

  if (expanded) {
    return (
      <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6"
           onClick={() => setExpanded(false)}>
        <div className="bg-gray-900 rounded-3xl shadow-2xl w-full max-w-7xl max-h-[95vh] flex flex-col overflow-hidden"
             onClick={e => e.stopPropagation()}>
          <div className={`bg-gradient-to-r ${gradient} px-6 py-4 flex items-center justify-between shrink-0`}>
            <div>
              <h3 className="text-white font-bold text-lg">{title}</h3>
              <p className="text-white/70 text-xs mt-0.5">{subtitle}</p>
            </div>
            <div className="flex items-center gap-2">
              <button onClick={() => setShowCode(s => !s)}
                className="px-3 py-1.5 rounded-lg bg-white/20 text-white text-xs font-medium hover:bg-white/30 transition">
                {showCode ? 'Diagram' : 'Code'}
              </button>
              <button onClick={copyCode}
                className="px-3 py-1.5 rounded-lg bg-white/20 text-white text-xs font-medium hover:bg-white/30 transition">
                Copy
              </button>
              <button onClick={() => setExpanded(false)}
                className="px-3 py-1.5 rounded-lg bg-white/20 text-white text-xs font-medium hover:bg-white/30 transition">
                ✕ Close
              </button>
            </div>
          </div>
          <div className="flex-1 overflow-auto p-6">
            {showCode ? (
              <pre className="text-xs bg-white/3 rounded-xl p-4 overflow-auto border border-white/6 text-gray-300 whitespace-pre-wrap">{code}</pre>
            ) : (
              <MermaidRenderer code={code} id={`${title}-fs`} />
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="glass-strong rounded-2xl overflow-hidden">
      <div className={`bg-gradient-to-r ${gradient} px-6 py-4 flex items-center justify-between`}>
        <div className="flex items-center gap-3">
          <div>
            <h3 className="text-white font-bold text-lg">{title}</h3>
            <p className="text-white/70 text-xs mt-0.5">{subtitle}</p>
          </div>
          {badge && (
            <span className="ml-2 px-2 py-0.5 rounded-full bg-white/20 text-white/90 text-[10px] font-semibold tracking-wide uppercase">
              {badge}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-white/50 text-[10px] mr-2">{nodeCount} nodes · {arrowCount} flows</span>
          <button onClick={() => setShowCode(s => !s)}
            className="px-3 py-1.5 rounded-lg bg-white/20 text-white text-xs font-medium hover:bg-white/30 transition">
            {showCode ? 'Diagram' : 'Code'}
          </button>
          <button onClick={copyCode}
            className="px-3 py-1.5 rounded-lg bg-white/20 text-white text-xs font-medium hover:bg-white/30 transition">
            Copy
          </button>
          <button onClick={() => setExpanded(true)}
            className="px-3 py-1.5 rounded-lg bg-white/20 text-white text-xs font-medium hover:bg-white/30 transition"
            title="Fullscreen">
            ⛶
          </button>
        </div>
      </div>
      <div className="p-5">
        {showCode ? (
          <pre className="text-xs bg-white/3 rounded-xl p-4 overflow-auto max-h-96 border border-white/6 text-gray-300 whitespace-pre-wrap">{code}</pre>
        ) : (
          <MermaidRenderer code={code} id={title} />
        )}
      </div>
    </div>
  );
}

export default function StructurePanel({ onGenerate, generating, data }) {
  const hasData = data && data.structure_diagram;

  if (!hasData) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-amber-500/20 to-orange-500/20 flex items-center justify-center mb-5">
          <svg className="w-8 h-8 text-amber-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
              d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
          </svg>
        </div>
        <h3 className="text-lg font-bold text-gray-200 mb-2">Structure Diagram</h3>
        <p className="text-sm text-gray-500 mb-2 max-w-md">
          Generate a project structure diagram showing folder hierarchy and file organization.
        </p>
        <p className="text-xs text-gray-600 mb-6 max-w-sm">
          Includes directory layout, key files, their roles, and import dependencies.
        </p>
        <button
          onClick={onGenerate}
          disabled={generating}
          className={`px-7 py-3 rounded-2xl text-sm font-semibold text-white transition-all ${
            generating
              ? 'bg-gray-700 cursor-not-allowed'
              : 'bg-gradient-to-r from-amber-500 to-orange-600 hover:from-amber-600 hover:to-orange-700 shadow-lg shadow-amber-900/50 hover:-translate-y-0.5'
          }`}
        >
          {generating ? (
            <span className="flex items-center gap-2">
              <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Analyzing project structure…
            </span>
          ) : (
            'Generate Structure Diagram'
          )}
        </button>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-bold text-gray-200">Structure Diagram</h3>
          <p className="text-xs text-gray-500 mt-0.5">AI-generated from project file analysis · Click ⛶ to expand</p>
        </div>
        <button
          onClick={onGenerate}
          disabled={generating}
          className={`px-5 py-2 rounded-xl text-xs font-semibold text-white transition-all ${
            generating
              ? 'bg-gray-700 cursor-not-allowed'
              : 'bg-gradient-to-r from-amber-500 to-orange-600 hover:from-amber-600 hover:to-orange-700 shadow-md shadow-amber-900/40'
          }`}
        >
          {generating ? 'Regenerating…' : 'Regenerate'}
        </button>
      </div>
      <DiagramCard
        title="Project Structure"
        subtitle="Hierarchical view of folders, key files, and their roles"
        code={data.structure_diagram}
        gradient="from-amber-500 to-orange-500"
        badge="Structure"
      />
    </div>
  );
}
