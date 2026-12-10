import React, { useState } from 'react';
import axios from 'axios';
import { useChat } from '../../context/ChatContext';
import { 
  UploadCloud, FileText, Trash2, CheckSquare, Square, Sparkles, 
  Layers, AlertCircle, FileCheck, RefreshCw, GitCompare, BookOpen, HelpCircle
} from 'lucide-react';

export const DocumentManager = () => {
  const { documents, selectedDocIds, setSelectedDocIds, uploadFile, deleteDocument, uploading } = useChat();
  const [dragActive, setDragActive] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);
  const [summaryModal, setSummaryModal] = useState(null); // { filename, text, loading }
  const [compareModal, setCompareModal] = useState(null); // { result, loading }
  const [compareSelection, setCompareSelection] = useState([]);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFileUpload(e.target.files[0]);
    }
  };

  const handleFileUpload = async (file) => {
    setUploadStatus({ type: 'info', message: `Uploading & parsing '${file.name}'...` });
    const res = await uploadFile(file);
    if (res.success) {
      setUploadStatus({ type: 'success', message: res.message });
    } else {
      setUploadStatus({ type: 'error', message: res.error });
    }
    setTimeout(() => setUploadStatus(null), 5000);
  };

  const toggleSelectAll = () => {
    if (selectedDocIds.length === documents.length) {
      setSelectedDocIds([]);
    } else {
      setSelectedDocIds(documents.map(d => d.id));
    }
  };

  const toggleSelectDoc = (id) => {
    setSelectedDocIds(prev => 
      prev.includes(id) ? prev.filter(item => item !== id) : [...prev, id]
    );
  };

  const handleSummarize = async (doc) => {
    setSummaryModal({ filename: doc.filename, text: 'Generating AI summary...', loading: true });
    try {
      const res = await axios.post(`/api/v1/bonus/summarize-document/${doc.id}`);
      setSummaryModal({ filename: doc.filename, text: res.data.summary, loading: false });
    } catch (err) {
      setSummaryModal({ filename: doc.filename, text: 'Failed to generate summary.', loading: false });
    }
  };

  const toggleCompareSelect = (id) => {
    setCompareSelection(prev => {
      if (prev.includes(id)) return prev.filter(i => i !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  };

  const runDocumentComparison = async () => {
    if (compareSelection.length !== 2) return;
    setCompareModal({ loading: true, result: null });
    try {
      const res = await axios.post('/api/v1/bonus/compare-documents', {
        doc_id_1: compareSelection[0],
        doc_id_2: compareSelection[1]
      });
      setCompareModal({ loading: false, result: res.data });
    } catch (err) {
      setCompareModal({ loading: false, result: { comparison: 'Failed to generate document comparison.' } });
    }
  };

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      
      {/* Upload Zone */}
      <div 
        className="glass-panel"
        onDragEnter={handleDrag} onDragLeave={handleDrag} onDragOver={handleDrag} onDrop={handleDrop}
        style={{
          padding: '2.5rem', textAlign: 'center', cursor: 'pointer', transition: 'all 0.2s',
          borderColor: dragActive ? 'var(--accent-primary)' : 'var(--border-color)',
          background: dragActive ? 'rgba(99, 102, 241, 0.08)' : 'var(--bg-card)'
        }}
      >
        <input 
          type="file" 
          id="fileUploadInput" 
          onChange={handleFileChange} 
          accept=".pdf,.docx,.doc,.txt" 
          style={{ display: 'none' }} 
        />
        <label htmlFor="fileUploadInput" style={{ cursor: 'pointer' }}>
          <div style={{ background: 'var(--accent-gradient)', width: '60px', height: '60px', borderRadius: '16px', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 1rem auto', color: '#fff' }}>
            <UploadCloud size={32} />
          </div>
          <h3 style={{ fontSize: '1.2rem', marginBottom: '0.4rem' }}>Drag & Drop files here or click to browse</h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
            Supports PDF (with native text & Tesseract OCR fallback), DOCX, and TXT files up to 50MB.
          </p>
        </label>
      </div>

      {/* Upload Status Feed */}
      {uploadStatus && (
        <div style={{
          padding: '0.85rem 1.25rem', borderRadius: '8px', fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: '0.5rem',
          background: uploadStatus.type === 'error' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(16, 185, 129, 0.15)',
          color: uploadStatus.type === 'error' ? 'var(--danger)' : 'var(--success)',
          border: `1px solid ${uploadStatus.type === 'error' ? 'var(--danger)' : 'var(--success)'}`
        }}>
          {uploadStatus.type === 'error' ? <AlertCircle size={18} /> : <FileCheck size={18} />}
          {uploadStatus.message}
        </div>
      )}

      {/* Documents Control Header */}
      <div className="glass-panel" style={{ padding: '1rem 1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <button
            onClick={toggleSelectAll}
            style={{ background: 'none', border: 'none', color: 'var(--text-primary)', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 600 }}
          >
            {selectedDocIds.length === documents.length && documents.length > 0 ? <CheckSquare size={18} color="var(--accent-primary)" /> : <Square size={18} />}
            Select All ({selectedDocIds.length} / {documents.length} selected)
          </button>
        </div>

        {/* Compare 2 Docs Trigger */}
        {documents.length >= 2 && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Compare mode ({compareSelection.length}/2):</span>
            <button
              onClick={runDocumentComparison}
              disabled={compareSelection.length !== 2}
              style={{
                display: 'flex', alignItems: 'center', gap: '0.3rem', fontSize: '0.8rem', padding: '0.4rem 0.8rem', borderRadius: '6px',
                background: compareSelection.length === 2 ? 'var(--accent-gradient)' : 'var(--bg-secondary)',
                color: '#fff', border: 'none', cursor: compareSelection.length === 2 ? 'pointer' : 'not-allowed', opacity: compareSelection.length === 2 ? 1 : 0.5
              }}
            >
              <GitCompare size={14} /> Compare Selected PDFs
            </button>
          </div>
        )}
      </div>

      {/* Document Cards Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '1rem' }}>
        {documents.map((doc) => {
          const isSelected = selectedDocIds.includes(doc.id);
          const isCompared = compareSelection.includes(doc.id);
          return (
            <div key={doc.id} className="glass-panel" style={{ padding: '1.25rem', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '1rem', borderColor: isSelected ? 'var(--accent-primary)' : 'var(--border-color)' }}>
              
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.5rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <button onClick={() => toggleSelectDoc(doc.id)} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--accent-primary)' }}>
                      {isSelected ? <CheckSquare size={18} /> : <Square size={18} />}
                    </button>
                    <h4 style={{ fontSize: '1rem', fontWeight: 600, wordBreak: 'break-all' }}>{doc.filename}</h4>
                  </div>
                  <span style={{ fontSize: '0.7rem', padding: '0.15rem 0.4rem', borderRadius: '4px', background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', uppercase: true }}>
                    {doc.file_type.toUpperCase()}
                  </span>
                </div>

                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', flexWrap: 'wrap', gap: '0.75rem', marginTop: '0.5rem' }}>
                  <span>📄 {doc.page_count} Pages</span>
                  <span>🧩 {doc.chunk_count} Chunks</span>
                  <span>📦 {(doc.file_size / 1024).toFixed(1)} KB</span>
                  {doc.is_ocr && <span style={{ color: 'var(--warning)', fontWeight: 600 }}>🔍 OCR Processed</span>}
                </div>
              </div>

              {/* Action Toolbar */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid var(--border-color)', paddingTop: '0.75rem', flexWrap: 'wrap', gap: '0.4rem' }}>
                
                <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                  <button
                    onClick={() => handleSummarize(doc)}
                    style={{
                      display: 'flex', alignItems: 'center', gap: '0.2rem', fontSize: '0.72rem', padding: '0.25rem 0.5rem',
                      borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-secondary)', color: 'var(--accent-primary)', cursor: 'pointer', fontWeight: 600
                    }}
                    title="Generate AI Executive Summary"
                  >
                    <Sparkles size={12} /> Summary
                  </button>

                  <button
                    onClick={async () => {
                      setSummaryModal({ filename: doc.filename, text: 'Generating AI FAQ list...', loading: true });
                      try {
                        const res = await axios.post(`/api/v1/bonus/generate-faq/${doc.id}`);
                        const items = res.data.data || res.data;
                        const formatted = items.map(f => `**Q: ${f.question}**\nA: ${f.answer}\n`).join('\n');
                        setSummaryModal({ filename: doc.filename, text: formatted, loading: false });
                      } catch (err) { setSummaryModal({ filename: doc.filename, text: 'Failed to generate FAQ.', loading: false }); }
                    }}
                    style={{
                      display: 'flex', alignItems: 'center', gap: '0.2rem', fontSize: '0.72rem', padding: '0.25rem 0.5rem',
                      borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-secondary)', color: 'var(--success)', cursor: 'pointer', fontWeight: 600
                    }}
                    title="Generate FAQ List"
                  >
                    <HelpCircle size={12} /> FAQ
                  </button>

                  <button
                    onClick={async () => {
                      setSummaryModal({ filename: doc.filename, text: 'Generating AI Quiz...', loading: true });
                      try {
                        const res = await axios.post(`/api/v1/bonus/generate-quiz/${doc.id}`);
                        const items = res.data.data || res.data;
                        const formatted = items.map((q, idx) => `**Q${idx+1}: ${q.question}**\nOptions: ${q.options.join(', ')}\n*Explanation: ${q.explanation}*\n`).join('\n');
                        setSummaryModal({ filename: doc.filename, text: formatted, loading: false });
                      } catch (err) { setSummaryModal({ filename: doc.filename, text: 'Failed to generate Quiz.', loading: false }); }
                    }}
                    style={{
                      display: 'flex', alignItems: 'center', gap: '0.2rem', fontSize: '0.72rem', padding: '0.25rem 0.5rem',
                      borderRadius: '6px', border: '1px solid var(--border-color)', background: 'var(--bg-secondary)', color: 'var(--warning)', cursor: 'pointer', fontWeight: 600
                    }}
                    title="Generate AI Quiz"
                  >
                    <BookOpen size={12} /> Quiz
                  </button>

                  {documents.length >= 2 && (
                    <button
                      onClick={() => toggleCompareSelect(doc.id)}
                      style={{
                        display: 'flex', alignItems: 'center', gap: '0.2rem', fontSize: '0.72rem', padding: '0.25rem 0.5rem',
                        borderRadius: '6px', border: '1px solid var(--border-color)',
                        background: isCompared ? 'var(--accent-primary)' : 'var(--bg-secondary)',
                        color: isCompared ? '#fff' : 'var(--text-secondary)', cursor: 'pointer', fontWeight: 600
                      }}
                      title="Select for Comparison"
                    >
                      <GitCompare size={12} /> Compare
                    </button>
                  )}
                </div>

                <button
                  onClick={() => deleteDocument(doc.id)}
                  style={{ background: 'none', border: 'none', color: 'var(--danger)', cursor: 'pointer', padding: '0.25rem' }}
                  title="Delete Document"
                >
                  <Trash2 size={16} />
                </button>
              </div>

            </div>
          );
        })}
      </div>

      {/* Summarization Modal */}
      {summaryModal && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '1rem' }}>
          <div className="glass-panel" style={{ width: '100%', maxWidth: '650px', maxHeight: '80vh', overflowY: 'auto', padding: '1.5rem', background: 'var(--bg-secondary)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}><Sparkles size={20} color="var(--accent-primary)" /> Executive Summary: {summaryModal.filename}</h3>
              <button onClick={() => setSummaryModal(null)} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', fontSize: '1.2rem', cursor: 'pointer' }}>✕</button>
            </div>
            {summaryModal.loading ? (
              <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>Analyzing document content...</div>
            ) : (
              <div style={{ fontSize: '0.9rem', lineHeight: 1.6, whiteSpace: 'pre-line' }}>
                {summaryModal.text}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Comparison Modal */}
      {compareModal && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '1rem' }}>
          <div className="glass-panel" style={{ width: '100%', maxWidth: '750px', maxHeight: '80vh', overflowY: 'auto', padding: '1.5rem', background: 'var(--bg-secondary)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}><GitCompare size={20} color="var(--accent-primary)" /> Cross-Document Comparison</h3>
              <button onClick={() => setCompareModal(null)} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', fontSize: '1.2rem', cursor: 'pointer' }}>✕</button>
            </div>
            {compareModal.loading ? (
              <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>Comparing documents...</div>
            ) : (
              <div style={{ fontSize: '0.9rem', lineHeight: 1.6, whiteSpace: 'pre-line' }}>
                {compareModal.result?.comparison}
              </div>
            )}
          </div>
        </div>
      )}

    </div>
  );
};
