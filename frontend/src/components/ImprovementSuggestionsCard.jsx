import { FiLoader, FiZap, FiShield, FiLayers, FiSettings, FiCode, FiRefreshCw, FiAlertTriangle, FiCheckCircle, FiChevronDown, FiChevronUp, FiFileText } from 'react-icons/fi';
import { useState } from 'react';

const CATEGORY_META = {
  'architecture':    { icon: FiLayers,        bg: 'bg-indigo-500/15',  text: 'text-indigo-400',  border: 'border-indigo-500/20', label: 'Architecture' },
  'maintainability': { icon: FiCode,          bg: 'bg-sky-500/15',     text: 'text-sky-400',     border: 'border-sky-500/20',    label: 'Maintainability' },
  'error-handling':  { icon: FiAlertTriangle, bg: 'bg-amber-500/15',   text: 'text-amber-400',   border: 'border-amber-500/20',  label: 'Error Handling' },
  'security':        { icon: FiShield,        bg: 'bg-red-500/15',     text: 'text-red-400',     border: 'border-red-500/20',    label: 'Security' },
  'testing':         { icon: FiCheckCircle,   bg: 'bg-emerald-500/15', text: 'text-emerald-400', border: 'border-emerald-500/20',label: 'Testing' },
  'configuration':   { icon: FiSettings,      bg: 'bg-sky-500/15',      text: 'text-sky-400',      border: 'border-sky-500/20', label: 'Configuration' },
  'performance':     { icon: FiZap,           bg: 'bg-orange-500/15',  text: 'text-orange-400',  border: 'border-orange-500/20', label: 'Performance' },
};

const DEFAULT_META = { icon: FiZap, bg: 'bg-gray-500/15', text: 'text-gray-400', border: 'border-gray-500/20', label: 'General' };

function SuggestionCard({ suggestion, index }) {
  const [expanded, setExpanded] = useState(index < 2);
  const meta = CATEGORY_META[suggestion.category] || DEFAULT_META;
  const Icon = meta.icon;

  return (
    <div className={`rounded-2xl border ${meta.border} bg-white/5 overflow-hidden transition-all`}>
      {/* Header — always visible */}
      <button
        onClick={() => setExpanded(e => !e)}
        className="w-full flex items-start gap-3.5 px-5 py-4 text-left hover:bg-white/5 transition"
      >
        <div className={`w-9 h-9 rounded-xl ${meta.bg} flex items-center justify-center shrink-0 mt-0.5`}>
          <Icon size={16} className={meta.text} />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-0.5">
            <span className={`text-[0.6rem] font-bold uppercase tracking-wider ${meta.text}`}>{meta.label}</span>
          </div>
          <p className="text-sm font-semibold text-gray-200">{suggestion.title}</p>
        </div>
        <div className="shrink-0 mt-1 text-gray-500">
          {expanded ? <FiChevronUp size={16} /> : <FiChevronDown size={16} />}
        </div>
      </button>

      {/* Detail — expandable */}
      {expanded && (
        <div className="px-5 pb-5 pt-0 space-y-3.5 border-t border-white/6">
          <div className="pt-3.5">
            <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">Problem</p>
            <p className="text-sm text-gray-300 leading-relaxed">{suggestion.problem}</p>
          </div>
          <div>
            <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">Why It Matters</p>
            <p className="text-sm text-gray-300 leading-relaxed">{suggestion.why_it_matters}</p>
          </div>
          <div>
            <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">Recommendation</p>
            <p className="text-sm text-gray-300 leading-relaxed">{suggestion.recommended_improvement}</p>
          </div>
          {suggestion.affected_files?.length > 0 && (
            <div>
              <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1.5">Affected Files</p>
              <div className="flex flex-wrap gap-1.5">
                {suggestion.affected_files.map((f, i) => (
                  <span key={i} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/5 border border-white/8 text-xs font-mono text-gray-300">
                    <FiFileText size={10} className="text-gray-500" />{f}
                  </span>
                ))}
              </div>
            </div>
          )}
          <div className={`rounded-xl ${meta.bg} px-4 py-3`}>
            <p className="text-xs font-bold uppercase tracking-wider mb-0.5" style={{ opacity: 0.7 }}>Expected Benefit</p>
            <p className={`text-sm font-medium ${meta.text}`}>{suggestion.expected_benefit}</p>
          </div>
        </div>
      )}
    </div>
  );
}

export default function ImprovementSuggestionsCard({ suggestions, loading, onGenerate }) {
  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-3">
          <h3 className="text-lg font-bold text-gray-200">Project Improvement Suggestions</h3>
          {suggestions.length > 0 && !loading && (
            <span className="px-2.5 py-0.5 rounded-lg bg-sky-500/15 text-sky-400 text-xs font-semibold border border-sky-500/20">
              {suggestions.length} found
            </span>
          )}
        </div>
        <button
          onClick={onGenerate}
          disabled={loading}
          className="flex items-center gap-1.5 rounded-xl bg-sky-500/15 border border-sky-500/20 px-3.5 py-2 text-xs font-medium text-sky-400 hover:bg-sky-500/25 transition disabled:opacity-50"
        >
          {loading ? <FiLoader size={12} className="animate-spin" /> : <FiRefreshCw size={12} />}
          {suggestions.length > 0 ? 'Re-analyze' : 'Analyze'}
        </button>
      </div>

      {loading && (
        <div className="flex items-center justify-center py-16">
          <FiLoader size={28} className="text-sky-500 animate-spin" />
        </div>
      )}

      {!loading && suggestions.length === 0 && (
        <div className="text-center py-16">
          <div className="w-14 h-14 rounded-2xl bg-sky-500/15 flex items-center justify-center mx-auto mb-4">
            <FiZap size={22} className="text-sky-400" />
          </div>
          <p className="text-sm text-gray-500">Click <strong>Analyze</strong> to get detailed improvement suggestions for your codebase.</p>
        </div>
      )}

      {!loading && suggestions.length > 0 && (
        <div className="space-y-3">
          {suggestions.map((s, i) => (
            <SuggestionCard key={i} suggestion={s} index={i} />
          ))}
        </div>
      )}
    </div>
  );
}
