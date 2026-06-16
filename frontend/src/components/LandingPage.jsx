
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

/* ── Sparkle SVG icon ────────────────────────────────────────────────────── */
function Sparkle({ className = '' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="currentColor">
      <path d="M12 0L14.59 8.41L23 12L14.59 15.59L12 24L9.41 15.59L1 12L9.41 8.41L12 0Z" />
    </svg>
  );
}

/* ── Animated dark background ────────────────────────────────────────────── */
function AnimatedBackground() {
  return (
    <div className="fixed inset-0 -z-10 overflow-hidden landing-dark-bg">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,rgba(37,99,235,0.10),transparent_55%),radial-gradient(ellipse_at_bottom_right,rgba(56,189,248,0.06),transparent_45%)]" />
    </div>
  );
}

/* ── Floating particles ──────────────────────────────────────────────────── */
function Particles() {
  const [particles] = useState(() =>
    Array.from({ length: 20 }, (_, i) => ({
      id: i,
      x: Math.random() * 100,
      y: Math.random() * 100,
      size: Math.random() * 2 + 0.5,
      duration: Math.random() * 25 + 20,
      delay: Math.random() * -20,
      opacity: Math.random() * 0.3 + 0.05,
    }))
  );

  return (
    <div className="fixed inset-0 z-0 overflow-hidden pointer-events-none">
      {particles.map(p => (
        <div
          key={p.id}
          className="absolute rounded-full bg-sky-400 landing-particle"
          style={{
            left: `${p.x}%`,
            top: `${p.y}%`,
            width: `${p.size}px`,
            height: `${p.size}px`,
            opacity: p.opacity,
            animationDuration: `${p.duration}s`,
            animationDelay: `${p.delay}s`,
          }}
        />
      ))}
    </div>
  );
}

/* ── Main Landing Page ───────────────────────────────────────────────────── */
export default function LandingPage() {
  const navigate = useNavigate();
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const t = setTimeout(() => setVisible(true), 100);
    return () => clearTimeout(t);
  }, []);

  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden select-none landing-dark-bg">
      <AnimatedBackground />
      <Particles />

      {/* ── Hero content ─────────────────────────────────────────────── */}
      <div className={`relative z-10 flex flex-col items-center text-center px-6 max-w-4xl transition-all duration-1000 ease-out ${visible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-10'}`}>

        {/* Pill badge */}
        <div className={`landing-glass-pill inline-flex items-center gap-2.5 px-6 py-2.5 rounded-full mb-10 transition-all duration-700 delay-200 ${visible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-6'}`}>
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-400" />
          </span>
          <span className="text-xs font-semibold tracking-[0.2em] uppercase landing-gold-text">AI-Powered Documentation</span>
        </div>

        {/* 3D Title card */}
        <div className={`landing-title-card mb-8 transition-all duration-1000 delay-300 ${visible ? 'opacity-100 translate-y-0 scale-100' : 'opacity-0 translate-y-8 scale-95'}`}>
          <h1 className="landing-3d-title">
            <span className="landing-3d-docgen">DocGen</span>
            <span className="landing-3d-ai">AI</span>
          </h1>
        </div>

        {/* Tagline */}
        <div className={`landing-glass-card px-8 py-4 rounded-2xl mb-3 transition-all duration-1000 delay-500 ${visible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-6'}`}>
          <p className="text-xl sm:text-2xl font-light leading-relaxed text-gray-300">
            Transform Codebases into
            <span className="font-semibold text-white"> Intelligent Documentation</span>
          </p>
        </div>

        {/* Sub tagline */}
        <div className={`landing-glass-card px-8 py-5 rounded-2xl mb-10 max-w-lg transition-all duration-1000 delay-600 ${visible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-6'}`}>
          <p className="text-sm sm:text-base text-gray-400 leading-relaxed">
            Understand, analyze, and document any repository with the power of AI — README, DFD, architecture, tech stack, and more.
          </p>
        </div>

        {/* CTA Button */}
        <div className={`transition-all duration-1000 delay-700 ${visible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
          <button
            onClick={() => navigate('/app')}
            className="group relative inline-flex items-center gap-3 px-12 py-5 rounded-2xl text-lg font-semibold text-white landing-cta-btn"
          >
            <span className="relative z-10">Launch DocGen AI</span>
            <svg className="relative z-10 w-5 h-5 transition-transform duration-300 group-hover:translate-x-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13.5 4.5L21 12m0 0l-7.5 7.5M21 12H3" />
            </svg>
            {/* Glow underneath */}
            <span className="absolute inset-0 rounded-2xl landing-cta-glow" />
          </button>
        </div>

      </div>

      {/* Decorative sparkles */}
      <Sparkle className={`absolute bottom-16 right-24 w-10 h-10 text-slate-500 transition-all duration-1000 delay-[1100ms] ${visible ? 'opacity-20 scale-100' : 'opacity-0 scale-50'}`} />
      <Sparkle className={`absolute top-24 left-20 w-5 h-5 text-blue-500 transition-all duration-1000 delay-[1200ms] ${visible ? 'opacity-15 scale-100 landing-sparkle-spin' : 'opacity-0 scale-50'}`} />
      <Sparkle className={`absolute top-[35%] right-16 w-4 h-4 text-cyan-500 transition-all duration-1000 delay-[1300ms] ${visible ? 'opacity-10 scale-100 landing-sparkle-spin-slow' : 'opacity-0 scale-50'}`} />
    </div>
  );
}
