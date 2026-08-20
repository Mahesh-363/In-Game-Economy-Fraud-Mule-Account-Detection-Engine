import React, { useState, useEffect } from 'react';
import { Shield, Activity, Network, Lock, Zap, RefreshCw, Server } from 'lucide-react';
import FraudDashboard from './components/FraudDashboard';
import MuleGraphView from './components/MuleGraphView';
import CaseTriageModal from './components/CaseTriageModal';
import AuditLogViewer from './components/AuditLogViewer';
import SimulationPanel from './components/SimulationPanel';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [metrics, setMetrics] = useState(null);
  const [graphData, setGraphData] = useState(null);
  const [cases, setCases] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [selectedCase, setSelectedCase] = useState(null);
  const [loading, setLoading] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Fetch all backend telemetry
  const fetchAllData = async () => {
    try {
      const [mRes, gRes, cRes, aRes] = await Promise.all([
        fetch('/api/dashboard/metrics/'),
        fetch('/api/dashboard/graph/'),
        fetch('/api/dashboard/cases/'),
        fetch('/api/dashboard/audit-logs/')
      ]);

      if (mRes.ok) setMetrics(await mRes.json());
      if (gRes.ok) setGraphData(await gRes.json());
      if (cRes.ok) setCases(await cRes.json());
      if (aRes.ok) {
        const aData = await aRes.json();
        setAuditLogs(aData.results || aData);
      }
    } catch (err) {
      console.error("Failed to connect to Backend API:", err);
    }
  };

  useEffect(() => {
    fetchAllData();
  }, []);

  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(() => {
      fetchAllData();
    }, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh]);

  const handleTriageCase = async (caseId, actionType, notes) => {
    try {
      const res = await fetch(`/api/dashboard/cases/${caseId}/triage/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: actionType,
          notes: notes,
          moderator_username: 'MODERATOR_ADMIN'
        })
      });
      if (res.ok) {
        await fetchAllData();
      }
    } catch (err) {
      console.error("Failed to execute case triage action:", err);
    }
  };

  const handleVerifyChain = async () => {
    try {
      const res = await fetch('/api/dashboard/audit-logs/verify-chain/');
      if (res.ok) {
        return await res.json();
      }
    } catch (err) {
      console.error("Failed to verify audit chain:", err);
    }
    return { status: 'ERROR', reason: 'Failed to contact backend API' };
  };

  const handleSimulateAttack = async (scenario) => {
    try {
      const res = await fetch('/api/simulate/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scenario })
      });
      if (res.ok) {
        const data = await res.json();
        await fetchAllData();
        return data;
      }
    } catch (err) {
      console.error("Simulation request failed:", err);
    }
    return null;
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#0a0e17] text-slate-100 font-sans selection:bg-cyan-500 selection:text-white">
      {/* Top Header Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-800 bg-[#0f172a]/90 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          
          {/* Logo Brand */}
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-gradient-to-tr from-cyan-600 to-blue-600 rounded-xl shadow-lg shadow-cyan-900/40">
              <Shield className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-lg font-black tracking-tight text-white font-mono">AEGIS</h1>
                <span className="text-[10px] uppercase font-bold font-mono px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
                  Engine v2.4
                </span>
              </div>
              <p className="text-[10px] text-slate-400 font-mono tracking-tight">In-Game Economy Fraud & Mule Account Detection</p>
            </div>
          </div>

          {/* Navigation Tabs */}
          <nav className="hidden md:flex items-center space-x-1 bg-slate-900/80 p-1 rounded-xl border border-slate-800">
            <button
              onClick={() => setActiveTab('dashboard')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition ${
                activeTab === 'dashboard'
                  ? 'bg-cyan-600 text-white shadow-md shadow-cyan-900/40'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Activity className="w-4 h-4" /> Live Overview
            </button>

            <button
              onClick={() => setActiveTab('graph')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition ${
                activeTab === 'graph'
                  ? 'bg-purple-600 text-white shadow-md shadow-purple-900/40'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Network className="w-4 h-4" /> Mule Graph
            </button>

            <button
              onClick={() => setActiveTab('audit')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition ${
                activeTab === 'audit'
                  ? 'bg-emerald-600 text-white shadow-md shadow-emerald-900/40'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Lock className="w-4 h-4" /> Audit Chain
            </button>

            <button
              onClick={() => setActiveTab('simulator')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-semibold transition ${
                activeTab === 'simulator'
                  ? 'bg-amber-600 text-white shadow-md shadow-amber-900/40'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
              }`}
            >
              <Zap className="w-4 h-4" /> Attack Simulator
            </button>
          </nav>

          {/* Quick Telemetry Indicators */}
          <div className="flex items-center space-x-3">
            <button
              onClick={() => setAutoRefresh(!autoRefresh)}
              className={`text-xs px-3 py-1.5 rounded-lg border font-mono flex items-center gap-1.5 transition ${
                autoRefresh
                  ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                  : 'bg-slate-800 border-slate-700 text-slate-400'
              }`}
            >
              <span className={`w-2 h-2 rounded-full ${autoRefresh ? 'bg-emerald-400 animate-pulse' : 'bg-slate-500'}`}></span>
              {autoRefresh ? 'Live Polling 5s' : 'Polling Paused'}
            </button>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        {activeTab === 'dashboard' && (
          <FraudDashboard
            metrics={metrics}
            cases={cases}
            onRefresh={fetchAllData}
            onOpenCase={(c) => setSelectedCase(c)}
          />
        )}

        {activeTab === 'graph' && (
          <MuleGraphView
            graphData={graphData}
            onRefresh={fetchAllData}
          />
        )}

        {activeTab === 'audit' && (
          <AuditLogViewer
            auditLogs={auditLogs}
            onVerifyChain={handleVerifyChain}
            chainStatus={metrics?.audit_chain_status}
          />
        )}

        {activeTab === 'simulator' && (
          <SimulationPanel
            onSimulate={handleSimulateAttack}
            onRefresh={fetchAllData}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800 py-6 bg-slate-950/60 text-center text-xs text-slate-500 font-mono">
        AEGIS Fraud & Mule Detection Engine &bull; Zero-Trust Immutability &bull; Real-Time Risk Pipeline
      </footer>

      {/* Case Triage Modal */}
      {selectedCase && (
        <CaseTriageModal
          caseData={selectedCase}
          onClose={() => setSelectedCase(null)}
          onTriage={handleTriageCase}
        />
      )}
    </div>
  );
}
