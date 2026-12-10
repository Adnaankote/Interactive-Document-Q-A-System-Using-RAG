import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useChat } from '../../context/ChatContext';
import { 
  Send, Trash2, Download, Copy, Check, Volume2, VolumeX, Mic, MicOff, 
  FileText, Sparkles, BookOpen, Clock, AlertCircle, HelpCircle, Layers, CheckCircle2,
  Globe, GraduationCap, Lightbulb, History, MessageSquare
} from 'lucide-react';

export const ChatWindow = () => {
  const { 
    messages, loading, sendQuestion, resetChat, documents, selectedDocIds, setSelectedDocIds, sessionId 
  } = useChat();

  const [input, setInput] = useState('');
  const [copiedId, setCopiedId] = useState(null);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [wakeWordActive, setWakeWordActive] = useState(false);
  const [activeSources, setActiveSources] = useState(null);
  const [showHistorySidebar, setShowHistorySidebar] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSend = async (textToSend) => {
    const q = textToSend || input;
    if (!q.trim() || loading) return;
    setInput('');
    await sendQuestion(q);
  };

  const handleCopy = (id, text) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleDownloadChat = () => {
    const content = messages.map(m => `[${m.role.toUpperCase()}] ${m.created_at || ''}\n${m.content}\n`).join('\n---\n\n');
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `rag_chat_history_${Date.now()}.txt`;
    link.click();
  };

  const toggleSpeech = (text) => {
    if ('speechSynthesis' in window) {
      if (isSpeaking) {
        window.speechSynthesis.cancel();
        setIsSpeaking(false);
      } else {
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.onend = () => setIsSpeaking(false);
        window.speechSynthesis.speak(utterance);
        setIsSpeaking(true);
      }
    }
  };

  const startVoiceInput = () => {
    if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
      alert('Speech recognition is not supported in this browser.');
      return;
    }
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    recognition.onstart = () => setIsListening(true);
    recognition.onresult = (e) => {
      const transcript = e.results[0][0].transcript;
      setInput(transcript);
      setIsListening(false);
    };
    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);

    recognition.start();
  };

  const toggleDocFilter = (id) => {
    setSelectedDocIds(prev => 
      prev.includes(id) ? prev.filter(item => item !== id) : [...prev, id]
    );
  };

  return (
    <div style={{ maxWidth: '1280px', margin: '0 auto', display: 'flex', gap: '1.25rem', height: 'calc(100vh - 120px)' }}>
      
      {/* Optional Recent Chats Sidebar */}
      {showHistorySidebar && (
        <div className="glass-panel" style={{ width: '280px', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '0.85rem', overflowY: 'auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem' }}>
            <h4 style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.9rem' }}><History size={16} /> Recent Sessions</h4>
            <button onClick={() => setShowHistorySidebar(false)} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer' }}>✕</button>
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <div style={{ padding: '0.6rem', borderRadius: '8px', background: 'var(--bg-secondary)', border: '1px solid var(--accent-primary)', marginBottom: '0.5rem', cursor: 'pointer' }}>
              <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>Active Session</div>
              <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', wordBreak: 'break-all' }}>{sessionId || 'New Chat'}</div>
            </div>
          </div>
        </div>
      )}

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%' }}>
        
        {/* Header Bar with Document Filters & Action Controls */}
        <div className="glass-panel" style={{ padding: '0.85rem 1.4rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
            <button
              onClick={() => setShowHistorySidebar(!showHistorySidebar)}
              style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', padding: '0.4rem 0.6rem', borderRadius: '8px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.3rem', fontSize: '0.8rem' }}
              title="Toggle History Sidebar"
            >
              <History size={15} /> History
            </button>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--accent-primary)', fontWeight: 700, fontSize: '0.85rem' }}>
              <Layers size={18} />
              <span>Search Filter:</span>
            </div>
            {documents.length === 0 ? (
              <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>No documents uploaded yet</span>
            ) : (
              <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                <button
                  onClick={() => setSelectedDocIds([])}
                  style={{
                    fontSize: '0.78rem', padding: '0.3rem 0.7rem', borderRadius: '8px', border: '1px solid var(--border-color)',
                    background: selectedDocIds.length === 0 ? 'var(--accent-gradient)' : 'var(--bg-secondary)',
                    color: selectedDocIds.length === 0 ? '#fff' : 'var(--text-secondary)', cursor: 'pointer', fontWeight: 600, transition: 'all 0.2s'
                  }}
                >
                  All Files ({documents.length})
                </button>
                {documents.map((d) => {
                  const isSelected = selectedDocIds.includes(d.id);
                  return (
                    <button
                      key={d.id}
                      onClick={() => toggleDocFilter(d.id)}
                      style={{
                        fontSize: '0.78rem', padding: '0.3rem 0.7rem', borderRadius: '8px', border: '1px solid var(--border-color)',
                        background: isSelected ? 'var(--accent-primary)' : 'var(--bg-secondary)',
                        color: isSelected ? '#fff' : 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.35rem', fontWeight: 500, transition: 'all 0.2s'
                      }}
                    >
                      <FileText size={13} /> {d.filename.length > 20 ? d.filename.substring(0, 17) + '...' : d.filename}
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button
              onClick={handleDownloadChat}
              disabled={messages.length === 0}
              style={{
                display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.82rem', padding: '0.45rem 0.85rem',
                borderRadius: '8px', border: '1px solid var(--border-color)', background: 'var(--bg-secondary)', color: 'var(--text-primary)', cursor: messages.length === 0 ? 'not-allowed' : 'pointer', opacity: messages.length === 0 ? 0.5 : 1, fontWeight: 600
              }}
              title="Download Chat History"
            >
              <Download size={14} /> Export Chat
            </button>
            <button
              onClick={resetChat}
              disabled={messages.length === 0}
              style={{
                display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.82rem', padding: '0.45rem 0.85rem',
                borderRadius: '8px', border: '1px solid rgba(239, 68, 68, 0.25)', background: 'rgba(239, 68, 68, 0.12)', color: 'var(--danger)', cursor: messages.length === 0 ? 'not-allowed' : 'pointer', opacity: messages.length === 0 ? 0.5 : 1, fontWeight: 600
              }}
              title="Reset Chat Memory"
            >
              <Trash2 size={14} /> Reset Memory
            </button>
          </div>
        </div>

        {/* Messages Scroll Area */}
        <div className="glass-panel" style={{ flex: 1, padding: '1.6rem', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '1.4rem', marginBottom: '1rem' }}>
          
          {/* Welcome Empty State */}
          {messages.length === 0 && (
            <div style={{ margin: 'auto', textAlign: 'center', maxWidth: '600px', padding: '2rem 1rem' }}>
              <div style={{ background: 'var(--accent-gradient)', width: '64px', height: '64px', borderRadius: '20px', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 1.25rem auto', color: '#fff', boxShadow: 'var(--accent-glow)' }}>
                <Sparkles size={32} />
              </div>
              <h3 style={{ fontSize: '1.45rem', fontWeight: 800, marginBottom: '0.6rem', background: 'linear-gradient(to right, #ffffff, #94a3b8)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
                Enterprise Assistant & Voice Copilot
              </h3>
              <p style={{ fontSize: '0.92rem', color: 'var(--text-secondary)', marginBottom: '2rem', lineHeight: 1.6 }}>
                Ask questions from your uploaded PDF, DOCX, or TXT documents. Supports voice synthesis, speech recognition, explanations, and exact citations.
              </p>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', textAlign: 'left' }}>
                {[
                  "What are the main advantages of RAG?",
                  "Summarize core policies in the uploaded files.",
                  "Explain the key architectural components.",
                  "List all conclusions and takeaways."
                ].map((sample, i) => (
                  <button
                    key={i}
                    onClick={() => handleSend(sample)}
                    style={{
                      background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', borderRadius: '12px',
                      padding: '0.85rem 1rem', fontSize: '0.85rem', color: 'var(--text-secondary)', cursor: 'pointer', textAlign: 'left',
                      transition: 'all 0.25s ease', display: 'flex', alignItems: 'flex-start', gap: '0.5rem'
                    }}
                    onMouseOver={(e) => { e.currentTarget.style.borderColor = 'var(--accent-primary)'; e.currentTarget.style.transform = 'translateY(-2px)'; }}
                    onMouseOut={(e) => { e.currentTarget.style.borderColor = 'var(--border-color)'; e.currentTarget.style.transform = 'translateY(0px)'; }}
                  >
                    <Sparkles size={16} color="var(--accent-primary)" style={{ marginTop: '2px', flexShrink: 0 }} />
                    <span>"{sample}"</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Chat History Messages */}
          {messages.map((msg, index) => {
            const isUser = msg.role === 'user';
            const confidencePct = msg.confidence !== undefined ? Math.min(100, Math.max(10, Math.round(msg.confidence * 100))) : null;
            const respTimeFormatted = msg.response_time ? (typeof msg.response_time === 'number' ? msg.response_time.toFixed(2) : parseFloat(msg.response_time).toFixed(2)) : null;

            return (
              <div key={msg.id || index} className="animate-fade-in" style={{ display: 'flex', gap: '0.85rem', flexDirection: isUser ? 'row-reverse' : 'row' }}>
                
                {/* User / Assistant Avatar */}
                <div style={{
                  width: '40px', height: '40px', borderRadius: '12px', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
                  background: isUser ? 'var(--accent-gradient)' : 'var(--bg-secondary)',
                  color: isUser ? '#fff' : 'var(--accent-primary)',
                  border: '1px solid var(--border-color)',
                  boxShadow: isUser ? 'var(--accent-glow)' : 'var(--shadow-sm)',
                  fontWeight: 700
                }}>
                  {isUser ? 'U' : <Sparkles size={20} />}
                </div>

                {/* Message Content Container */}
                <div style={{ maxWidth: '82%', display: 'flex', flexDirection: 'column', alignItems: isUser ? 'flex-end' : 'flex-start' }}>
                  <div style={{
                    padding: '1rem 1.3rem', borderRadius: isUser ? '18px 4px 18px 18px' : '4px 18px 18px 18px',
                    background: isUser ? 'var(--accent-gradient)' : 'var(--bg-secondary)',
                    color: isUser ? '#fff' : 'var(--text-primary)',
                    border: isUser ? 'none' : '1px solid var(--border-color)',
                    boxShadow: 'var(--shadow-sm)',
                    fontSize: '0.94rem'
                  }}>
                    {isUser ? (
                      <div style={{ fontWeight: 500 }}>{msg.content}</div>
                    ) : (
                      <div className="markdown-body">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                      </div>
                    )}
                  </div>

                  {/* Assistant Footer Info (Confidence, Latency, Sources, TTS, Copy, Explanation Controls) */}
                  {!isUser && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginTop: '0.45rem', fontSize: '0.78rem', color: 'var(--text-muted)', flexWrap: 'wrap' }}>
                      
                      {/* Confidence percentage badge */}
                      {confidencePct !== null && (
                        <span style={{
                          padding: '0.2rem 0.55rem', borderRadius: '6px', fontWeight: 700, fontSize: '0.75rem',
                          background: confidencePct >= 65 ? 'rgba(16, 185, 129, 0.15)' : 'rgba(245, 158, 11, 0.15)',
                          color: confidencePct >= 65 ? 'var(--success)' : 'var(--warning)',
                          border: `1px solid ${confidencePct >= 65 ? 'rgba(16, 185, 129, 0.3)' : 'rgba(245, 158, 11, 0.3)'}`
                        }}>
                          {confidencePct}% Confidence
                        </span>
                      )}

                      {/* Formatted Response Latency */}
                      {respTimeFormatted && (
                        <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', fontWeight: 500 }}>
                          <Clock size={13} /> {respTimeFormatted}s
                        </span>
                      )}

                      {/* Sources Citation Button */}
                      {msg.sources && msg.sources.length > 0 && (
                        <button
                          onClick={() => setActiveSources(msg.sources)}
                          style={{
                            background: 'rgba(99, 102, 241, 0.15)', border: '1px solid rgba(99, 102, 241, 0.3)', color: 'var(--accent-primary)',
                            padding: '0.2rem 0.6rem', borderRadius: '6px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.3rem', fontWeight: 700, transition: 'all 0.2s'
                          }}
                        >
                          <BookOpen size={13} /> {msg.sources.length} Sources
                        </button>
                      )}

                      {/* Explain Simply */}
                      <button
                        onClick={() => handleSend(`Can you explain the following answer simply like I'm a beginner: ${msg.content.substring(0, 150)}`)}
                        style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', color: 'var(--accent-primary)', borderRadius: '6px', padding: '0.2rem 0.5rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.2rem', fontSize: '0.75rem', fontWeight: 600 }}
                        title="Explain Simply (Beginner)"
                      >
                        <Lightbulb size={12} /> Explain Simply
                      </button>

                      {/* Explain Like Expert */}
                      <button
                        onClick={() => handleSend(`Can you explain the technical details like an expert: ${msg.content.substring(0, 150)}`)}
                        style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', color: 'var(--warning)', borderRadius: '6px', padding: '0.2rem 0.5rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.2rem', fontSize: '0.75rem', fontWeight: 600 }}
                        title="Explain Like Expert"
                      >
                        <GraduationCap size={12} /> Expert Mode
                      </button>

                      {/* Copy Button */}
                      <button
                        onClick={() => handleCopy(msg.id, msg.content)}
                        style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', display: 'flex', alignItems: 'center', padding: '0.2rem' }}
                        title="Copy Answer"
                      >
                        {copiedId === msg.id ? <Check size={15} color="var(--success)" /> : <Copy size={15} />}
                      </button>

                      {/* Text to Speech Read Aloud / Stop Speaking */}
                      <button
                        onClick={() => toggleSpeech(msg.content)}
                        style={{ background: 'none', border: 'none', color: isSpeaking ? 'var(--danger)' : 'var(--text-muted)', cursor: 'pointer', display: 'flex', alignItems: 'center', padding: '0.2rem' }}
                        title={isSpeaking ? "Interrupt Speaking" : "Read Aloud"}
                      >
                        {isSpeaking ? <VolumeX size={15} color="var(--danger)" /> : <Volume2 size={15} />}
                      </button>
                    </div>
                  )}

                  {/* Suggested Followups */}
                  {!isUser && msg.suggested_followups && msg.suggested_followups.length > 0 && (
                    <div style={{ marginTop: '0.75rem', display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
                      {msg.suggested_followups.map((f, fi) => (
                        <button
                          key={fi}
                          onClick={() => handleSend(f)}
                          style={{
                            fontSize: '0.78rem', padding: '0.35rem 0.75rem', borderRadius: '12px',
                            border: '1px dashed var(--accent-primary)', background: 'rgba(99, 102, 241, 0.1)',
                            color: 'var(--accent-primary)', cursor: 'pointer', fontWeight: 600, transition: 'all 0.2s'
                          }}
                          onMouseOver={(e) => e.currentTarget.style.background = 'rgba(99, 102, 241, 0.2)'}
                          onMouseOut={(e) => e.currentTarget.style.background = 'rgba(99, 102, 241, 0.1)'}
                        >
                          💡 {f}
                        </button>
                      ))}
                    </div>
                  )}

                </div>
              </div>
            );
          })}

          {/* Loading Typing Animation */}
          {loading && (
            <div style={{ display: 'flex', gap: '0.85rem', alignItems: 'center' }}>
              <div style={{ width: '40px', height: '40px', borderRadius: '12px', background: 'var(--bg-secondary)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--accent-primary)', border: '1px solid var(--border-color)' }}>
                <Sparkles size={20} />
              </div>
              <div className="glass-panel" style={{ padding: '0.85rem 1.3rem', borderRadius: '4px 18px 18px 18px', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', fontWeight: 500 }}>Synthesizing enterprise answer</span>
                <div style={{ display: 'flex', gap: '4px', marginLeft: '0.4rem' }}>
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Form Bar */}
        <form
          onSubmit={(e) => { e.preventDefault(); handleSend(); }}
          className="glass-panel"
          style={{ padding: '0.7rem 1rem', display: 'flex', alignItems: 'center', gap: '0.6rem' }}
        >
          <button
            type="button"
            onClick={startVoiceInput}
            style={{
              background: isListening ? 'rgba(239, 68, 68, 0.2)' : 'var(--bg-secondary)',
              border: '1px solid var(--border-color)', color: isListening ? 'var(--danger)' : 'var(--text-secondary)',
              padding: '0.65rem', borderRadius: '12px', cursor: 'pointer', display: 'flex', transition: 'all 0.2s'
            }}
            title={isListening ? "Listening..." : "Voice Input (Speech-to-Text)"}
          >
            {isListening ? <MicOff size={20} /> : <Mic size={20} />}
          </button>

          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={selectedDocIds.length > 0 ? `Ask a question across ${selectedDocIds.length} selected document(s)...` : "Ask any question from uploaded documents..."}
            style={{
              flex: 1, background: 'transparent', border: 'none', outline: 'none', color: 'var(--text-primary)',
              fontSize: '0.96rem', padding: '0.4rem'
            }}
          />

          <button
            type="submit"
            disabled={!input.trim() || loading}
            style={{
              background: input.trim() && !loading ? 'var(--accent-gradient)' : 'var(--bg-secondary)',
              border: 'none', color: '#fff', padding: '0.65rem 1.4rem', borderRadius: '12px', cursor: input.trim() && !loading ? 'pointer' : 'not-allowed',
              display: 'flex', alignItems: 'center', gap: '0.45rem', fontWeight: 700, transition: 'all 0.2s', opacity: input.trim() && !loading ? 1 : 0.5,
              boxShadow: input.trim() && !loading ? 'var(--accent-glow)' : 'none'
            }}
          >
            <Send size={18} /> Send
          </button>
        </form>

        {/* Sources Citation Popup Modal */}
        {activeSources && (
          <div style={{
            position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.75)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '1.5rem', backdropFilter: 'blur(8px)'
          }}>
            <div className="glass-panel" style={{ width: '100%', maxWidth: '700px', maxHeight: '80vh', overflowY: 'auto', padding: '1.75rem', background: 'var(--bg-secondary)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.75rem' }}>
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', fontSize: '1.15rem' }}>
                  <BookOpen size={22} color="var(--accent-primary)" /> Source Passages & Citations
                </h3>
                <button onClick={() => setActiveSources(null)} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', fontSize: '1.3rem', cursor: 'pointer' }}>✕</button>
              </div>
              
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                {activeSources.map((src, i) => {
                  const scorePct = Math.min(100, Math.max(10, Math.round((src.similarity_score || 0.85) * 100)));
                  return (
                    <div key={i} style={{ padding: '1rem', borderRadius: '10px', background: 'var(--bg-primary)', border: '1px solid var(--border-color)' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', fontSize: '0.85rem', fontWeight: 700 }}>
                        <span style={{ color: 'var(--accent-primary)' }}>📄 {src.filename} (Page {src.page_number})</span>
                        <span style={{ color: 'var(--success)' }}>Matched Score: {scorePct}%</span>
                      </div>
                      <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: 1.55, background: 'var(--bg-secondary)', padding: '0.75rem', borderRadius: '8px', borderLeft: '3px solid var(--accent-primary)' }}>
                        "{src.snippet}"
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

      </div>
    </div>
  );
};
