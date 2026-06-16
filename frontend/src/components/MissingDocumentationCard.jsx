import { FiFileText, FiBox, FiFolder, FiLoader, FiRefreshCw, FiAlertTriangle, FiChevronDown, FiChevronUp, FiInfo } from 'react-icons/fi';
import { useState } from 'react';

const SECTIONS = [
  {
    key: 'functions',
    label: 'Functions Missing Docstrings',
    icon: FiFileText,
    bg: 'bg-amber-500/15',
    text: 'text-amber-400',
    border: 'border-amber-500/20',
  },
  {
    key: 'classes',
    label: 'Classes Missing Docstrings',
    icon: FiBox,
    bg: 'bg-rose-500/15',
    text: 'text-rose-400',
    border: 'border-rose-500/20',
  },
  {
    key: 'modules',
    label: 'Modules Missing Documentation',
    icon: FiFolder,
    bg: 'bg-sky-500/15',
    text: 'text-sky-400',
    border: 'border-sky-500/20',
  },
];

function DocItem({ item, sectionMeta }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-xl border border-white/8 bg-white/5 overflow-hidden">
      <button
        onClick={() => setExpanded(e => !e)}
        className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-white/5 transition"
      >
        <span
          className="w-2 h-2 rounded-full shrink-0"
          style={{ backgroundColor: sectionMeta.text.includes('amber') ? '#f59e0b' : sectionMeta.text.includes('rose') ? '#f43f5e' : '#8b5cf6' }}
        />
        <div className="flex-1 min-w-0">
          <code className="text-xs font-semibold text-gray-200 font-mono">{item.name}</code>
          <span className="text-xs text-gray-500 ml-2">{item.file}</span>
        </div>
        <div className="shrink-0 text-gray-500">
          {expanded ? <FiChevronUp size={14} /> : <FiChevronDown size={14} />}
        </div>
      </button>

      {expanded && (
        <div className="px-4 pb-4 pt-0 space-y-2.5 border-t border-white/6">
          <div className="pt-2.5">
            <p className="text-[0.65rem] font-bold text-gray-500 uppercase tracking-wider mb-0.5">What's Missing</p>
            <p className="text-xs text-gray-300 leading-relaxed">{item.missing}</p>
          </div>
          <div>
            <p className="text-[0.65rem] font-bold text-gray-500 uppercase tracking-wider mb-0.5">Why It Matters</p>
            <p className="text-xs text-gray-300 leading-relaxed">{item.why_it_matters}</p>
          </div>
          <div className={`rounded-lg ${sectionMeta.bg} px-3 py-2.5`}>
            <p className="text-[0.65rem] font-bold uppercase tracking-wider mb-0.5" style={{ opacity: 0.7 }}>Recommended Documentation</p>
            <p className={`text-xs font-medium ${sectionMeta.text} leading-relaxed`}>{item.recommended_documentation}</p>
          </div>
        </div>
      )}
    </div>
  );
}

export default function MissingDocumentationCard({ missingDocs, loading, onGenerate }) {
  const [sectionCollapsed, setSectionCollapsed] = useState({});

  const toggleSection = (key) => {
    setSectionCollapsed(prev => ({ ...prev, [key]: !prev[key] }));
  };

  const totalMissing = Object.values(missingDocs || {}).reduce((sum, arr) => sum + (arr?.length || 0), 0);

  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-3">
          <h3 className="text-lg font-bold text-gray-200">Missing Documentation</h3>
          {totalMissing > 0 && !loading && (
            <span className="px-2.5 py-0.5 rounded-lg bg-amber-500/15 text-amber-400 text-xs font-semibold border border-amber-500/20">
              {totalMissing} items
            </span>
          )}
        </div>
        <button
          onClick={onGenerate}
          disabled={loading}
          className="flex items-center gap-1.5 rounded-xl bg-sky-500/15 border border-sky-500/20 px-3.5 py-2 text-xs font-medium text-sky-400 hover:bg-sky-500/25 transition disabled:opacity-50"
        >
          {loading ? <FiLoader size={12} className="animate-spin" /> : <FiRefreshCw size={12} />}
          {totalMissing > 0 ? 'Re-scan' : 'Scan'}
        </button>
      </div>

      {loading && (
        <div className="flex items-center justify-center py-16">
          <FiLoader size={28} className="text-sky-500 animate-spin" />
        </div>
      )}

      {!loading && totalMissing === 0 && !missingDocs && (
        <div className="text-center py-16">
          <div className="w-14 h-14 rounded-2xl bg-sky-500/15 flex items-center justify-center mx-auto mb-4">
            <FiAlertTriangle size={22} className="text-sky-400" />
          </div>
          <p className="text-sm text-gray-500">Click <strong>Scan</strong> to detect missing documentation in your codebase.</p>
        </div>
      )}

      {!loading && totalMissing === 0 && missingDocs && (
        <div className="text-center py-16">
          <div className="w-14 h-14 rounded-2xl bg-emerald-500/15 flex items-center justify-center mx-auto mb-4">
            <FiFileText size={22} className="text-emerald-400" />
          </div>
          <p className="text-sm text-emerald-400 font-medium">All core code is documented! No missing documentation found.</p>
        </div>
      )}

      {!loading && totalMissing > 0 && (
        <div className="space-y-5">
          {SECTIONS.map((sec) => {
            const items = missingDocs?.[sec.key] || [];
            if (items.length === 0) return null;
            const Icon = sec.icon;
            const isCollapsed = sectionCollapsed[sec.key] ?? false;
            const displayItems = isCollapsed ? items.slice(0, 3) : items;

            return (
              <div key={sec.key} className={`rounded-2xl bg-white/5 border ${sec.border} p-5`}>
                <div className="flex items-center gap-2.5 mb-4">
                  <div className={`w-8 h-8 rounded-xl ${sec.bg} flex items-center justify-center`}>
                    <Icon size={15} className={sec.text} />
                  </div>
                  <p className="text-sm font-bold text-gray-300">{sec.label}</p>
                  <span className="text-xs text-gray-500 ml-auto font-mono">{items.length}</span>
                </div>
                <div className="space-y-2">
                  {displayItems.map((item, i) => (
                    <DocItem key={i} item={item} sectionMeta={sec} />
                  ))}
                </div>
                {items.length > 3 && (
                  <button
                    onClick={() => toggleSection(sec.key)}
                    className="mt-3 text-xs text-indigo-500 hover:text-indigo-700 font-medium transition"
                  >
                    {isCollapsed ? `Show all ${items.length} items` : 'Show fewer'}
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
