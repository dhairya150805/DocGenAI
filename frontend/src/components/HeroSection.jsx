export default function HeroSection() {
  return (
    <section className="relative pt-12 pb-20 px-6 overflow-hidden">
      {/* Decorative blobs */}
      <div className="absolute top-0 left-1/4 w-96 h-96 bg-sky-900/16 rounded-full blur-3xl -z-10" />
      <div className="absolute bottom-0 right-1/4 w-80 h-80 bg-cyan-900/14 rounded-full blur-3xl -z-10" />
      <div className="absolute top-20 right-10 w-64 h-64 bg-emerald-900/10 rounded-full blur-3xl -z-10" />

      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
        {/* Left — Copy */}
        <div className="animate-fadeUp">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-sky-500/10 border border-sky-500/20 mb-6">
            <span className="w-2 h-2 rounded-full bg-sky-500 animate-pulse" />
            <span className="text-xs font-semibold text-sky-400 tracking-wide uppercase">AI-Powered Analysis</span>
          </div>

          <h1 className="text-5xl sm:text-6xl font-extrabold leading-[1.1] tracking-tight mb-6">
            <span className="gradient-text">AI Repository</span>
            <br />
            <span className="text-gray-100">Analyzer</span>
          </h1>

          <p className="text-lg text-gray-400 leading-relaxed max-w-lg mb-8">
            Upload a GitHub link or local project and instantly get a detailed README,
            module list, language graph, LOC stats, and tech stack — powered by LLM.
          </p>

          <div className="flex items-center gap-6 text-sm text-gray-500">
            {[
              ["✨", "Smart README"],
              ["📊", "Language Graph"],
              ["🧩", "Tech Stack"],
            ].map(([icon, label]) => (
              <span key={label} className="flex items-center gap-1.5">
                <span>{icon}</span> {label}
              </span>
            ))}
          </div>
        </div>

        {/* Right — Floating preview cards */}
        <div className="relative hidden lg:block animate-fadeUp" style={{ animationDelay: "150ms" }}>
          <div className="relative w-full h-[420px]">
            {/* Main card */}
            <div className="absolute top-4 left-8 right-8 glass-strong rounded-3xl shadow-xl shadow-sky-900/20 p-6 animate-float">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-sky-500 to-blue-600 flex items-center justify-center text-white text-lg">📖</div>
                <div>
                  <p className="text-sm font-semibold text-gray-200">Generated README</p>
                  <p className="text-xs text-gray-500">via llama3.1</p>
                </div>
              </div>
              <div className="space-y-2.5">
                <div className="h-3 bg-white/6 rounded-full w-full" />
                <div className="h-3 bg-white/6 rounded-full w-5/6" />
                <div className="h-3 bg-white/6 rounded-full w-4/6" />
                <div className="h-3 bg-sky-500/15 rounded-full w-3/6" />
              </div>
            </div>

            {/* Stats mini-card */}
            <div className="absolute bottom-16 left-0 glass rounded-2xl shadow-lg shadow-sky-900/20 p-4 animate-float" style={{ animationDelay: "0.5s" }}>
              <p className="text-[0.65rem] font-semibold text-gray-500 uppercase tracking-wider mb-2">Languages</p>
              <div className="flex gap-2">
                <span className="px-2.5 py-1 rounded-lg bg-blue-500/15 text-blue-400 text-xs font-medium">Python</span>
                <span className="px-2.5 py-1 rounded-lg bg-yellow-500/15 text-yellow-400 text-xs font-medium">JS</span>
                <span className="px-2.5 py-1 rounded-lg bg-emerald-500/15 text-emerald-400 text-xs font-medium">TS</span>
              </div>
            </div>

            {/* LOC mini-card */}
            <div className="absolute bottom-8 right-4 glass rounded-2xl shadow-lg shadow-cyan-900/20 p-4 animate-float" style={{ animationDelay: "1s" }}>
              <p className="text-[0.65rem] font-semibold text-gray-500 uppercase tracking-wider mb-1">Total Lines</p>
              <p className="text-2xl font-bold text-sky-400">12,847</p>
            </div>

            {/* Tech chip card */}
            <div className="absolute top-2 right-0 glass rounded-2xl shadow-lg p-3 animate-float" style={{ animationDelay: "1.5s" }}>
              <div className="flex gap-1.5">
                <span className="px-2 py-0.5 rounded-md bg-indigo-500/15 text-indigo-400 text-[0.65rem] font-medium">FastAPI</span>
                <span className="px-2 py-0.5 rounded-md bg-sky-500/15 text-sky-400 text-[0.65rem] font-medium">React</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
