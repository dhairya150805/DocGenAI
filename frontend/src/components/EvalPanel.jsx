import { useState } from 'react';
import { evaluateText } from '../api';

const METRICS = [
  { key: 'bleu',   label: 'BLEU',    color: 'from-blue-500 to-cyan-500',    bg: 'bg-blue-500/15',   text: 'text-blue-400',   border: 'border-blue-500/20' },
  { key: 'rouge1', label: 'ROUGE-1',  color: 'from-emerald-500 to-green-500', bg: 'bg-emerald-500/15', text: 'text-emerald-400', border: 'border-emerald-500/20' },
  { key: 'rouge2', label: 'ROUGE-2',  color: 'from-teal-500 to-emerald-500',  bg: 'bg-teal-500/15',   text: 'text-teal-400',   border: 'border-teal-500/20' },
  { key: 'rougeL', label: 'ROUGE-L',  color: 'from-sky-500 to-cyan-500', bg: 'bg-sky-500/15', text: 'text-sky-400', border: 'border-sky-500/20' },
];

function scoreColor(val) {
  if (val >= 0.7) return 'text-emerald-400';
  if (val >= 0.4) return 'text-amber-400';
  return 'text-red-400';
}

function barColor(val) {
  if (val >= 0.7) return 'from-emerald-400 to-emerald-500';
  if (val >= 0.4) return 'from-amber-400 to-amber-500';
  return 'from-red-400 to-red-500';
}

function ScoreCard({ metric, value }) {
  const pct = Math.round(value * 100);
  return (
    <div className={`rounded-2xl border ${metric.border} ${metric.bg} p-5 transition-all hover:shadow-md`}>
      <div className="flex items-center justify-between mb-3">
        <span className={`text-xs font-bold uppercase tracking-wider ${metric.text}`}>{metric.label}</span>
        <span className={`text-2xl font-bold ${scoreColor(value)}`}>{pct}%</span>
      </div>
      <div className="h-2 bg-white/10 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full bg-gradient-to-r ${barColor(value)} transition-all duration-700`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <p className="text-[0.65rem] text-gray-500 mt-2">
        {value >= 0.7 ? 'Strong match' : value >= 0.4 ? 'Moderate match' : 'Low match'}
      </p>
    </div>
  );
}

export default function EvalPanel({ readmeContent, addToast }) {
  const [referenceText, setReferenceText] = useState('');
  const [scores, setScores] = useState(null);
  const [evaluating, setEvaluating] = useState(false);

  const handleEvaluate = async () => {
    const gen = (readmeContent || '').trim();
    const ref = referenceText.trim();
    if (!gen) {
      addToast('error', 'Generate a README first before evaluating.');
      return;
    }
    if (!ref) {
      addToast('error', 'Please provide reference text to compare against.');
      return;
    }
    setEvaluating(true);
    try {
      const r = await evaluateText(gen, ref);
      setScores(r.evaluation);
      addToast('success', 'Evaluation complete.');
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'Evaluation failed');
    } finally {
      setEvaluating(false);
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <div>
          <h3 className="text-lg font-bold text-gray-200">Text Evaluation</h3>
          <p className="text-xs text-gray-500 mt-0.5">Compare generated README against a reference using BLEU & ROUGE</p>
        </div>
      </div>

      {/* Reference input */}
      <div className="mb-5">
        <label className="block text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
          Reference Text
        </label>
        <textarea
          value={referenceText}
          onChange={e => setReferenceText(e.target.value)}
          placeholder="Paste your ideal / expected README content here..."
          rows={6}
          className="w-full rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-gray-200 placeholder:text-gray-600 focus:outline-none focus:ring-2 focus:ring-sky-500/30 resize-y"
        />
        <p className="text-[0.65rem] text-gray-500 mt-1">
          {readmeContent ? 'Generated README will be used as the candidate text.' : 'Generate a README first, then evaluate.'}
        </p>
      </div>

      <button
        onClick={handleEvaluate}
        disabled={evaluating || !readmeContent}
        className={`px-6 py-2.5 rounded-2xl text-sm font-semibold text-white transition-all mb-6 ${
          evaluating || !readmeContent
            ? 'bg-gray-700 cursor-not-allowed'
            : 'bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 shadow-lg shadow-sky-900/40 hover:-translate-y-0.5'
        }`}
      >
        {evaluating ? (
          <span className="flex items-center gap-2">
            <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            Evaluating...
          </span>
        ) : 'Evaluate'}
      </button>

      {/* Score cards */}
      {scores && (
        <div className="animate-fadeUp">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            {METRICS.map(m => (
              <ScoreCard key={m.key} metric={m} value={scores[m.key] ?? 0} />
            ))}
          </div>

          {/* Explanations */}
          <div className="glass rounded-2xl p-6 space-y-5">
            <h4 className="text-sm font-bold text-gray-300 uppercase tracking-wider">Understanding the Metrics</h4>

            <div className="flex gap-3">
              <div className="w-8 h-8 rounded-lg bg-blue-500/20 flex items-center justify-center shrink-0 mt-0.5">
                <span className="text-blue-400 font-bold text-xs">B</span>
              </div>
              <div>
                <p className="text-sm font-semibold text-gray-200">BLEU Score</p>
                <p className="text-xs text-gray-400 leading-relaxed">
                  Measures how closely the generated text matches the reference word-by-word.
                  Higher score means more exact n-gram matching between the two texts.
                </p>
              </div>
            </div>

            <div className="flex gap-3">
              <div className="w-8 h-8 rounded-lg bg-emerald-500/20 flex items-center justify-center shrink-0 mt-0.5">
                <span className="text-emerald-400 font-bold text-xs">R</span>
              </div>
              <div>
                <p className="text-sm font-semibold text-gray-200">ROUGE Scores</p>
                <p className="text-xs text-gray-400 leading-relaxed">
                  Measures how much important content from the reference is captured in the generated text.
                  More flexible than BLEU as it focuses on recall of key information.
                </p>
                <ul className="mt-2 space-y-1 text-xs text-gray-400">
                  <li><span className="font-medium text-gray-300">ROUGE-1</span> &mdash; checks individual word overlap</li>
                  <li><span className="font-medium text-gray-300">ROUGE-2</span> &mdash; checks two-word phrase overlap</li>
                  <li><span className="font-medium text-gray-300">ROUGE-L</span> &mdash; checks longest matching sequence of words</li>
                </ul>
              </div>
            </div>

            <div className="rounded-xl bg-sky-500/10 border border-sky-500/20 px-4 py-3">
              <p className="text-xs text-sky-400 leading-relaxed">
                <span className="font-semibold">Tip:</span> Scores above 70% indicate strong similarity.
                40-70% is moderate. Below 40% suggests significant differences between texts.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
