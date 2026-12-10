import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

const ChatContext = createContext();

export const ChatProvider = ({ children }) => {
  const [documents, setDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [sessionId, setSessionId] = useState(() => localStorage.getItem('sessionId') || '');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  const extractData = (res) => {
    if (res.data && res.data.data !== undefined) {
      return res.data.data;
    }
    return res.data;
  };

  const fetchDocuments = async () => {
    try {
      const res = await axios.get('/api/v1/documents');
      const docs = extractData(res);
      setDocuments(Array.isArray(docs) ? docs : []);
    } catch (err) {
      console.error('Error fetching documents:', err);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchHistory = async (sid) => {
    if (!sid) return;
    try {
      const res = await axios.get(`/api/v1/rag/sessions/${sid}/history`);
      const history = extractData(res);
      setMessages(Array.isArray(history) ? history : []);
    } catch (err) {
      console.error('Error fetching history:', err);
    }
  };

  useEffect(() => {
    if (sessionId) {
      localStorage.setItem('sessionId', sessionId);
      fetchHistory(sessionId);
    }
  }, [sessionId]);

  const uploadFile = async (file) => {
    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await axios.post('/api/v1/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      const data = extractData(res);
      await fetchDocuments();
      setUploading(false);
      return { success: true, message: res.data.message || 'File uploaded.', doc: data };
    } catch (err) {
      setUploading(false);
      return { success: false, error: err.response?.data?.detail || err.response?.data?.error || 'File upload failed.' };
    }
  };

  const deleteDocument = async (docId) => {
    try {
      await axios.delete(`/api/v1/documents/${docId}`);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      setSelectedDocIds((prev) => prev.filter((id) => id !== docId));
      return { success: true };
    } catch (err) {
      return { success: false, error: err.response?.data?.detail || 'Delete failed.' };
    }
  };

  const sendQuestion = async (questionText) => {
    if (!questionText.trim()) return;

    // Optimistically add user message
    const userMsg = {
      id: Date.now().toString(),
      role: 'user',
      content: questionText,
      created_at: new Date().toISOString()
    };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const res = await axios.post('/api/v1/rag/query', {
        session_id: sessionId || undefined,
        question: questionText,
        document_ids: selectedDocIds.length > 0 ? selectedDocIds : undefined,
        top_k: 5
      });

      const data = extractData(res);
      if (!sessionId && data.session_id) {
        setSessionId(data.session_id);
      }

      const assistantMsg = {
        id: Date.now().toString() + '_ast',
        role: 'assistant',
        content: data.answer,
        sources: data.retrieved_chunks,
        confidence: data.confidence,
        response_time: data.response_time,
        suggested_followups: data.suggested_followups,
        created_at: new Date().toISOString()
      };

      setMessages((prev) => [...prev, assistantMsg]);
      setLoading(false);
      return data;
    } catch (err) {
      setLoading(false);
      const errorMsg = {
        id: Date.now().toString() + '_err',
        role: 'assistant',
        content: 'An error occurred while processing your request. Please try again.',
        sources: [],
        confidence: 0,
        created_at: new Date().toISOString()
      };
      setMessages((prev) => [...prev, errorMsg]);
    }
  };

  const resetChat = async () => {
    if (sessionId) {
      try {
        await axios.post(`/api/v1/rag/sessions/${sessionId}/reset`);
      } catch (err) {
        console.error('Error resetting chat:', err);
      }
    }
    setMessages([]);
  };

  return (
    <ChatContext.Provider
      value={{
        documents,
        selectedDocIds,
        setSelectedDocIds,
        messages,
        sessionId,
        loading,
        uploading,
        uploadFile,
        deleteDocument,
        sendQuestion,
        resetChat,
        fetchDocuments
      }}
    >
      {children}
    </ChatContext.Provider>
  );
};

export const useChat = () => useContext(ChatContext);
