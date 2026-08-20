import React, { useState, useMemo } from 'react';
import { Network, RefreshCw, AlertCircle, Zap, Shield, ArrowRight, Info } from 'lucide-react';

export default function MuleGraphView({ graphData, onRefresh }) {
  const [selectedNode, setSelectedNode] = useState(null);
  const [roleFilter, setRoleFilter] = useState('ALL');

  // Compute node layouts in SVG space
  const layoutNodes = useMemo(() => {
    if (!graphData || !graphData.nodes) return [];
    
    const filteredNodes = graphData.nodes.filter(n => roleFilter === 'ALL' || n.role === roleFilter);
    const count = filteredNodes.length;
    if (count === 0) return [];

    const width = 800;
    const height = 500;
    const centerX = width / 2;
    const centerY = height / 2;

    // Arrange nodes by layer/role:
    // BOT_FARM on left circle, MULE in middle, RMT_HUB on right, PLAYER in top/bottom
    return filteredNodes.map((node, i) => {
      let x, y;
      if (node.role === 'BOT_FARM') {
        const idx = i % 6;
        x = 120 + (idx % 2) * 60;
        y = 100 + idx * 60;
      } else if (node.role === 'MULE') {
        x = 400 + (i % 2) * 50;
        y = 180 + (i % 3) * 100;
      } else if (node.role === 'RMT_HUB') {
        x = 680;
        y = centerY;
      } else {
        const angle = (i / count) * 2 * Math.PI;
        x = centerX + Math.cos(angle) * 200;
        y = centerY + Math.sin(angle) * 180;
      }
      return { ...node, x, y };
    });
  }, [graphData, roleFilter]);

  const nodeMap = useMemo(() => {
    const map = {};
    layoutNodes.forEach(n => { map[n.id] = n; });
    return map;
  }, [layoutNodes]);

  const layoutEdges = useMemo(() => {
    if (!graphData || !graphData.edges) return [];
    return graphData.edges
      .map(edge => ({
        ...edge,
        sourceNode: nodeMap[edge.source],
        targetNode: nodeMap[edge.target]
      }))
      .filter(e => e.sourceNode && e.targetNode);
  }, [graphData, nodeMap]);

  if (!graphData) {
    return (
      <div className="flex items-center justify-center p-12 glass-panel rounded-2xl">
        <RefreshCw className="w-8 h-8 text-cyan-400 animate-spin mr-3" />
        <span className="text-slate-300 font-mono">Building Directed Mule Topology Graph...</span>
      </div>
    );
  }

  const getNodeColor = (node) => {
    if (node.risk_status === 'QUARANTINED') return '#f43f5e'; // Rose
    if (node.risk_status === 'SUSPICIOUS') return '#f59e0b'; // Amber
    if (node.role === 'RMT_HUB') return '#e11d48';
    if (node.role === 'MULE') return '#ea580c';
    if (node.role === 'BOT_FARM') return '#a855f7';
    return '#06b6d4'; // Cyan
  };

  return (
    <div className="space-y-6">
      {/* Control & Header Panel */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 glass-panel p-5 rounded-2xl border-l-4 border-l-purple-500">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
            <Network className="w-5 h-5 text-purple-400" /> Mule Account Network Topology Graph
          </h2>
          <p className="text-xs text-slate-400 mt-1">Directed graph traversal measuring in-degree/out-degree ratios & central hub wealth accumulation.</p>
        </div>

        <div className="flex items-center space-x-3">
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="bg-slate-900 text-slate-200 text-xs px-3 py-2 rounded-xl border border-slate-700 font-mono"
          >
            <option value="ALL">All Account Roles</option>
            <option value="BOT_FARM">Bot Farm Nodes</option>
            <option value="MULE">Wealth Mules</option>
            <option value="RMT_HUB">RMT Hubs</option>
            <option value="PLAYER">Regular Players</option>
          </select>

          <button
            onClick={onRefresh}
            className="flex items-center gap-2 bg-purple-600/30 hover:bg-purple-600/50 text-purple-300 border border-purple-500/40 px-4 py-2 rounded-xl text-xs font-semibold transition"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Re-cluster Graph
          </button>
        </div>
      </div>

      {/* Graph Display Area & Node Inspector */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* SVG Canvas (Left 2 cols) */}
        <div className="lg:col-span-2 glass-panel p-4 rounded-2xl relative min-h-[520px] flex flex-col justify-between overflow-hidden">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-2 font-mono">
            <div className="flex items-center space-x-4">
              <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-purple-500 inline-block"></span> Bot Farm</span>
              <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-orange-500 inline-block"></span> Mule</span>
              <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-rose-600 inline-block"></span> RMT Hub</span>
              <span className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-cyan-500 inline-block"></span> Player</span>
            </div>
            <span>Nodes: {layoutNodes.length} | Edges: {layoutEdges.length}</span>
          </div>

          <svg className="w-full h-[460px] bg-slate-950/60 rounded-xl border border-slate-800/80 cursor-grab active:cursor-grabbing">
            <defs>
              <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="22" refY="3.5" orient="auto">
                <polygon points="0 0, 10 3.5, 0 7" fill="#64748b" />
              </marker>
              <marker id="arrowhead-danger" markerWidth="10" markerHeight="7" refX="22" refY="3.5" orient="auto">
                <polygon points="0 0, 10 3.5, 0 7" fill="#f43f5e" />
              </marker>
            </defs>

            {/* Edges */}
            {layoutEdges.map((edge, idx) => {
              const isDanger = edge.max_risk_score >= 0.70;
              return (
                <g key={idx}>
                  <line
                    x1={edge.sourceNode.x}
                    y1={edge.sourceNode.y}
                    x2={edge.targetNode.x}
                    y2={edge.targetNode.y}
                    stroke={isDanger ? '#f43f5e' : '#475569'}
                    strokeWidth={Math.min(Math.max(edge.amount / 15000, 1.5), 6)}
                    strokeDasharray={isDanger ? '4 2' : 'none'}
                    markerEnd={isDanger ? 'url(#arrowhead-danger)' : 'url(#arrowhead)'}
                    opacity={0.75}
                  />
                  {/* Amount Badge on Edge */}
                  <text
                    x={(edge.sourceNode.x + edge.targetNode.x) / 2}
                    y={(edge.sourceNode.y + edge.targetNode.y) / 2 - 6}
                    fill={isDanger ? '#fecdd3' : '#94a3b8'}
                    fontSize="9"
                    fontFamily="monospace"
                    textAnchor="middle"
                  >
                    {Math.round(edge.amount).toLocaleString()} G
                  </text>
                </g>
              );
            })}

            {/* Nodes */}
            {layoutNodes.map((node) => {
              const color = getNodeColor(node);
              const isSelected = selectedNode && selectedNode.id === node.id;
              const radius = node.role === 'RMT_HUB' ? 24 : node.role === 'MULE' ? 20 : 16;

              return (
                <g
                  key={node.id}
                  transform={`translate(${node.x}, ${node.y})`}
                  onClick={() => setSelectedNode(node)}
                  className="cursor-pointer transition hover:opacity-90"
                >
                  {/* Glow circle */}
                  <circle
                    r={radius + (isSelected ? 6 : 2)}
                    fill={color}
                    opacity={isSelected ? 0.4 : 0.15}
                  />
                  {/* Outer ring */}
                  <circle
                    r={radius}
                    fill="#0f172a"
                    stroke={color}
                    strokeWidth={isSelected ? 3.5 : 2}
                  />
                  {/* Label inside node */}
                  <text
                    y="3.5"
                    fill="#ffffff"
                    fontSize={node.role === 'RMT_HUB' ? '10' : '9'}
                    fontWeight="bold"
                    fontFamily="monospace"
                    textAnchor="middle"
                  >
                    {node.username.substring(0, 5)}
                  </text>

                  {/* Username below */}
                  <text
                    y={radius + 14}
                    fill="#e2e8f0"
                    fontSize="10"
                    fontFamily="sans-serif"
                    textAnchor="middle"
                  >
                    {node.username}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Selected Node Details (Right Col) */}
        <div className="glass-panel p-6 rounded-2xl space-y-5">
          <h3 className="text-sm font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
            <Info className="w-4 h-4 text-purple-400" /> Account Graph Inspector
          </h3>

          {selectedNode ? (
            <div className="space-y-4">
              <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-lg font-bold text-white">{selectedNode.username}</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                    selectedNode.risk_status === 'QUARANTINED' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40' :
                    selectedNode.risk_status === 'SUSPICIOUS' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/40' :
                    'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                  }`}>
                    {selectedNode.risk_status}
                  </span>
                </div>
                <div className="text-xs text-slate-400 font-mono">
                  Role: <span className="text-purple-300 font-semibold">{selectedNode.role}</span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs font-mono">
                <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Risk Score</span>
                  <span className="text-lg font-bold text-rose-400">{selectedNode.risk_score}</span>
                </div>
                <div className="bg-slate-900/60 p-3 rounded-lg border border-slate-800">
                  <span className="text-slate-400 block text-[10px]">Gold Balance</span>
                  <span className="text-lg font-bold text-amber-400">{selectedNode.gold_balance.toLocaleString()} G</span>
                </div>
              </div>

              <div className="space-y-2 text-xs">
                <div className="flex justify-between py-1.5 border-b border-slate-800 text-slate-300">
                  <span className="text-slate-400">UUID:</span>
                  <span className="font-mono text-[11px]">{selectedNode.id}</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-slate-800 text-slate-300">
                  <span className="text-slate-400">Account Role Classification:</span>
                  <span className="font-semibold text-purple-400">{selectedNode.role}</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-slate-800 text-slate-300">
                  <span className="text-slate-400">Is Flagged by Engine:</span>
                  <span className={selectedNode.is_flagged ? "text-rose-400 font-bold" : "text-emerald-400"}>
                    {selectedNode.is_flagged ? "YES (FLAGGED)" : "NO"}
                  </span>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center p-8 text-center text-slate-500 space-y-2">
              <Network className="w-10 h-10 opacity-30" />
              <p className="text-xs">Click on any node in the topology graph to inspect directed transfer relationships and risk state.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
