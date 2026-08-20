import React from 'react';
import { 
  ShieldAlert, ShieldCheck, Activity, DollarSign, Users, 
  Lock, RefreshCw, AlertTriangle, ArrowUpRight, Zap
} from 'lucide-react';

export default function FraudDashboard({ metrics, onRefresh, onOpenCase, cases }) {
  if (!metrics) {
    return (
      <div className="flex items-center justify-center p-12 glass-panel rounded-2xl">
        <RefreshCw className="w-8 h-8 text-cyan-400 animate-spin mr-3" />
        <span className="text-slate-300 font-mono">Loading Fraud Engine Operational State...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Banner & Control Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 glass-panel p-5 rounded-2xl border-l-4 border-l-cyan-500">
        <div>
          <div className="flex items-center space-x-2">
            <span className="flex h-2.5 w-2.5 rounded-full bg-emerald-500 animate-ping"></span>
            <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
              <Activity className="w-5 h-5 text-cyan-400" /> Executive Fraud Operations Overview
            </h2>
          </div>
          <p className="text-xs text-slate-400 mt-1">Real-time heuristic evaluation & sub-second asset quarantine pipeline active.</p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="bg-slate-900/80 px-3 py-1.5 rounded-xl border border-slate-700/60 flex items-center space-x-2 font-mono text-xs">
            <span className="text-slate-400">Audit Chain:</span>
            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
              metrics.audit_chain_status === 'VALID' 
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40' 
                : 'bg-rose-500/20 text-rose-400 border border-rose-500/40'
            }`}>
              {metrics.audit_chain_status === 'VALID' ? 'CHAIN VERIFIED (SHA-256)' : 'CORRUPTED'}
            </span>
          </div>

          <button 
            onClick={onRefresh}
            className="flex items-center gap-2 bg-cyan-600/30 hover:bg-cyan-600/50 text-cyan-300 border border-cyan-500/40 px-4 py-2 rounded-xl text-xs font-semibold transition duration-200"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh State
          </button>
        </div>
      </div>

      {/* Metric Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: 24h Volume */}
        <div className="glass-panel p-5 rounded-2xl relative overflow-hidden group hover:border-cyan-500/40 transition duration-300">
          <div className="absolute -right-4 -bottom-4 opacity-10 text-cyan-400 group-hover:scale-110 transition">
            <DollarSign className="w-28 h-28" />
          </div>
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium uppercase tracking-wider mb-2">
            <span>24h Trade Volume</span>
            <span className="p-2 bg-cyan-500/10 text-cyan-400 rounded-lg"><DollarSign className="w-4 h-4" /></span>
          </div>
          <div className="text-2xl font-black font-mono text-white tracking-tight">
            {metrics.total_24h_volume?.toLocaleString()} <span className="text-amber-400 text-sm font-semibold">GOLD</span>
          </div>
          <div className="text-[11px] text-slate-400 mt-2 flex items-center gap-1">
            <span className="text-emerald-400 font-semibold">{metrics.total_24h_transactions}</span> trades ingested
          </div>
        </div>

        {/* Card 2: Flagged Risk Rate */}
        <div className="glass-panel p-5 rounded-2xl relative overflow-hidden group hover:border-rose-500/40 transition duration-300">
          <div className="absolute -right-4 -bottom-4 opacity-10 text-rose-400 group-hover:scale-110 transition">
            <ShieldAlert className="w-28 h-28" />
          </div>
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium uppercase tracking-wider mb-2">
            <span>Flagged Risk Rate</span>
            <span className="p-2 bg-rose-500/10 text-rose-400 rounded-lg"><ShieldAlert className="w-4 h-4" /></span>
          </div>
          <div className="text-2xl font-black font-mono text-rose-400 tracking-tight flex items-baseline gap-2">
            {metrics.flagged_rate_percent}% 
            <span className="text-xs text-slate-400 font-normal">({metrics.flagged_transactions_count} trades)</span>
          </div>
          <div className="text-[11px] text-slate-400 mt-2 flex items-center gap-1">
            <AlertTriangle className="w-3 h-3 text-amber-400" /> Threshold Risk Score &ge; 0.85
          </div>
        </div>

        {/* Card 3: Active Quarantined Gold */}
        <div className="glass-panel p-5 rounded-2xl relative overflow-hidden group hover:border-amber-500/40 transition duration-300">
          <div className="absolute -right-4 -bottom-4 opacity-10 text-amber-400 group-hover:scale-110 transition">
            <Lock className="w-28 h-28" />
          </div>
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium uppercase tracking-wider mb-2">
            <span>Escrow Quarantined</span>
            <span className="p-2 bg-amber-500/10 text-amber-400 rounded-lg"><Lock className="w-4 h-4" /></span>
          </div>
          <div className="text-2xl font-black font-mono text-amber-400 tracking-tight">
            {metrics.quarantined_gold_value?.toLocaleString()} <span className="text-xs font-semibold text-slate-300">GOLD</span>
          </div>
          <div className="text-[11px] text-slate-400 mt-2 flex items-center gap-1">
            <span className="text-amber-400 font-semibold">{metrics.active_quarantines_count}</span> active cases held
          </div>
        </div>

        {/* Card 4: Accounts Health Status */}
        <div className="glass-panel p-5 rounded-2xl relative overflow-hidden group hover:border-emerald-500/40 transition duration-300">
          <div className="absolute -right-4 -bottom-4 opacity-10 text-emerald-400 group-hover:scale-110 transition">
            <Users className="w-28 h-28" />
          </div>
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium uppercase tracking-wider mb-2">
            <span>Flagged Accounts</span>
            <span className="p-2 bg-emerald-500/10 text-emerald-400 rounded-lg"><Users className="w-4 h-4" /></span>
          </div>
          <div className="text-2xl font-black font-mono text-white tracking-tight flex items-center gap-3">
            <span className="text-rose-400">{metrics.quarantined_accounts_count}</span>
            <span className="text-xs text-slate-400">Quarantined</span>
            <span className="text-amber-400 text-base">/ {metrics.suspicious_accounts_count}</span>
            <span className="text-xs text-slate-400">Suspicious</span>
          </div>
          <div className="text-[11px] text-slate-400 mt-2 flex items-center gap-1">
            Average Risk Score: <span className="font-mono font-bold text-cyan-400">{metrics.average_account_risk}</span>
          </div>
        </div>
      </div>

      {/* Active Cases Triage Quick Panel */}
      <div className="glass-panel p-6 rounded-2xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-rose-500/20 text-rose-400 rounded-xl">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Pending Escrow Quarantine Cases</h3>
              <p className="text-xs text-slate-400">High-risk transactions flagged by sub-second heuristic & Isolation Forest engine.</p>
            </div>
          </div>
          <span className="px-3 py-1 bg-slate-800 text-slate-300 font-mono text-xs rounded-full border border-slate-700">
            {cases.filter(c => c.status === 'HELD').length} Cases Awaiting Moderator Action
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-900/60 uppercase font-mono text-[11px] text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Case ID</th>
                <th className="py-3 px-4">Sender & Role</th>
                <th className="py-3 px-4">Receiver & Role</th>
                <th className="py-3 px-4">Currency & Item</th>
                <th className="py-3 px-4">Risk Score</th>
                <th className="py-3 px-4">Primary Reason</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {cases.slice(0, 5).map((c) => (
                <tr key={c.id} className="hover:bg-slate-800/40 transition">
                  <td className="py-3.5 px-4 font-mono text-cyan-400 font-medium">
                    #{c.id.substring(0, 8)}
                  </td>
                  <td className="py-3.5 px-4">
                    <div className="font-semibold text-white">{c.sender_username}</div>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">{c.sender_role}</span>
                  </td>
                  <td className="py-3.5 px-4">
                    <div className="font-semibold text-white">{c.receiver_username}</div>
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">{c.receiver_role}</span>
                  </td>
                  <td className="py-3.5 px-4 font-mono">
                    <span className="text-amber-400 font-bold">{parseFloat(c.quarantined_currency).toLocaleString()} Gold</span>
                    {c.item_name && <span className="block text-[11px] text-slate-400">{c.item_name} (x{c.item_quantity})</span>}
                  </td>
                  <td className="py-3.5 px-4 font-mono">
                    <span className={`px-2 py-1 rounded-md text-xs font-bold ${
                      c.risk_score >= 0.90 
                        ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40' 
                        : 'bg-amber-500/20 text-amber-400 border border-amber-500/40'
                    }`}>
                      {c.risk_score.toFixed(2)}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 max-w-xs truncate text-slate-400">
                    {c.reason}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <button 
                      onClick={() => onOpenCase(c)}
                      className="bg-cyan-600 hover:bg-cyan-500 text-white font-medium px-3 py-1.5 rounded-lg text-xs transition duration-150 inline-flex items-center gap-1 shadow-md shadow-cyan-900/30"
                    >
                      Investigate <ArrowUpRight className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
              {cases.length === 0 && (
                <tr>
                  <td colSpan="7" className="py-8 text-center text-slate-500 font-mono">
                    No active escrow quarantine cases currently held. Run a simulation attack to generate live cases!
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
