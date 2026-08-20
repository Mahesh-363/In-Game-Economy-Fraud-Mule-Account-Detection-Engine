import React, { useState } from 'react';
import { Zap, Play, CheckCircle2, AlertTriangle, ShieldAlert, Cpu, Layers } from 'lucide-react';

export default function SimulationPanel({ onSimulate, onRefresh }) {
  const [running, setRunning] = useState(false);
  const [lastResult, setLastResult] = useState(null);

  const handleRunSim = async (scenario) => {
    setRunning(true);
    setLastResult(null);
    const res = await onSimulate(scenario);
    setLastResult(res);
    setRunning(false);
    onRefresh();
  };

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 glass-panel p-5 rounded-2xl border-l-4 border-l-amber-500">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            <Zap className="w-5 h-5 text-amber-400" /> Fraud & Mule Network Attack Simulator
          </h2>
          <p className="text-xs text-slate-400 mt-1">Simulate real-time bot farm transactions, star-topology wealth aggregation, and RMT cash-out transfers.</p>
        </div>
      </div>

      {/* Simulator Control Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        
        {/* Scenario 1: Bot Farm & Mule Network Cluster */}
        <div className="glass-panel p-6 rounded-2xl space-y-4 border border-slate-800 hover:border-amber-500/40 transition">
          <div className="flex items-center space-x-3">
            <div className="p-3 bg-amber-500/20 text-amber-400 rounded-xl">
              <Cpu className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Bot Farm & Mule Network Attack</h3>
              <p className="text-xs text-slate-400">Multi-tier attack: 5 farm bots &rarr; 2 wealth mules &rarr; 1 central RMT hub.</p>
            </div>
          </div>

          <div className="bg-slate-900/60 p-3.5 rounded-xl border border-slate-800 text-xs text-slate-300 space-y-1.5 font-mono">
            <div className="text-amber-300 font-bold flex items-center gap-1">
              <Layers className="w-3.5 h-3.5" /> Simulated Pipeline Vectors:
            </div>
            <ul className="list-disc list-inside space-y-1 text-[11px] text-slate-400">
              <li>High-frequency trade velocity Z-Score spike (&gt; 3.5)</li>
              <li>Drastic item market price deviation (&lt; 0.1x median)</li>
              <li>NetworkX Directed Graph Star-Topology clustering</li>
              <li>Scikit-Learn Isolation Forest multivariate anomaly scoring</li>
            </ul>
          </div>

          <button
            onClick={() => handleRunSim('BOT_MULE_RMT_ATTACK')}
            disabled={running}
            className="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500 text-white font-bold px-4 py-3 rounded-xl text-xs transition shadow-lg shadow-amber-950/40"
          >
            {running ? <Zap className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-white" />}
            {running ? 'Executing Attack Payload...' : 'Launch Bot Network Attack Simulation'}
          </button>
        </div>

        {/* Attack Results Console */}
        <div className="glass-panel p-6 rounded-2xl space-y-4 border border-slate-800">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 font-mono flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-cyan-400" /> Real-Time Engine Execution Telemetry
          </h3>

          {lastResult ? (
            <div className="space-y-3 font-mono text-xs">
              <div className="bg-emerald-500/10 border border-emerald-500/30 p-3.5 rounded-xl text-emerald-300 flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" /> {lastResult.message}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="bg-slate-900 p-3 rounded-lg border border-slate-800">
                  <span className="text-slate-400 text-[10px] block">Simulated Transactions</span>
                  <span className="text-lg font-bold text-white">{lastResult.total_simulated_transactions}</span>
                </div>
                <div className="bg-slate-900 p-3 rounded-lg border border-slate-800">
                  <span className="text-slate-400 text-[10px] block">Quarantines Fired (&ge; 0.85)</span>
                  <span className="text-lg font-bold text-rose-400">{lastResult.quarantines_triggered}</span>
                </div>
              </div>

              <div className="bg-slate-950 p-3 rounded-xl border border-slate-800 max-h-36 overflow-y-auto space-y-1 text-[11px]">
                {lastResult.results?.map((r, idx) => (
                  <div key={idx} className="flex justify-between py-0.5 border-b border-slate-900">
                    <span className="text-slate-400">Tx #{r.transaction_id.substring(0, 8)}</span>
                    <span className={`font-bold ${r.status === 'QUARANTINED' ? 'text-rose-400' : 'text-emerald-400'}`}>
                      {r.status} (Score: {r.risk_score})
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center p-12 text-center text-slate-500 space-y-2">
              <Cpu className="w-10 h-10 opacity-30" />
              <p className="text-xs font-mono">Launch a simulation attack to evaluate the live risk pipeline & automated escrow quarantine.</p>
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
