import { useState, useCallback, useRef } from 'react';
import HeroSection from './components/HeroSection';
import AnalyzerInputCard from './components/AnalyzerInputCard';
import ReadmeViewer from './components/ReadmeViewer';
import ModuleList from './components/ModuleList';
import LanguageChart from './components/LanguageChart';
import LocStats from './components/LocStats';
import TechStack from './components/TechStack';
import DfdPanel from './components/DfdPanel';
import ArchitecturePanel from './components/ArchitecturePanel';
import StructurePanel from './components/StructurePanel';
import ErDiagramPanel from './components/ErDiagramPanel';
import EvalPanel from './components/EvalPanel';
import ImprovementSuggestionsCard from './components/ImprovementSuggestionsCard';
import MissingDocumentationCard from './components/MissingDocumentationCard';
import ProjectChatbotPanel from './components/ProjectChatbotPanel';
import ToastContainer from './components/Toast';
import { processProject, uploadZip, generateReadme, generateTechStack, generateDfd, generateArchitectureDiagram, generateStructureDiagram, generateErDiagram, resetProject, getImprovementSuggestions, getMissingDocumentation, generateAll } from './api';

const TABS = [
  { key: 'readme', label: '📖 README' },
  { key: 'modules', label: '📂 Modules' },
  { key: 'languages', label: '📊 Languages' },
  { key: 'loc', label: '📈 LOC Stats' },
  { key: 'techstack', label: '🧩 Tech Stack' },
  { key: 'dfd', label: '🔀 DFD' },
  { key: 'architecture', label: '🏗️ Architecture' },
  { key: 'structure', label: '📁 Structure' },
  { key: 'erdiagram', label: '🗃️ ER Diagram' },
  { key: 'improvements', label: '💡 Improvements' },
  { key: 'missingdocs', label: '📋 Missing Docs' },
  { key: 'eval', label: '🎯 Evaluate' },
  { key: 'chatbot', label: '🤖 Chatbot' },
];

export default function App() {
  const [toasts, setToasts] = useState([]);
  const toastId = useRef(0);
  const addToast = useCallback((type, message) => {
    const id = ++toastId.current;
    setToasts(prev => [...prev, { id, type, message }]);
  }, []);
  const dismissToast = useCallback(id => setToasts(prev => prev.filter(t => t.id !== id)), []);

  const [status, setStatus] = useState(null);
  const [processing, setProcessing] = useState(false);
  const [processError, setProcessError] = useState('');
  const [activeTab, setActiveTab] = useState('readme');
  const [readmeContent, setReadmeContent] = useState('');
  const [techStackContent, setTechStackContent] = useState('');
  const [generatingReadme, setGeneratingReadme] = useState(false);
  const [generatingTechStack, setGeneratingTechStack] = useState(false);
  const [dfdData, setDfdData] = useState(null);
  const [generatingDfd, setGeneratingDfd] = useState(false);
  const [architectureData, setArchitectureData] = useState(null);
  const [generatingArchitecture, setGeneratingArchitecture] = useState(false);
  const [structureData, setStructureData] = useState(null);
  const [generatingStructure, setGeneratingStructure] = useState(false);
  const [erDiagramData, setErDiagramData] = useState(null);
  const [generatingErDiagram, setGeneratingErDiagram] = useState(false);
  const [improvementSuggestions, setImprovementSuggestions] = useState([]);
  const [loadingImprovements, setLoadingImprovements] = useState(false);
  const [missingDocs, setMissingDocs] = useState(null);
  const [loadingMissingDocs, setLoadingMissingDocs] = useState(false);
  const [generatingAll, setGeneratingAll] = useState(false);
  const [generateAllProgress, setGenerateAllProgress] = useState('');
  const llmParamsRef = useRef({ doc_level: 'Developer', llm_provider: 'ollama', ollama_url: 'http://localhost:11434', ollama_model: 'llama3.1' });

  const handleProcess = useCallback(async ({ inputMethod, githubUrl, localPath, zipFile, llmParams }) => {
    llmParamsRef.current = llmParams;
    setProcessing(true);
    setProcessError('');
    setReadmeContent('');
    setTechStackContent('');
    setDfdData(null);
    setArchitectureData(null);
    setStructureData(null);
    setErDiagramData(null);
    setImprovementSuggestions([]);
    setMissingDocs(null);
    setStatus(null);
    try {
      let result;
      if (inputMethod === 'zip' && zipFile) {
        result = await uploadZip(zipFile, llmParams);
      } else {
        result = await processProject({
          github_url: inputMethod === 'github' ? githubUrl : undefined,
          local_path: inputMethod === 'local' ? localPath : undefined,
          ...llmParams,
        });
      }
      setStatus(result);
      addToast('success', `Analyzed ${result.total_files} files, ${result.chunks_count} chunks indexed.`);
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Processing failed';
      setProcessError(msg);
      addToast('error', msg);
    } finally {
      setProcessing(false);
    }
  }, [addToast]);

  const handleGenerateReadme = useCallback(async () => {
    setGeneratingReadme(true);
    try {
      const r = await generateReadme(llmParamsRef.current);
      setReadmeContent(r.content);
      addToast('success', 'README generated.');
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'Generation failed');
    } finally {
      setGeneratingReadme(false);
    }
  }, [addToast]);

  const handleGenerateTechStack = useCallback(async () => {
    setGeneratingTechStack(true);
    try {
      const r = await generateTechStack(llmParamsRef.current);
      setTechStackContent(r.content);
      addToast('success', 'Tech stack doc generated.');
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'Generation failed');
    } finally {
      setGeneratingTechStack(false);
    }
  }, [addToast]);

  const handleGenerateDfd = useCallback(async () => {
    setGeneratingDfd(true);
    try {
      const r = await generateDfd(llmParamsRef.current);
      setDfdData(r);
      addToast('success', 'DFD diagrams generated.');
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'DFD generation failed');
    } finally {
      setGeneratingDfd(false);
    }
  }, [addToast]);

  const handleGenerateArchitecture = useCallback(async () => {
    setGeneratingArchitecture(true);
    try {
      const r = await generateArchitectureDiagram(llmParamsRef.current);
      setArchitectureData(r);
      addToast('success', 'Architecture diagram generated.');
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'Architecture diagram generation failed');
    } finally {
      setGeneratingArchitecture(false);
    }
  }, [addToast]);

  const handleGenerateStructure = useCallback(async () => {
    setGeneratingStructure(true);
    try {
      const r = await generateStructureDiagram(llmParamsRef.current);
      setStructureData(r);
      addToast('success', 'Structure diagram generated.');
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'Structure diagram generation failed');
    } finally {
      setGeneratingStructure(false);
    }
  }, [addToast]);

  const handleGenerateErDiagram = useCallback(async () => {
    setGeneratingErDiagram(true);
    try {
      const r = await generateErDiagram(llmParamsRef.current);
      setErDiagramData(r);
      addToast('success', 'ER diagram generated.');
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'ER diagram generation failed');
    } finally {
      setGeneratingErDiagram(false);
    }
  }, [addToast]);

  const handleGetImprovements = useCallback(async () => {
    setLoadingImprovements(true);
    try {
      const r = await getImprovementSuggestions();
      setImprovementSuggestions(r.improvement_suggestions || []);
      const count = (r.improvement_suggestions || []).length;
      addToast('success', `Found ${count} improvement suggestion${count !== 1 ? 's' : ''}.`);
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'Improvement analysis failed');
    } finally {
      setLoadingImprovements(false);
    }
  }, [addToast]);

  const handleGetMissingDocs = useCallback(async () => {
    setLoadingMissingDocs(true);
    try {
      const r = await getMissingDocumentation();
      setMissingDocs(r.missing_documentation || { functions: [], classes: [], modules: [] });
      const total = Object.values(r.missing_documentation || {}).reduce((s, a) => s + (a?.length || 0), 0);
      addToast('success', `Found ${total} missing documentation item${total !== 1 ? 's' : ''}.`);
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'Missing docs scan failed');
    } finally {
      setLoadingMissingDocs(false);
    }
  }, [addToast]);

  const handleGenerateAll = useCallback(async () => {
    setGeneratingAll(true);
    setGenerateAllProgress('Starting generation...');
    setGeneratingReadme(true);
    setGeneratingTechStack(true);
    setGeneratingDfd(true);
    setGeneratingArchitecture(true);
    setGeneratingStructure(true);
    setGeneratingErDiagram(true);
    setLoadingImprovements(true);
    setLoadingMissingDocs(true);
    try {
      setGenerateAllProgress('Generating all documentation (this may take a few minutes)...');
      const r = await generateAll(llmParamsRef.current);
      if (r.readme) {
        setReadmeContent(r.readme);
      }
      if (r.tech_stack) {
        setTechStackContent(r.tech_stack);
      }
      if (r.dfd) {
        setDfdData({ success: true, ...r.dfd });
      }
      if (r.architecture) {
        setArchitectureData({ success: true, ...r.architecture });
      }
      if (r.structure) {
        setStructureData({ success: true, ...r.structure });
      }
      if (r.er_diagram) {
        setErDiagramData({ success: true, ...r.er_diagram });
      }
      if (r.improvements) {
        setImprovementSuggestions(r.improvements);
      }
      if (r.missing_docs) {
        setMissingDocs(r.missing_docs);
      }
      const generated = [r.readme && 'README', r.tech_stack && 'Tech Stack', r.dfd && 'DFD', r.architecture && 'Architecture', r.structure && 'Structure', r.er_diagram && 'ER Diagram', r.improvements && 'Improvements', r.missing_docs && 'Missing Docs'].filter(Boolean);
      addToast('success', `Generated: ${generated.join(', ')}`);
    } catch (err) {
      addToast('error', err.response?.data?.detail || 'Generate all failed');
    } finally {
      setGeneratingAll(false);
      setGenerateAllProgress('');
      setGeneratingReadme(false);
      setGeneratingTechStack(false);
      setGeneratingDfd(false);
      setGeneratingArchitecture(false);
      setGeneratingStructure(false);
      setGeneratingErDiagram(false);
      setLoadingImprovements(false);
      setLoadingMissingDocs(false);
    }
  }, [addToast]);

  const handleReset = useCallback(async () => {
    await resetProject().catch(() => {});
    setStatus(null);
    setReadmeContent('');
    setTechStackContent('');
    setDfdData(null);
    setArchitectureData(null);
    setStructureData(null);
    setErDiagramData(null);
    setImprovementSuggestions([]);
    setMissingDocs(null);
    setProcessError('');
    setActiveTab('readme');
    addToast('info', 'Reset. Ready for a new project.');
  }, [addToast]);

  const hasResults = !!status;

  return (
    <div className="min-h-screen">
      <ToastContainer toasts={toasts} onDismiss={dismissToast} />

      {!status && !processing && <HeroSection />}

      <AnalyzerInputCard onProcess={handleProcess} processing={processing} processError={processError} hasResults={hasResults} />

      {status && (
        <div className="max-w-6xl mx-auto px-4 pb-20 animate-fadeUp">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-2xl font-bold text-gray-100">{status.project_name || 'Project'}</h2>
              <p className="text-sm text-gray-500 mt-0.5">{status.total_files} files &middot; {status.total_lines?.toLocaleString()} lines &middot; {Object.keys(status.languages || {}).length} languages</p>
            </div>
            <div className="flex gap-2 items-center">
              {generateAllProgress && <span className="text-xs text-sky-500 animate-pulse mr-2">{generateAllProgress}</span>}
              <button
                onClick={handleGenerateAll}
                disabled={generatingAll}
                className={`px-5 py-2.5 rounded-xl text-sm font-semibold transition shadow-md ${
                  generatingAll
                    ? 'bg-sky-300 text-white cursor-not-allowed'
                    : 'bg-gradient-to-r from-sky-500 to-blue-600 text-white hover:from-sky-600 hover:to-blue-700 hover:shadow-lg'
                }`}
              >
                {generatingAll ? (
                  <span className="flex items-center gap-2">
                    <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
                    Generating All...
                  </span>
                ) : '🚀 Generate All'}
              </button>
              <button onClick={handleReset} className="px-4 py-2 rounded-xl bg-white/5 border border-white/10 text-sm font-medium text-gray-400 hover:bg-white/10 transition shadow-sm">
                {"\uD83D\uDD04"} New Project
              </button>
            </div>
          </div>

          <div className="flex gap-1 glass-strong rounded-2xl p-1.5 mb-6 shadow-sm">
            {TABS.map(t => (
              <button
                key={t.key}
                onClick={() => setActiveTab(t.key)}
                className={`flex-1 py-2.5 px-3 rounded-xl text-sm font-medium transition-all ${
                  activeTab === t.key
                    ? 'bg-gradient-to-r from-sky-500 to-blue-600 text-white shadow-md'
                    : 'text-gray-400 hover:text-gray-200 hover:bg-white/10'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

          <div className="glass-strong rounded-3xl shadow-lg shadow-sky-900/20 p-7 min-h-[420px]">
            {activeTab === 'readme' && <ReadmeViewer content={readmeContent} generating={generatingReadme} onGenerate={handleGenerateReadme} />}
            {activeTab === 'modules' && <ModuleList modules={status.module_names || []} />}
            {activeTab === 'languages' && <LanguageChart languages={status.languages || {}} languageLines={status.language_lines || {}} />}
            {activeTab === 'loc' && <LocStats fileStats={status.file_stats || []} languageLines={status.language_lines || {}} totalLines={status.total_lines || 0} />}
            {activeTab === 'techstack' && <TechStack techStack={status.tech_stack || {}} generatedContent={techStackContent} generating={generatingTechStack} onGenerate={handleGenerateTechStack} />}
            {activeTab === 'dfd' && <DfdPanel dfdData={dfdData} generating={generatingDfd} onGenerate={handleGenerateDfd} />}
            {activeTab === 'architecture' && <ArchitecturePanel data={architectureData} generating={generatingArchitecture} onGenerate={handleGenerateArchitecture} />}
            {activeTab === 'structure' && <StructurePanel data={structureData} generating={generatingStructure} onGenerate={handleGenerateStructure} />}
            {activeTab === 'erdiagram' && <ErDiagramPanel data={erDiagramData} generating={generatingErDiagram} onGenerate={handleGenerateErDiagram} />}
            {activeTab === 'improvements' && <ImprovementSuggestionsCard suggestions={improvementSuggestions} loading={loadingImprovements} onGenerate={handleGetImprovements} />}
            {activeTab === 'missingdocs' && <MissingDocumentationCard missingDocs={missingDocs} loading={loadingMissingDocs} onGenerate={handleGetMissingDocs} />}
            {activeTab === 'eval' && <EvalPanel readmeContent={readmeContent} addToast={addToast} />}
            {activeTab === 'chatbot' && <ProjectChatbotPanel llmParams={llmParamsRef.current} addToast={addToast} />}
          </div>
        </div>
      )}

      <footer className="text-center text-xs text-gray-600 py-8">
        DocGen AI v3.0 — AI-Powered Repository Analyzer
      </footer>
    </div>
  );
}
