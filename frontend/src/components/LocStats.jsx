import { FiCode, FiFile, FiLayers } from 'react-icons/fi';
import { useMemo } from 'react';

export default function LocStats({ fileStats, languageLines, totalLines }) {
  const langEntries = useMemo(() =>
    Object.entries(languageLines || {}).sort(([, a], [, b]) => b - a),
    [languageLines]
  );
  const topFiles = useMemo(() =>
    [...fileStats].sort((a, b) => b.lines - a.lines).slice(0, 15),
    [fileStats]
  );
  const maxLines = topFiles.length > 0 ? topFiles[0].lines : 1;

  const summaryCards = [
    { label: 'Total Lines', value: totalLines.toLocaleString(), icon: FiCode, gradient: 'from-indigo-500 to-blue-500', bg: 'from-indigo-500/15 to-blue-500/15' },
    { label: 'Files', value: fileStats.length, icon: FiFile, gradient: 'from-emerald-500 to-teal-500', bg: 'from-emerald-500/15 to-teal-500/15' },
    { label: 'Languages', value: langEntries.length, icon: FiLayers, gradient: 'from-sky-500 to-cyan-500', bg: 'from-sky-500/15 to-cyan-500/15' },
  ];

  return (
    <div>
      <h3 className="text-lg font-bold text-gray-200 mb-5">Lines of Code</h3>

      {/* Summary */}
      <div className="grid grid-cols-3 gap-4 mb-8 stagger">
        {summaryCards.map(({ label, value, icon: Icon, gradient, bg }) => (
          <div key={label} className={`rounded-2xl bg-gradient-to-br ${bg} border border-white/8 p-5 text-center`}>
            <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${gradient} flex items-center justify-center mx-auto mb-3 shadow-lg`}>
              <Icon size={18} className="text-white" />
            </div>
            <p className="text-2xl font-bold text-gray-100">{value}</p>
            <p className="text-xs text-gray-500 mt-1">{label}</p>
          </div>
        ))}
      </div>

      {/* By language */}
      {langEntries.length > 0 && (
        <div className="mb-8">
          <p className="text-sm font-semibold text-gray-300 mb-3">By Language</p>
          <div className="space-y-2.5">
            {langEntries.map(([lang, lines]) => {
              const pct = ((lines / (totalLines || 1)) * 100).toFixed(1);
              return (
                <div key={lang} className="flex items-center gap-3">
                  <span className="text-sm text-gray-300 w-24 truncate font-medium">{lang}</span>
                  <div className="flex-1 h-4 bg-white/5 rounded-full overflow-hidden">
                    <div className="h-full bg-gradient-to-r from-sky-400 to-blue-500 rounded-full transition-all duration-700" style={{ width: `${pct}%` }} />
                  </div>
                  <span className="text-xs text-gray-500 w-24 text-right font-mono">{lines.toLocaleString()} ({pct}%)</span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Top files */}
      {topFiles.length > 0 && (
        <div>
          <p className="text-sm font-semibold text-gray-300 mb-3">Largest Files</p>
          <div className="space-y-1.5 max-h-[280px] overflow-auto pr-1">
            {topFiles.map((f, i) => (
              <div key={i} className="flex items-center gap-3 py-1">
                <span className="text-xs text-gray-600 w-5 text-right font-mono">{i + 1}</span>
                <span className="text-sm text-gray-300 truncate flex-1 min-w-0">{f.path}</span>
                <div className="w-28 h-2.5 bg-white/5 rounded-full overflow-hidden shrink-0">
                  <div className="h-full bg-gradient-to-r from-blue-400 to-indigo-500 rounded-full" style={{ width: `${(f.lines / maxLines) * 100}%` }} />
                </div>
                <span className="text-xs text-gray-500 w-12 text-right font-mono">{f.lines}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
