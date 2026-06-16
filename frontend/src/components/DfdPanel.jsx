import { useState } from 'react';
import MermaidRenderer from './MermaidRenderer';

/* ── DFD Card with expand / fullscreen ────────────────────────────────── */

function DfdCard({ title, subtitle, code, level }) {
  const [showCode, setShowCode] = useState(false);
  const [expanded, setExpanded] = useState(false);

  const levelColors = {
    0: 'from-blue-500 to-cyan-500',
    1: 'from-sky-500 to-blue-600',
    2: 'from-cyan-500 to-teal-500',
  };

  const levelBadges = {
    0: 'High-Level',
    1: 'Decomposed',
    2: 'Detailed',
  };

  const copyCode = () => {
    navigator.clipboard.writeText('```mermaid\n' + code + '\n```');
  };

  // Count approximate complexity
  const nodeCount = (code.match(/\w+[\[({"]/g) || []).length;
  const arrowCount = (code.match(/-->/g) || []).length;

  // Fullscreen overlay
  if (expanded) {
    return (
      <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-6"
           onClick={() => setExpanded(false)}>
        <div className="bg-gray-900 rounded-3xl shadow-2xl w-full max-w-7xl max-h-[95vh] flex flex-col overflow-hidden"
             onClick={e => e.stopPropagation()}>
          <div className={`bg-gradient-to-r ${levelColors[level] || levelColors[0]} px-6 py-4 flex items-center justify-between shrink-0`}>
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
              <MermaidRenderer code={code} id={`dfd-level-${level}-fs`} />
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="glass-strong rounded-2xl overflow-hidden">
      <div className={`bg-gradient-to-r ${levelColors[level] || levelColors[0]} px-6 py-4 flex items-center justify-between`}>
        <div className="flex items-center gap-3">
          <div>
            <h3 className="text-white font-bold text-lg">{title}</h3>
            <p className="text-white/70 text-xs mt-0.5">{subtitle}</p>
          </div>
          <span className="ml-2 px-2 py-0.5 rounded-full bg-white/20 text-white/90 text-[10px] font-semibold tracking-wide uppercase">
            {levelBadges[level]}
          </span>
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
          <MermaidRenderer code={code} id={`dfd-level-${level}`} />
        )}
      </div>
    </div>
  );
}

/* ── Main DfdPanel ────────────────────────────────────────────────────── */

export default function DfdPanel({ onGenerate, generating, dfdData }) {
  const hasData = dfdData && (dfdData.dfd_level_0 || dfdData.dfd_level_1 || dfdData.dfd_level_2);

  if (!hasData) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-sky-500/20 to-cyan-500/20 flex items-center justify-center mb-5">
          <svg className="w-8 h-8 text-sky-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
              d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2" />
          </svg>
        </div>
        <h3 className="text-lg font-bold text-gray-200 mb-2">Data Flow Diagrams</h3>
        <p className="text-sm text-gray-500 mb-2 max-w-md">
          Generate detailed Level 0, Level 1, and Level 2 DFDs from deep codebase analysis.
        </p>
        <p className="text-xs text-gray-600 mb-6 max-w-sm">
          Diagrams include real modules, data stores, API endpoints, and processing pipelines.
        </p>
        <button
          onClick={onGenerate}
          disabled={generating}
          className={`px-7 py-3 rounded-2xl text-sm font-semibold text-white transition-all ${
            generating
              ? 'bg-gray-700 cursor-not-allowed'
              : 'bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 shadow-lg shadow-sky-900/40 hover:-translate-y-0.5'
          }`}
        >
          {generating ? (
            <span className="flex items-center gap-2">
              <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Analyzing repository &amp; generating DFDs…
            </span>
          ) : (
            'Generate DFDs'
          )}
        </button>
      </div>
    );
  }

  const levels = [
    { key: 'dfd_level_0', level: 0, title: 'Level 0 — Context Diagram', subtitle: 'System boundary with external entities and high-level data exchanges' },
    { key: 'dfd_level_1', level: 1, title: 'Level 1 — Major Processes', subtitle: 'Subsystem decomposition showing all major processing stages' },
    { key: 'dfd_level_2', level: 2, title: 'Level 2 — Detailed Decomposition', subtitle: 'Deep internal process flow with sub-steps, data stores, and transformations' },
  ];

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-bold text-gray-200">Data Flow Diagrams</h3>
          <p className="text-xs text-gray-500 mt-0.5">AI-generated from deep codebase analysis · Click ⛶ to expand</p>
        </div>
        <button
          onClick={onGenerate}
          disabled={generating}
          className={`px-5 py-2 rounded-xl text-xs font-semibold text-white transition-all ${
            generating
              ? 'bg-gray-700 cursor-not-allowed'
              : 'bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 shadow-md shadow-sky-900/30'
          }`}
        >
          {generating ? 'Regenerating…' : 'Regenerate'}
        </button>
      </div>
      <div className="flex flex-col gap-6">
        {levels.map(({ key, level, title, subtitle }) =>
          dfdData[key] ? (
            <DfdCard key={key} title={title} subtitle={subtitle} code={dfdData[key]} level={level} />
          ) : null
        )}
      </div>
    </div>
  );
}
