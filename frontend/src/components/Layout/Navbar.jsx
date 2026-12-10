import React from 'react';
import { useTheme } from '../../context/ThemeContext';
import { useAuth } from '../../context/AuthContext';
import { FileText, MessageSquare, Shield, BarChart3, Sun, Moon, LogIn, LogOut, Cpu } from 'lucide-react';

export const Navbar = ({ activeTab, setActiveTab, onOpenAuth }) => {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();

  return (
    <header className="glass-panel" style={{ borderRadius: 0, borderTop: 0, borderLeft: 0, borderRight: 0, padding: '0.9rem 2rem', marginBottom: '1.5rem' }}>
      <div style={{ maxWidth: '1440px', margin: '0 auto', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        
        {/* Brand Logo & Name */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem', cursor: 'pointer' }} onClick={() => setActiveTab('chat')}>
          <div style={{ background: 'var(--accent-gradient)', padding: '0.65rem', borderRadius: '12px', display: 'flex', color: '#fff', boxShadow: 'var(--accent-glow)' }}>
            <FileText size={22} />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <h2 style={{ fontSize: '1.3rem', fontWeight: '800', background: 'linear-gradient(to right, #ffffff, #94a3b8)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
                RAG Assistant Pro
              </h2>
              <span style={{ fontSize: '0.65rem', fontWeight: 700, padding: '0.15rem 0.45rem', borderRadius: '999px', background: 'rgba(16, 185, 129, 0.15)', color: 'var(--success)', border: '1px solid rgba(16, 185, 129, 0.3)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: 'var(--success)' }} className="pulse-badge"></span> Engine Ready
              </span>
            </div>
            <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>Enterprise Document Q&A & Vector Search</span>
          </div>
        </div>

        {/* Navigation Control Tabs */}
        <nav style={{ display: 'flex', gap: '0.4rem', background: 'var(--bg-secondary)', padding: '0.35rem', borderRadius: '12px', border: '1px solid var(--border-color)', boxShadow: 'var(--shadow-sm)' }}>
          {[
            { id: 'chat', label: 'Chat Assistant', icon: <MessageSquare size={16} /> },
            { id: 'documents', label: 'Document Library', icon: <FileText size={16} /> },
            { id: 'admin', label: 'Admin Telemetry', icon: <Shield size={16} /> },
            { id: 'evaluation', label: 'Quality Audit', icon: <BarChart3 size={16} /> }
          ].map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                style={{
                  display: 'flex', alignItems: 'center', gap: '0.45rem', padding: '0.55rem 1.1rem', border: 'none', borderRadius: '9px', cursor: 'pointer', fontWeight: 600, fontSize: '0.88rem',
                  background: isActive ? 'var(--accent-gradient)' : 'transparent',
                  color: isActive ? '#fff' : 'var(--text-secondary)',
                  boxShadow: isActive ? 'var(--accent-glow)' : 'none',
                  transition: 'all 0.25s cubic-bezier(0.16, 1, 0.3, 1)'
                }}
              >
                {tab.icon} {tab.label}
              </button>
            );
          })}
        </nav>

        {/* Right Action Menu */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <button
            onClick={toggleTheme}
            style={{
              background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', color: 'var(--text-primary)',
              padding: '0.55rem', borderRadius: '10px', cursor: 'pointer', display: 'flex', transition: 'all 0.2s'
            }}
            title="Toggle Light/Dark Theme"
          >
            {theme === 'dark' ? <Sun size={18} color="var(--warning)" /> : <Moon size={18} color="var(--accent-primary)" />}
          </button>

          {user ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', textAlign: 'right' }}>
                <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{user.username}</div>
                <span style={{ fontSize: '0.7rem', textTransform: 'uppercase', fontWeight: 700, color: 'var(--accent-primary)' }}>{user.role}</span>
              </div>
              <button
                onClick={logout}
                style={{
                  background: 'rgba(239, 68, 68, 0.12)', border: '1px solid rgba(239, 68, 68, 0.25)', color: 'var(--danger)',
                  padding: '0.5rem 0.85rem', borderRadius: '10px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.85rem', fontWeight: 600, transition: 'all 0.2s'
                }}
              >
                <LogOut size={16} /> Logout
              </button>
            </div>
          ) : (
            <button
              onClick={onOpenAuth}
              style={{
                background: 'var(--accent-gradient)', border: 'none', color: '#fff',
                padding: '0.55rem 1.1rem', borderRadius: '10px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.45rem', fontWeight: 700, fontSize: '0.88rem', boxShadow: 'var(--accent-glow)'
              }}
            >
              <LogIn size={16} /> Sign In
            </button>
          )}
        </div>

      </div>
    </header>
  );
};
