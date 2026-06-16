import { FiFile, FiSearch } from 'react-icons/fi';
import { useState, useMemo } from 'react';

const LANG_COLORS = {
  Python: 'bg-blue-500/15 text-blue-400',
  JavaScript: 'bg-yellow-500/15 text-yellow-400',
  TypeScript: 'bg-sky-500/15 text-sky-400',
  Java: 'bg-orange-500/15 text-orange-400',
  HTML: 'bg-red-500/15 text-red-400',
  CSS: 'bg-sky-500/15 text-sky-400',
  JSON: 'bg-gray-500/15 text-gray-400',
  Markdown: 'bg-gray-500/15 text-gray-500',
};

export default function ModuleList({ modules }) {
  const [filter, setFilter] = useState('');

  const filtered = useMemo(() => {
    if (!filter) return modules;
    const q = filter.toLowerCase();
    return modules.filter(m => m.name.toLowerCase().includes(q) || m.language.toLowerCase().includes(q));
  }, [modules, filter]);

  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <h3 className="text-lg font-bold text-gray-200">
          Modules <span className="text-sm font-normal text-gray-500 ml-1">({modules.length})</span>
        </h3>
        <div className="relative">
          <FiSearch size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-600" />
          <input
            type="text"
            placeholder="Filter…"
            value={filter}
            onChange={e => setFilter(e.target.value)}
            className="pl-8 pr-3 py-2 rounded-xl bg-white/5 border border-white/10 text-sm text-gray-300 focus:outline-none focus:ring-2 focus:ring-sky-500/30 w-48 shadow-sm"
          />
        </div>
      </div>
      <div className="space-y-1 max-h-[440px] overflow-auto pr-1">
        {filtered.map((m, i) => (
          <div key={i} className="flex items-center justify-between px-4 py-2.5 rounded-xl hover:bg-white/5 transition group">
            <div className="flex items-center gap-3 min-w-0">
              <FiFile size={14} className="text-gray-600 shrink-0" />
              <span className="text-sm text-gray-300 truncate">{m.name}</span>
            </div>
            <div className="flex items-center gap-3 shrink-0">
              <span className={`text-[0.65rem] font-semibold px-2.5 py-0.5 rounded-lg ${LANG_COLORS[m.language] || 'bg-gray-500/15 text-gray-500'}`}>{m.language}</span>
              <span className="text-xs text-gray-500 w-14 text-right font-mono">{m.lines}</span>
            </div>
          </div>
        ))}
        {filtered.length === 0 && <p className="text-sm text-gray-500 text-center py-12">No files match.</p>}
      </div>
    </div>
  );
}
