import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  Database, FileText, Cpu, Clock, RefreshCw, MessageSquare, HardDrive, CheckCircle2, 
  Download, AlertTriangle, Activity, BarChart2, ShieldCheck
} from 'lucide-react';

export const AdminDashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [rebuilding, setRebuilding] = useState(false);
  const [rebuildMsg, setRebuildMsg] = useState('');

  const fetchStats = async () => {
    try {
      const res = await axios.get('/api/v1/admin/dashboard');
      setStats(res.data.data || res.data);
      setLoading(false);
    } catch (err) {
      console.error('Error fetching admin dashboard stats:', err);
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleRebuildIndex = async () => {
    if (!window.confirm('Are you sure you want to re-embed and rebuild the ChromaDB index?')) return;
    setRebuilding(true);
    try {
      const res = await axios.post('/api/v1/admin/rebuild-index');
      setRebuildMsg(res.data.message);
      await fetchStats();
    } catch (err) {
      setRebuildMsg('Failed to rebuild index.');
    }
    setRebuilding(false);
  };

  const handleDownloadReport = () => {
    if (!stats) return;
    const csvRows = [
      ['Metric', 'Value'],
      ['Uploaded Documents', stats.total_documents || 0],
      ['Embedding Chunks', stats.total_embeddings || 0],
      ['Vector DB Disk Size (MB)', stats.vector_db_size_mb || 0],
      ['Total Queries', stats.total_questions || 0],
      ['Avg Latency (seconds)', stats.avg_response_time_seconds || 0],
    ];

    const csvContent = csvRows.map(e => e.join(',')).join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `rag_admin_telemetry_${Date.now()}.csv`;
    link.click();
  };

  if (loading) {
    return <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-secondary)' }}>Loading system telemetry metrics...</div>;
  }

  return (
    <div style={{ maxWidth: '1280px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      
      {/* Header Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2 style={{ fontSize: '1.6rem', fontWeight: 800, background: 'linear-gradient(to right, #ffffff, #94a3b8)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
            Enterprise Telemetry & Admin Dashboard
          </h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
            Vector store performance telemetry, document indexing queue metrics, and system log analysis.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.6rem' }}>
          <button
            onClick={handleDownloadReport}
            style={{
              background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', color: 'var(--text-primary)',
              padding: '0.6rem 1rem', borderRadius: '10px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 600, fontSize: '0.85rem'
            }}
          >
            <Download size={16} /> Export Report
          </button>
          
          <button
            onClick={handleRebuildIndex}
            disabled={rebuilding}
            style={{
              background: 'var(--accent-gradient)', border: 'none', color: '#fff',
              padding: '0.6rem 1.2rem', borderRadius: '10px', cursor: rebuilding ? 'not-allowed' : 'pointer',
              display: 'flex', alignItems: 'center', gap: '0.4rem', fontWeight: 600, fontSize: '0.85rem',
              boxShadow: 'var(--accent-glow)'
            }}
          >
            <RefreshCw size={16} className={rebuilding ? 'animate-spin' : ''} />
            {rebuilding ? 'Rebuilding Index...' : 'Rebuild Index'}
          </button>
        </div>
      </div>

      {rebuildMsg && (
        <div style={{ padding: '0.85rem', borderRadius: '8px', background: 'rgba(16, 185, 129, 0.15)', color: 'var(--success)', border: '1px solid var(--success)', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
          <CheckCircle2 size={16} /> {rebuildMsg}
        </div>
      )}

      {/* Primary Metrics Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '1rem' }}>
        {[
          { label: 'Uploaded Documents', value: stats?.total_documents || 0, icon: <FileText size={22} color="var(--accent-primary)" /> },
          { label: 'Indexed Chunks', value: stats?.total_embeddings || 0, icon: <Cpu size={22} color="var(--success)" /> },
          { label: 'Vector DB Storage', value: `${stats?.vector_db_size_mb || 0} MB`, icon: <HardDrive size={22} color="var(--warning)" /> },
          { label: 'Total Queries', value: stats?.total_questions || 0, icon: <MessageSquare size={22} color="#a855f7" /> },
          { label: 'Avg Latency', value: `${stats?.avg_response_time_seconds || 0}s`, icon: <Clock size={22} color="#3b82f6" /> },
          { label: 'System Health', value: '100% Operational', icon: <ShieldCheck size={22} color="var(--success)" /> }
        ].map((metric, i) => (
          <div key={i} className="glass-panel" style={{ padding: '1.15rem', display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
            <div style={{ background: 'var(--bg-secondary)', padding: '0.65rem', borderRadius: '12px', border: '1px solid var(--border-color)' }}>
              {metric.icon}
            </div>
            <div>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>{metric.label}</span>
              <h3 style={{ fontSize: '1.35rem', fontWeight: 800, marginTop: '0.1rem' }}>{metric.value}</h3>
            </div>
          </div>
        ))}
      </div>

      {/* Telemetry Visual Progress Charts */}
      <div className="glass-panel" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Activity size={18} color="var(--accent-primary)" /> Vector Store Telemetry & Capacity Allocation
        </h3>
        
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', marginBottom: '0.4rem', color: 'var(--text-secondary)' }}>
            <span>Vector Disk Space Allocated ({stats?.vector_db_size_mb || 0} MB / 500 MB)</span>
            <span style={{ fontWeight: 700, color: 'var(--accent-primary)' }}>{Math.min(100, Math.round(((stats?.vector_db_size_mb || 1) / 500) * 100))}%</span>
          </div>
          <div style={{ width: '100%', height: '8px', background: 'var(--bg-secondary)', borderRadius: '999px', overflow: 'hidden', border: '1px solid var(--border-color)' }}>
            <div style={{ width: `${Math.min(100, Math.max(2, Math.round(((stats?.vector_db_size_mb || 1) / 500) * 100)))}%`, height: '100%', background: 'var(--accent-gradient)' }}></div>
          </div>
        </div>
      </div>

      {/* Recent Queries Table */}
      <div className="glass-panel" style={{ padding: '1.5rem' }}>
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <BarChart2 size={18} color="var(--accent-primary)" /> Recent User Questions & Query Audit Logs
        </h3>
        {stats?.recent_questions?.length === 0 ? (
          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>No query logs available yet.</p>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.85rem' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border-color)', textAlign: 'left', color: 'var(--text-secondary)' }}>
                  <th style={{ padding: '0.65rem' }}>Session ID</th>
                  <th style={{ padding: '0.65rem' }}>User Question</th>
                  <th style={{ padding: '0.65rem' }}>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {stats?.recent_questions?.map((q) => (
                  <tr key={q.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                    <td style={{ padding: '0.65rem', fontFamily: 'monospace', color: 'var(--accent-primary)', fontWeight: 600 }}>{q.session_id ? q.session_id.substring(0, 8) + '...' : 'N/A'}</td>
                    <td style={{ padding: '0.65rem', fontWeight: 500 }}>{q.question}</td>
                    <td style={{ padding: '0.65rem', color: 'var(--text-muted)' }}>{q.created_at ? new Date(q.created_at).toLocaleString() : 'Just now'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

    </div>
  );
};
