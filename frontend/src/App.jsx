import React, { useState } from 'react';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider } from './context/AuthContext';
import { ChatProvider } from './context/ChatContext';
import { Navbar } from './components/Layout/Navbar';
import { ChatWindow } from './components/Chat/ChatWindow';
import { DocumentManager } from './components/Upload/DocumentManager';
import { AdminDashboard } from './components/Admin/AdminDashboard';
import { EvaluationDashboard } from './components/Evaluation/EvaluationDashboard';
import { AuthModal } from './components/Auth/AuthModal';

export default function App() {
  const [activeTab, setActiveTab] = useState('chat');
  const [authModalOpen, setAuthModalOpen] = useState(false);

  return (
    <ThemeProvider>
      <AuthProvider>
        <ChatProvider>
          <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
            <Navbar 
              activeTab={activeTab} 
              setActiveTab={setActiveTab} 
              onOpenAuth={() => setAuthModalOpen(true)} 
            />

            <main style={{ flex: 1, padding: '0 1.5rem 1.5rem 1.5rem', maxWidth: '1400px', margin: '0 auto', width: '100%' }}>
              {activeTab === 'chat' && <ChatWindow />}
              {activeTab === 'documents' && <DocumentManager />}
              {activeTab === 'admin' && <AdminDashboard />}
              {activeTab === 'evaluation' && <EvaluationDashboard />}
            </main>

            <AuthModal 
              isOpen={authModalOpen} 
              onClose={() => setAuthModalOpen(false)} 
            />
          </div>
        </ChatProvider>
      </AuthProvider>
    </ThemeProvider>
  );
}
