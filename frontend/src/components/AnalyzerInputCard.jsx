import { useState, useRef } from 'react';
import { FiGithub, FiUpload, FiFolder, FiLoader, FiArrowRight, FiX, FiSettings, FiChevronDown } from 'react-icons/fi';

const PROVIDERS = [
  { key: 'ollama', label: 'Ollama' },
  { key: 'groq', label: 'Groq' },
  { key: 'gemini', label: 'Gemini' },
];

export default function AnalyzerInputCard({ onProcess, processing, processError, hasResults }) {
  const [mode, setMode] = useState('github');
  const [githubUrl, setGithubUrl] = useState('');
  const [localPath, setLocalPath] = useState('');
  const [zipFile, setZipFile] = useState(null);
  const [showSettings, setShowSettings] = useState(false);
  const [provider, setProvider] = useState('ollama');
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434');
  const [ollamaModel, setOllamaModel] = useState('llama3.1');
  const [groqModel, setGroqModel] = useState('llama-3.3-70b-versatile');
  const [geminiModel, setGeminiModel] = useState('gemini-2.5-flash');
  const fileRef = useRef(null);

  const isValid = () => {
    if (mode === 'github') return /^https?:\/\/github\.com\/[\w.\-]+\/[\w.\-]+(\/.*)?$/i.test(githubUrl.trim());
    if (mode === 'local') return localPath.trim().length > 0;
    if (mode === 'zip') return zipFile !== null;
    return false;
  };

  const getLlmParams = () => ({
    llm_provider: provider,
    ollama_url: ollamaUrl,
    ollama_model: ollamaModel,
    groq_model: groqModel,
    gemini_model: geminiModel,
    doc_level: 'Developer',
  });

  const handleSubmit = () => {
    if (!isValid() || processing) return;
    onProcess({
      inputMethod: mode,
      githubUrl,
      localPath,
      zipFile,
      llmParams: getLlmParams(),
    });
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleSubmit();
  };

  const modes = [
    { key: 'github', icon: FiGithub, label: 'GitHub' },
    { key: 'zip', icon: FiUpload, label: 'Upload' },
    { key: 'local', icon: FiFolder, label: 'Local' },
  ];

  return (
    <div className={`max-w-3xl mx-auto px-4 relative z-10 ${hasResults ? 'mb-8 mt-6' : '-mt-8 mb-16'}`}>
      <div className="glass-strong rounded-3xl shadow-xl shadow-sky-100/30 p-2 animate-fadeUp animate-pulse-glow">
        <div className="flex items-center gap-2">
          {/* Mode pills */}
          <div className="flex items-center gap-1 pl-2">
            {modes.map(({ key, icon: Icon, label }) => (
              <button
                key={key}
                onClick={() => setMode(key)}
                className={`flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-medium transition-all ${
                  mode === key
                    ? 'bg-sky-500/15 text-sky-400 shadow-sm'
                    : 'text-gray-500 hover:text-gray-300 hover:bg-white/5'
                }`}
              >
                <Icon size={14} />
                <span className="hidden sm:inline">{label}</span>
              </button>
            ))}
          </div>

          {/* Input area */}
          <div className="flex-1 relative">
            {mode === 'github' && (
              <input
                type="text"
                placeholder="https://github.com/user/repo"
                value={githubUrl}
                onChange={e => setGithubUrl(e.target.value)}
                onKeyDown={handleKeyDown}
                className="w-full bg-transparent px-4 py-3 text-sm text-gray-200 placeholder:text-gray-600 focus:outline-none"
              />
            )}
            {mode === 'local' && (
              <input
                type="text"
                placeholder="/path/to/your/project"
                value={localPath}
                onChange={e => setLocalPath(e.target.value)}
                onKeyDown={handleKeyDown}
                className="w-full bg-transparent px-4 py-3 text-sm text-gray-200 placeholder:text-gray-600 focus:outline-none"
              />
            )}
            {mode === 'zip' && (
              <div className="flex items-center px-4 py-2.5 gap-2">
                {zipFile ? (
                  <div className="flex items-center gap-2 text-sm text-gray-300">
                    <FiUpload size={14} className="text-sky-500" />
                    <span className="truncate max-w-[200px]">{zipFile.name}</span>
                    <button onClick={() => setZipFile(null)} className="text-gray-500 hover:text-red-400">
                      <FiX size={14} />
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => fileRef.current?.click()}
                    className="text-sm text-gray-500 hover:text-sky-400 transition"
                  >
                    Choose .zip file...
                  </button>
                )}
                <input
                  ref={fileRef}
                  type="file"
                  accept=".zip"
                  className="hidden"
                  onChange={e => setZipFile(e.target.files?.[0] || null)}
                />
              </div>
            )}
          </div>

          {/* Settings toggle */}
          <button
            onClick={() => setShowSettings(s => !s)}
            className={`flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-medium transition-all ${
              showSettings ? 'bg-sky-500/15 text-sky-400' : 'text-gray-500 hover:text-gray-300 hover:bg-white/5'
            }`}
            title="LLM Settings"
          >
            <FiSettings size={14} />
            <span className="hidden sm:inline text-[0.65rem] uppercase tracking-wider">{provider}</span>
            <FiChevronDown size={12} className={`transition-transform ${showSettings ? 'rotate-180' : ''}`} />
          </button>

          {/* Analyze button */}
          <button
            onClick={handleSubmit}
            disabled={!isValid() || processing}
            className={`flex items-center gap-2 px-6 py-2.5 rounded-2xl text-sm font-semibold text-white transition-all mr-1 ${
              !isValid() || processing
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : 'bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700 shadow-lg shadow-sky-900/40 hover:-translate-y-0.5'
            }`}
          >
            {processing ? (
              <>
                <FiLoader size={14} className="animate-spin" />
                Analyzing...
              </>
            ) : (
              <>
                <span>{"\u2728"}</span>
                Analyze
                <FiArrowRight size={14} />
              </>
            )}
          </button>
        </div>

        {/* Settings panel */}
        {showSettings && (
          <div className="mt-2 mx-1 mb-1 p-4 rounded-2xl bg-white/3 border border-white/6 animate-fadeUp">
            <div className="flex items-center gap-4 mb-4">
              <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider w-16 shrink-0">Provider</span>
              <div className="flex gap-1.5">
                {PROVIDERS.map(p => (
                  <button
                    key={p.key}
                    onClick={() => setProvider(p.key)}
                    className={`px-4 py-1.5 rounded-xl text-xs font-semibold transition-all ${
                      provider === p.key
                        ? 'bg-sky-500/15 text-sky-400 shadow-sm border border-sky-500/20'
                        : 'text-gray-500 hover:text-gray-300 hover:bg-white/5'
                    }`}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>
            <div className="flex items-center gap-4">
              <span className="text-xs font-semibold text-gray-500 uppercase tracking-wider w-16 shrink-0">Model</span>
              <div className="flex-1 flex gap-3">
                {provider === 'ollama' && (
                  <>
                    <input type="text" value={ollamaModel} onChange={e => setOllamaModel(e.target.value)} placeholder="llama3.1"
                      className="flex-1 px-3 py-2 rounded-xl bg-white/5 border border-white/10 text-sm text-gray-200 focus:outline-none focus:ring-2 focus:ring-sky-500/30 shadow-sm" />
                    <input type="text" value={ollamaUrl} onChange={e => setOllamaUrl(e.target.value)} placeholder="http://localhost:11434"
                      className="w-52 px-3 py-2 rounded-xl bg-white/5 border border-white/10 text-xs text-gray-400 focus:outline-none focus:ring-2 focus:ring-sky-500/30 shadow-sm" />
                  </>
                )}
                {provider === 'groq' && (
                  <input type="text" value={groqModel} onChange={e => setGroqModel(e.target.value)} placeholder="llama-3.3-70b-versatile"
                    className="flex-1 px-3 py-2 rounded-xl bg-white/5 border border-white/10 text-sm text-gray-200 focus:outline-none focus:ring-2 focus:ring-sky-500/30 shadow-sm" />
                )}
                {provider === 'gemini' && (
                  <input type="text" value={geminiModel} onChange={e => setGeminiModel(e.target.value)} placeholder="gemini-2.5-flash"
                    className="flex-1 px-3 py-2 rounded-xl bg-white/5 border border-white/10 text-sm text-gray-200 focus:outline-none focus:ring-2 focus:ring-sky-500/30 shadow-sm" />
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {processError && (
        <div className="mt-3 rounded-2xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm px-5 py-3 text-center animate-fadeUp">
          {processError}
        </div>
      )}

      {processing && (
        <div className="mt-4 glass rounded-2xl p-4 animate-fadeUp">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-5 h-5 border-2 border-sky-500/30 border-t-sky-500 rounded-full animate-spin" />
            <p className="text-sm font-medium text-gray-300">Analyzing your project...</p>
          </div>
          <div className="h-1.5 bg-white/5 rounded-full overflow-hidden">
            <div className="h-full bg-gradient-to-r from-sky-500 to-blue-500 rounded-full animate-indeterminate" />
          </div>
        </div>
      )}
    </div>
  );
}
