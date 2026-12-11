import React, { useState, useEffect } from 'react';
import { AuthResponse, LeakHistoryResponse, LeakRecord } from './types';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:5050';

const PIPE_OPTIONS = [
  { id: 'TANK-S1', label: 'Main Supply Line (Tank to Station 1)' },
  { id: 'S1-S2', label: 'Primary Distribution Line (Station 1 to Station 2)' },
  { id: 'VALVE_A-S3', label: 'Zone A - Branch Line 1' },
  { id: 'JUNCTION_E-S6', label: 'Zone B - Branch Line 1' },
];

export default function App() {
  const [token, setToken] = useState<string>('');
  const [username, setUsername] = useState<string>('admin');
  const [password, setPassword] = useState<string>('WaterMonitor2024!');
  const [records, setRecords] = useState<LeakRecord[]>([]);
  const [selectedPipe, setSelectedPipe] = useState<string>(PIPE_OPTIONS[0].id);
  const [statusMsg, setStatusMsg] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setStatusMsg('');
    try {
      const res = await fetch(`${API_BASE}/api/v1/auth/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });
      if (!res.ok) throw new Error('Invalid operator credentials');
      const data: AuthResponse = await res.json();
      setToken(data.access_token);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async (jwt: string) => {
    try {
      const res = await fetch(`${API_BASE}/api/v1/leaks/history`, {
        headers: { Authorization: `Bearer ${jwt}` },
      });
      if (!res.ok) return;
      const data: LeakHistoryResponse = await res.json();
      setRecords(data.records);
    } catch {
      setStatusMsg('Unable to reach backend API');
    }
  };

  useEffect(() => {
    if (token) fetchHistory(token);
  }, [token]);

  const handleReportLeak = async () => {
    if (!token) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/leaks/report`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ pipe_id: selectedPipe }),
      });
      if (res.ok) {
        setStatusMsg(`Leak alert logged & mechanic auto-assigned for ${selectedPipe}`);
        await fetchHistory(token);
      }
    } finally {
      setLoading(false);
    }
  };

  if (!token) {
    return (
      <main style={{ maxWidth: 420, margin: '4rem auto', fontFamily: 'system-ui, sans-serif' }}>
        <h1>AquaFlow Operator Portal</h1>
        <p>Sign in to manage rural pipeline leak alerts via JWT API.</p>
        <form onSubmit={handleLogin} style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Username" />
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" />
          <button type="submit" disabled={loading}>
            {loading ? 'Authenticating...' : 'Authenticate with JWT'}
          </button>
        </form>
        {statusMsg && <p style={{ color: 'crimson' }}>{statusMsg}</p>}
      </main>
    );
  }

  return (
    <main style={{ maxWidth: 860, margin: '2rem auto', fontFamily: 'system-ui, sans-serif' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1>AquaFlow — Real-Time Leak Monitoring</h1>
        <button onClick={() => setToken('')}>Logout</button>
      </header>

      <section style={{ margin: '1.5rem 0', display: 'flex', gap: '0.75rem' }}>
        <select value={selectedPipe} onChange={(e) => setSelectedPipe(e.target.value)}>
          {PIPE_OPTIONS.map((p) => (
            <option key={p.id} value={p.id}>{p.label}</option>
          ))}
        </select>
        <button onClick={handleReportLeak} disabled={loading}>Trigger Leak Alert</button>
      </section>

      {statusMsg && <p style={{ color: 'green' }}>{statusMsg}</p>}

      <table border={1} cellPadding={8} style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead>
          <tr>
            <th>Leak ID</th>
            <th>Pipeline Segment</th>
            <th>Assigned Mechanic</th>
            <th>Status</th>
            <th>Logged At (UTC)</th>
          </tr>
        </thead>
        <tbody>
          {records.map((rec) => (
            <tr key={rec.id}>
              <td>{rec.leak_id}</td>
              <td>{rec.pipe_name}</td>
              <td>{rec.mechanic_name ?? 'Unassigned'}</td>
              <td>{rec.status}</td>
              <td>{rec.created_at}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
