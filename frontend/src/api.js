import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 300000,
});

// Strip raw unicode escape sequences (e.g. \U0001f4ca, U0001fXXX) from API responses
const UNICODE_ESC_RE = /\\?U0001[fF][0-9a-fA-F]{3}|\\?U0001[0-9a-fA-F]{4}|\\u[0-9a-fA-F]{4}/g;
function cleanUnicodeEscapes(obj) {
  if (typeof obj === 'string') return obj.replace(UNICODE_ESC_RE, '').replace(/ {2,}/g, ' ').trim();
  if (Array.isArray(obj)) return obj.map(cleanUnicodeEscapes);
  if (obj && typeof obj === 'object') {
    const out = {};
    for (const [k, v] of Object.entries(obj)) out[k] = cleanUnicodeEscapes(v);
    return out;
  }
  return obj;
}

api.interceptors.response.use((res) => {
  if (res.data) res.data = cleanUnicodeEscapes(res.data);
  return res;
});

export async function healthCheck() {
  const { data } = await api.get('/health');
  return data;
}

export async function getStatus() {
  const { data } = await api.get('/status');
  return data;
}

export async function processProject({ github_url, local_path, doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const { data } = await api.post('/process', {
    github_url, local_path, doc_level, llm_provider,
    groq_model, gemini_model, ollama_url, ollama_model,
  });
  return data;
}

export async function uploadZip(file, { doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const form = new FormData();
  form.append('file', file);
  form.append('doc_level', doc_level);
  form.append('llm_provider', llm_provider);
  if (groq_model) form.append('groq_model', groq_model);
  if (gemini_model) form.append('gemini_model', gemini_model);
  if (ollama_url) form.append('ollama_url', ollama_url);
  if (ollama_model) form.append('ollama_model', ollama_model);
  const { data } = await api.post('/upload-zip', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function uploadFile(file, { doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const form = new FormData();
  form.append('file', file);
  form.append('doc_level', doc_level);
  form.append('llm_provider', llm_provider);
  if (groq_model) form.append('groq_model', groq_model);
  if (gemini_model) form.append('gemini_model', gemini_model);
  if (ollama_url) form.append('ollama_url', ollama_url);
  if (ollama_model) form.append('ollama_model', ollama_model);
  const { data } = await api.post('/upload-file', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function generateReadme({ doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const { data } = await api.post('/generate', {
    doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model,
  });
  return data;
}

export async function generateTechStack({ doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const { data } = await api.post('/generate-tech-stack', {
    doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model,
  });
  return data;
}

export async function generateDfd({ doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const { data } = await api.post('/generate-dfd', {
    doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model,
  });
  return data;
}

export async function generateArchitectureDiagram({ doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const { data } = await api.post('/generate-architecture', {
    doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model,
  });
  return data;
}

export async function generateStructureDiagram({ doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const { data } = await api.post('/generate-structure', {
    doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model,
  });
  return data;
}

export async function generateErDiagram({ doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const { data } = await api.post('/generate-er-diagram', {
    doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model,
  });
  return data;
}

export async function resetProject() {
  const { data } = await api.post('/reset');
  return data;
}

export async function generateAll({ doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model }) {
  const { data } = await api.post('/generate-all', {
    doc_level, llm_provider, groq_model, gemini_model, ollama_url, ollama_model,
  }, { timeout: 600000 });
  return data;
}

export async function evaluateText(generated_text, reference_text) {
  const { data } = await api.post('/evaluate-text', { generated_text, reference_text });
  return data;
}

export async function getProviderInfo() {
  const { data } = await api.get('/provider-info');
  return data;
}

export async function getImprovementSuggestions() {
  const { data } = await api.get('/improvement-suggestions');
  return data;
}

export async function getMissingDocumentation() {
  const { data } = await api.get('/missing-documentation');
  return data;
}

export async function chatWithRepo(question, { llm_provider, groq_model, gemini_model, ollama_url, ollama_model } = {}) {
  const { data } = await api.post('/chat', {
    question,
    llm_provider: llm_provider || 'ollama',
    groq_model, gemini_model, ollama_url, ollama_model,
  });
  return data;
}
