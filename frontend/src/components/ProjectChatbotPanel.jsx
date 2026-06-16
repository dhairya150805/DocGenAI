import { useState, useRef, useEffect, useCallback } from 'react';
import { chatWithRepo } from '../api';

const SAMPLE_QUESTIONS = [
  'What does this project do?',
  'Which files are most important?',
  'How does README generation work?',
  'Explain the data flow of this project.',
  'What technologies and frameworks are used?',
  'How does the DFD feature work?',
  'What are the main API endpoints?',
  'Describe the project architecture.',
];

function SourceFiles({ sources }) {
  if (!sources || sources.length === 0) return null;
  return (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {sources.map((f, i) => (
        <span key={i} className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-sky-500/15 text-sky-300 text-xs font-medium border border-sky-500/20">
          <svg className="w-3 h-3 opacity-60" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
          {f}
        </span>
      ))}
    </div>
  );
}

function ChatMessage({ msg }) {
  const isUser = msg.role === 'user';
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} animate-fadeUp`}>
      <div className={`max-w-[85%] ${isUser ? 'order-2' : 'order-1'}`}>
        <div className={`flex items-start gap-2.5 ${isUser ? 'flex-row-reverse' : ''}`}>
          {/* Avatar */}
          <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold shadow-sm ${
            isUser
              ? 'bg-gradient-to-br from-sky-500 to-blue-600 text-white'
              : 'bg-gradient-to-br from-emerald-400 to-teal-500 text-white'
          }`}>
            {isUser ? 'U' : 'AI'}
          </div>
          {/* Bubble */}
          <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm ${
            isUser
              ? 'bg-gradient-to-r from-sky-500 to-blue-600 text-white rounded-tr-sm'
              : 'bg-white/5 border border-white/10 text-gray-300 rounded-tl-sm'
          }`}>
            <div className="whitespace-pre-wrap">{msg.content}</div>
            {!isUser && <SourceFiles sources={msg.sources} />}
          </div>
        </div>
        {/* Timestamp */}
        <p className={`text-[10px] text-gray-600 mt-1 ${isUser ? 'text-right mr-11' : 'ml-11'}`}>
          {msg.time}
        </p>
      </div>
    </div>
  );
}

function TypingIndicator() {
  return (
    <div className="flex justify-start animate-fadeIn">
      <div className="flex items-start gap-2.5">
        <div className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold bg-gradient-to-br from-emerald-400 to-teal-500 text-white shadow-sm">AI</div>
        <div className="rounded-2xl rounded-tl-sm px-4 py-3 bg-white/5 border border-white/10 shadow-sm">
          <div className="flex gap-1.5 items-center h-5">
            <span className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
            <span className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
            <span className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function ProjectChatbotPanel({ llmParams, addToast }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading, scrollToBottom]);

  const now = () => new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  const sendMessage = useCallback(async (text) => {
    const question = (text || input).trim();
    if (!question || loading) return;

    const userMsg = { role: 'user', content: question, time: now() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const r = await chatWithRepo(question, llmParams);
      const aiMsg = { role: 'assistant', content: r.answer, sources: r.sources || [], time: now() };
      setMessages(prev => [...prev, aiMsg]);
    } catch (err) {
      const errMsg = err.response?.data?.detail || 'Failed to get response';
      const aiMsg = { role: 'assistant', content: `Error: ${errMsg}`, sources: [], time: now() };
      setMessages(prev => [...prev, aiMsg]);
      if (addToast) addToast('error', errMsg);
    } finally {
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [input, loading, llmParams, addToast]);

  const handleKeyDown = useCallback((e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }, [sendMessage]);

  const handleSampleClick = useCallback((q) => {
    sendMessage(q);
  }, [sendMessage]);

  const isEmpty = messages.length === 0;

  return (
    <div className="flex flex-col h-[560px]">
      {/* Header */}
      <div className="flex items-center gap-3 mb-4">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-400 to-teal-500 flex items-center justify-center shadow-md">
          <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" /></svg>
        </div>
        <div>
          <h3 className="text-lg font-bold text-gray-100">Repository Chatbot</h3>
          <p className="text-xs text-gray-500">Ask anything about the analyzed repository</p>
        </div>
        {messages.length > 0 && (
          <button
            onClick={() => setMessages([])}
            className="ml-auto text-xs text-gray-500 hover:text-gray-300 transition px-2 py-1 rounded-lg hover:bg-white/10"
          >
            Clear Chat
          </button>
        )}
      </div>

      {/* Chat area */}
      <div className="flex-1 overflow-y-auto rounded-2xl bg-white/3 border border-white/6 p-4 space-y-4 mb-4">
        {isEmpty && !loading && (
          <div className="flex flex-col items-center justify-center h-full text-center animate-fadeIn">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-emerald-500/20 to-teal-500/20 flex items-center justify-center mb-4">
              <svg className="w-8 h-8 text-emerald-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" /></svg>
            </div>
            <h4 className="text-base font-semibold text-gray-200 mb-1">Ask about this repository</h4>
            <p className="text-xs text-gray-500 mb-5 max-w-xs">I can answer questions about the project structure, code flow, modules, APIs, tech stack, and more.</p>
            <div className="grid grid-cols-2 gap-2 max-w-md w-full">
              {SAMPLE_QUESTIONS.map((q, i) => (
                <button
                  key={i}
                  onClick={() => handleSampleClick(q)}
                  className="text-left text-xs px-3 py-2.5 rounded-xl bg-white/5 border border-white/10 text-gray-400 hover:border-sky-500/30 hover:bg-sky-500/10 hover:text-sky-300 transition-all shadow-sm"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <ChatMessage key={i} msg={msg} />
        ))}

        {loading && <TypingIndicator />}

        <div ref={messagesEndRef} />
      </div>

      {/* Input area */}
      <div className="flex gap-2">
        <div className="flex-1 relative">
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question about the repository..."
            disabled={loading}
            className="w-full px-4 py-3 pr-12 rounded-xl border border-white/10 bg-white/5 text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-sky-500/30 focus:border-sky-500/30 transition shadow-sm disabled:opacity-50"
          />
          {input.trim() && !loading && (
            <button
              onClick={() => sendMessage()}
              className="absolute right-2 top-1/2 -translate-y-1/2 w-8 h-8 rounded-lg bg-gradient-to-r from-sky-500 to-blue-600 text-white flex items-center justify-center hover:shadow-md transition"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" /></svg>
            </button>
          )}
        </div>
        <button
          onClick={() => sendMessage()}
          disabled={!input.trim() || loading}
          className={`px-5 py-3 rounded-xl text-sm font-semibold transition shadow-sm flex items-center gap-2 ${
            !input.trim() || loading
              ? 'bg-gray-800 text-gray-500 cursor-not-allowed'
              : 'bg-gradient-to-r from-sky-500 to-blue-600 text-white hover:from-sky-600 hover:to-blue-700 hover:shadow-md'
          }`}
        >
          {loading ? (
            <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
          ) : (
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" /></svg>
          )}
          Send
        </button>
      </div>
    </div>
  );
}
