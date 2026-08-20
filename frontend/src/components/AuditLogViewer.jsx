import React, { useState, useEffect } from 'react';
import { ShieldCheck, Lock, RefreshCw, Key, CheckCircle, AlertTriangle, FileText } from 'lucide-react';

export default function AuditLogViewer({ auditLogs, onVerifyChain, chainStatus }) {
  const [verifying, setVerifying] = useState(false);
  const [verifyResult, setVerifyResult] = useState(null);

  const handleVerify = async () => {
    setVerifying(true);
    const res = await onVerifyChain();
    setVerifyResult(res);
    setVerifying(false);
  };

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 glass-panel p-5 rounded-2xl border-l-4 border-l-emerald-500">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            <Lock className="w-5 h-5 text-emerald-400" /> Zero-Trust Append-Only Cryptographic Audit Trail
          </h2>
          <p className="text-xs text-slate-400 mt-1">Immutability enforced via DB write-once rules and SHA-256 hash chaining (prev_record_hash &rarr; current_hash).</p>
        </div>

        <button
          onClick={handleVerify}
          disabled={verifying}
          className="flex items-center gap-2 bg-emerald-600/30 hover:bg-emerald-600/50 text-emerald-300 border border-emerald-500/40 px-4 py-2.5 rounded-xl text-xs font-bold transition shadow-md shadow-emerald-950/40"
        >
          {verifying ? <RefreshCw className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
          Run SHA-256 Chain Verification
        </button>
      </div>

      {/* Verification Result Banner */}
      {verifyResult && (
        <div className={`p-4 rounded-xl border flex items-center justify-between text-xs font-mono ${
          verifyResult.status === 'VALID'
            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
            : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
        }`}>
          <div className="flex items-center gap-2">
            {verifyResult.status === 'VALID' ? <CheckCircle className="w-5 h-5 text-emerald-400" /> : <AlertTriangle className="w-5 h-5 text-rose-400" />}
            <div>
              <span className="font-bold">STATUS: {verifyResult.status}</span>
              <span className="block text-[11px] text-slate-400">Total Audit Log Records Verified: {verifyResult.total_records}</span>
            </div>
          </div>
          {verifyResult.latest_hash && (
            <div className="text-right">
              <span className="text-[10px] text-slate-400 block">Latest Hash Tail</span>
              <span className="text-xs font-bold">{verifyResult.latest_hash.substring(0, 24)}...</span>
            </div>
          )}
        </div>
      )}

      {/* Audit Log Table */}
      <div className="glass-panel p-6 rounded-2xl space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2 font-mono">
            <FileText className="w-4 h-4 text-emerald-400" /> Audit Log Trajectory
          </h3>
          <span className="text-xs text-slate-400 font-mono">Showing latest records</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-900/80 uppercase font-mono text-[11px] text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4">Event Type</th>
                <th className="py-3 px-4">Actor</th>
                <th className="py-3 px-4">Prev Record Hash</th>
                <th className="py-3 px-4">Current Hash</th>
                <th className="py-3 px-4">Action Payload</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-mono">
              {auditLogs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-800/40 transition text-[11px]">
                  <td className="py-3 px-4 text-slate-400 whitespace-nowrap">
                    {new Date(log.timestamp).toLocaleTimeString()}
                  </td>
                  <td className="py-3 px-4 font-bold text-emerald-400">
                    {log.event_type}
                  </td>
                  <td className="py-3 px-4 text-slate-300">
                    {log.actor_id}
                  </td>
                  <td className="py-3 px-4 text-slate-500">
                    {log.prev_record_hash.substring(0, 12)}...
                  </td>
                  <td className="py-3 px-4 text-cyan-400 font-bold">
                    {log.current_hash.substring(0, 12)}...
                  </td>
                  <td className="py-3 px-4 max-w-xs truncate text-slate-300">
                    {JSON.stringify(log.action_payload)}
                  </td>
                </tr>
              ))}
              {auditLogs.length === 0 && (
                <tr>
                  <td colSpan="6" className="py-8 text-center text-slate-500 font-mono">
                    No security audit records logged yet.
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
