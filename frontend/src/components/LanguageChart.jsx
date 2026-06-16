import { useMemo } from 'react';

const PALETTE = [
  ['#4f46e5', '#312e81'], // indigo
  ['#059669', '#064e3b'], // emerald
  ['#0ea5e9', '#155e75'], // sky
  ['#d97706', '#78350f'], // amber
  ['#e11d48', '#881337'], // rose
  ['#0891b2', '#164e63'], // cyan
  ['#2563eb', '#1e3a8a'], // blue
  ['#ea580c', '#7c2d12'], // orange
];

export default function LanguageChart({ languages, languageLines }) {
  const entries = useMemo(() => {
    const data = languageLines && Object.keys(languageLines).length > 0 ? languageLines : languages;
    if (!data) return [];
    return Object.entries(data)
      .sort(([, a], [, b]) => b - a)
      .map(([lang, count], i) => ({ lang, count, color: PALETTE[i % PALETTE.length] }));
  }, [languages, languageLines]);

  const total = entries.reduce((s, e) => s + e.count, 0) || 1;
  const isLines = languageLines && Object.keys(languageLines).length > 0;
  const unit = isLines ? 'lines' : 'files';

  if (entries.length === 0) {
    return <p className="text-sm text-gray-500 text-center py-16">No language data.</p>;
  }

  return (
    <div>
      <h3 className="text-lg font-bold text-gray-200 mb-5">
        Language Usage <span className="text-sm font-normal text-gray-500">(by {unit})</span>
      </h3>

      {/* Horizontal bar */}
      <div className="flex h-5 rounded-2xl overflow-hidden bg-white/5 mb-8 shadow-inner">
        {entries.map(e => (
          <div
            key={e.lang}
            style={{ width: `${(e.count / total) * 100}%`, background: e.color[0] }}
            className="transition-all duration-700"
            title={`${e.lang}: ${e.count.toLocaleString()} ${unit}`}
          />
        ))}
      </div>

      {/* Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3 stagger">
        {entries.map(e => {
          const pct = ((e.count / total) * 100).toFixed(1);
          return (
            <div key={e.lang} className="flex items-center gap-3 rounded-2xl p-3.5 hover:shadow-md transition-all bg-white/5 border border-white/8">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0" style={{ background: e.color[1] }}>
                <span className="w-3.5 h-3.5 rounded-full" style={{ background: e.color[0] }} />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-semibold text-gray-200 truncate">{e.lang}</p>
                <p className="text-xs text-gray-500">{e.count.toLocaleString()} {unit} \u00b7 {pct}%</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
