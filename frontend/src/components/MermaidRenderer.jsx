import { useState, useEffect, useRef } from 'react';
import mermaid from 'mermaid';

let mermaidInitialized = false;
if (!mermaidInitialized) {
  mermaid.initialize({
    startOnLoad: false,
    theme: 'dark',
    securityLevel: 'loose',
    flowchart: {
      htmlLabels: true,
      curve: 'basis',
      padding: 20,
      nodeSpacing: 30,
      rankSpacing: 50,
      diagramPadding: 16,
      useMaxWidth: false,
    },
    themeVariables: {
      fontSize: '14px',
    },
  });
  mermaidInitialized = true;
}

// Global counter to guarantee unique IDs across all renderers
let renderCounter = 0;

export default function MermaidRenderer({ code, id }) {
  const containerRef = useRef(null);
  const [svg, setSvg] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (!code) return;
    let cancelled = false;
    (async () => {
      // Sanitize id: only alphanumeric, dashes, underscores
      const safeId = (id || 'diagram').replace(/[^a-zA-Z0-9_-]/g, '_');
      const uniqueId = `mm_${safeId}_${++renderCounter}`;
      try {
        const { svg: rendered } = await mermaid.render(uniqueId, code);
        if (!cancelled) {
          setSvg(rendered);
          setError('');
        }
      } catch (e) {
        if (!cancelled) {
          setError(e.message || 'Mermaid rendering failed');
          setSvg('');
        }
      } finally {
        // Clean up any leftover temp element mermaid may have created
        const tempEl = document.getElementById('d' + uniqueId);
        if (tempEl) tempEl.remove();
      }
    })();
    return () => { cancelled = true; };
  }, [code, id]);

  if (error) {
    return (
      <div className="rounded-xl bg-red-500/10 border border-red-500/20 p-4 text-sm">
        <p className="font-semibold text-red-400 mb-2">Diagram render error</p>
        <pre className="text-xs text-red-300 whitespace-pre-wrap">{error}</pre>
        <details className="mt-3">
          <summary className="text-xs text-gray-500 cursor-pointer">Raw Mermaid code</summary>
          <pre className="mt-2 text-xs bg-white/5 rounded-lg p-3 border border-white/10 overflow-auto max-h-48">{code}</pre>
        </details>
      </div>
    );
  }

  if (!svg) {
    return (
      <div className="flex items-center justify-center py-12 text-gray-500 text-sm">
        <span className="w-5 h-5 border-2 border-white/10 border-t-sky-500 rounded-full animate-spin mr-2" />
        Rendering diagram…
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      className="overflow-auto bg-white/5 rounded-xl border border-white/8 p-4"
      style={{ minHeight: 200, maxHeight: '70vh' }}
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
