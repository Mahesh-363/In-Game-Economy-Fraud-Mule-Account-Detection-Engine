import React, { useState } from 'react';
import { X, ShieldAlert, CheckCircle, Slash, Lock, AlertTriangle, ArrowRight, Activity } from 'lucide-react';

export default function CaseTriageModal({ caseData, onClose, onTriage }) {
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (!caseData) return null;

  const handleAction = async (actionType) => {
    setSubmitting(true);
    await onTriage(caseData.id, actionType, notes);
    setSubmitting(false);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
      <div className="glass-panel w-full max-w-3xl rounded-2xl overflow-hidden border border-slate-700 shadow-2xl space-y-0">
        
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 bg-slate-900 border-b border-slate-800">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-rose-500/20 text-rose-400 rounded-xl">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-white flex items-center gap-2">
                Case Triage: Escrow Quarantine #{caseData.id.substring(0, 8)}
              </h3>
              <p className="text-xs text-slate-400">Sub-second asset isolation awaiting moderator determination.</p>
            </div>
          </div>

          <button onClick={onClose} className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="p-6 space-y-6 max-h-[75vh] overflow-y-auto">
          
          {/* Composite Risk Gauge Header */}
          <div className="bg-slate-900/90 p-5 rounded-2xl border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <span className="text-xs text-slate-400 font-mono uppercase tracking-wider">Composite Fraud Risk Score</span>
              <div className="text-3xl font-black font-mono text-rose-400 mt-1 flex items-baseline gap-2">
                {caseData.risk_score.toFixed(4)}
                <span className="text-xs text-rose-300 font-semibold bg-rose-500/20 px-2 py-0.5 rounded border border-rose-500/30">
                  HIGH ANOMALY (&ge; 0.85)
                </span>
              </div>
            </div>

            <div className="text-right">
              <span className="text-xs text-slate-400 font-mono block">Quarantined Assets</span>
              <span className="text-xl font-bold font-mono text-amber-400">
                {parseFloat(caseData.quarantined_currency).toLocaleString()} GOLD
              </span>
              {caseData.item_name && (
                <span className="block text-xs text-slate-300 font-semibold">
                  + {caseData.item_name} (x{caseData.item_quantity})
                </span>
              )}
            </div>
          </div>

          {/* Sender & Receiver Transaction Context */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="bg-slate-900/60 p-4 rounded-xl border border-slate-800/80 space-y-2">
              <span className="text-[11px] text-slate-400 font-mono uppercase tracking-wider block">Sender Account</span>
              <div className="flex items-center justify-between">
                <span className="font-bold text-white text-base">{caseData.sender_username}</span>
                <span className="text-xs font-mono px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30">
                  {caseData.sender_role}
                </span>
              </div>
              <p className="text-xs text-slate-400 font-mono">ID: {caseData.sender}</p>
            </div>

            <div className="bg-slate-900/60 p-4 rounded-xl border border-slate-800/80 space-y-2">
              <span className="text-[11px] text-slate-400 font-mono uppercase tracking-wider block">Receiver Account</span>
              <div className="flex items-center justify-between">
                <span className="font-bold text-white text-base">{caseData.receiver_username}</span>
                <span className="text-xs font-mono px-2 py-0.5 rounded bg-orange-500/20 text-orange-300 border border-orange-500/30">
                  {caseData.receiver_role}
                </span>
              </div>
              <p className="text-xs text-slate-400 font-mono">ID: {caseData.receiver}</p>
            </div>
          </div>

          {/* Risk Factors Breakdown Bars */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5 font-mono">
              <Activity className="w-4 h-4 text-cyan-400" /> Multi-Vector Heuristic Breakdown
            </h4>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {/* Velocity Z Score */}
              <div className="bg-slate-900/80 p-3.5 rounded-xl border border-slate-800 space-y-1.5">
                <div className="flex justify-between text-xs font-mono">
                  <span className="text-slate-400">Trade Velocity Z-Score</span>
                  <span className="font-bold text-cyan-400">{caseData.z_score_velocity.toFixed(2)}</span>
                </div>
                <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-cyan-500 rounded-full" 
                    style={{ width: `${Math.min((caseData.z_score_velocity / 5.0) * 100, 100)}%` }}
                  />
                </div>
              </div>

              {/* Market Price Deviation */}
              <div className="bg-slate-900/80 p-3.5 rounded-xl border border-slate-800 space-y-1.5">
                <div className="flex justify-between text-xs font-mono">
                  <span className="text-slate-400">Market Price Deviation</span>
                  <span className="font-bold text-amber-400">{caseData.price_deviation_ratio.toFixed(2)}x</span>
                </div>
                <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-amber-500 rounded-full" 
                    style={{ width: `${Math.min((caseData.price_deviation_ratio / 3.0) * 100, 100)}%` }}
                  />
                </div>
              </div>

              {/* Directed Graph Centrality */}
              <div className="bg-slate-900/80 p-3.5 rounded-xl border border-slate-800 space-y-1.5">
                <div className="flex justify-between text-xs font-mono">
                  <span className="text-slate-400">Mule Graph Centrality</span>
                  <span className="font-bold text-purple-400">{caseData.graph_centrality.toFixed(4)}</span>
                </div>
                <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-purple-500 rounded-full" 
                    style={{ width: `${Math.min(caseData.graph_centrality * 100, 100)}%` }}
                  />
                </div>
              </div>

              {/* Isolation Forest Score */}
              <div className="bg-slate-900/80 p-3.5 rounded-xl border border-slate-800 space-y-1.5">
                <div className="flex justify-between text-xs font-mono">
                  <span className="text-slate-400">Isolation Forest ML Score</span>
                  <span className="font-bold text-rose-400">{caseData.ml_anomaly_score.toFixed(4)}</span>
                </div>
                <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-rose-500 rounded-full" 
                    style={{ width: `${Math.min(caseData.ml_anomaly_score * 100, 100)}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Trigger Reason Box */}
          <div className="bg-rose-500/10 border border-rose-500/30 p-4 rounded-xl space-y-1">
            <span className="text-[11px] font-mono text-rose-400 font-bold uppercase block">Flag Reasons</span>
            <p className="text-xs text-rose-200">{caseData.reason}</p>
          </div>

          {/* Moderator Notes */}
          <div className="space-y-1.5">
            <label className="text-xs text-slate-300 font-mono">Moderator Triage Rationale Notes:</label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Enter rationale for releasing or slashing assets..."
              className="w-full bg-slate-900 text-white text-xs p-3 rounded-xl border border-slate-700 focus:outline-none focus:border-cyan-500 h-20"
            />
          </div>
        </div>

        {/* Footer Triage Buttons */}
        <div className="flex items-center justify-between px-6 py-4 bg-slate-900 border-t border-slate-800">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-xl"
          >
            Cancel
          </button>

          <div className="flex items-center space-x-3">
            <button
              disabled={submitting}
              onClick={() => handleAction('APPROVE_RELEASE')}
              className="flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold px-4 py-2 rounded-xl transition shadow-lg shadow-emerald-950/40"
            >
              <CheckCircle className="w-4 h-4" /> Approve Escrow (Release Assets)
            </button>

            <button
              disabled={submitting}
              onClick={() => handleAction('CONFIRM_BAN_SLASH')}
              className="flex items-center gap-1.5 bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold px-4 py-2 rounded-xl transition shadow-lg shadow-rose-950/40"
            >
              <Slash className="w-4 h-4" /> Confirm Ban & Slash Assets
            </button>
          </div>
        </div>

      </div>
    </div>
  );
}
