import { useState, useEffect, useCallback } from "react";
import {
  ReactFlow, Background, Controls, MiniMap,
  useNodesState, useEdgesState, addEdge,
  type Node, type Edge, type Connection,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { getMindMap, buildMindMap } from "../lib/api";

const TYPE_COLOR: Record<string, string> = {
  root: "#4f8ef7",
  category: "#a78bfa",
  article: "#34d399",
  topic: "#fbbf24",
};

function buildFlowNodes(rawNodes: { id: string; label: string; type: string; url: string; summary: string }[]) {
  return rawNodes.map((n, i) => ({
    id: n.id,
    data: { label: n.label, url: n.url, summary: n.summary },
    position: { x: (i % 6) * 220, y: Math.floor(i / 6) * 140 },
    style: {
      background: TYPE_COLOR[n.type] ?? "#374151",
      color: n.type === "topic" ? "#0f0f0f" : "white",
      border: "none",
      borderRadius: "8px",
      padding: "8px 12px",
      fontSize: "12px",
      fontWeight: n.type === "root" ? 700 : 500,
      maxWidth: "180px",
      cursor: n.url ? "pointer" : "default",
    },
  } satisfies Node));
}

export default function MindMapPage() {
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState<{ label: string; url: string; summary: string } | null>(null);

  const loadMap = useCallback(async () => {
    const data = await getMindMap().catch(() => ({ nodes: [], edges: [] }));
    if (!data.nodes?.length) return;
    setNodes(buildFlowNodes(data.nodes));
    setEdges(
      data.edges.map((e: { source: string; target: string }, i: number) => ({
        id: `e${i}`,
        source: e.source,
        target: e.target,
        style: { stroke: "#2d3748", strokeWidth: 1.5 },
        animated: false,
      }))
    );
  }, [setNodes, setEdges]);

  useEffect(() => { loadMap(); }, [loadMap]);

  const handleBuild = async () => {
    setLoading(true);
    await buildMindMap().catch(() => {});
    await loadMap();
    setLoading(false);
  };

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  );

  const onNodeClick = useCallback((_: React.MouseEvent, node: Node) => {
    setSelected({
      label: String(node.data.label),
      url: String(node.data.url ?? ""),
      summary: String(node.data.summary ?? ""),
    });
  }, []);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Mind Map</h1>
        <button className="btn-primary" onClick={handleBuild} disabled={loading}>
          {loading ? <><span className="spinner" /> Crawling…</> : "🔄 Rebuild from Site"}
        </button>
      </div>

      <div style={{ display: "flex", gap: 12, marginBottom: 10 }}>
        {Object.entries(TYPE_COLOR).map(([type, color]) => (
          <div key={type} style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 12 }}>
            <span style={{ width: 10, height: 10, borderRadius: 3, background: color, display: "inline-block" }} />
            {type}
          </div>
        ))}
      </div>

      <div style={{ height: "calc(100vh - 220px)", border: "1px solid var(--border)", borderRadius: 10, overflow: "hidden" }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeClick={onNodeClick}
          fitView
          style={{ background: "var(--bg)" }}
        >
          <Background color="var(--border)" gap={24} />
          <Controls />
          <MiniMap
            nodeColor={(n) => TYPE_COLOR[(n.style as { background?: string })?.background ?? ""] ?? "#374151"}
            style={{ background: "var(--bg2)" }}
          />
        </ReactFlow>
      </div>

      {selected && (
        <div className="card" style={{ marginTop: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
            <div>
              <h3>{selected.label}</h3>
              {selected.url && (
                <a href={selected.url} target="_blank" rel="noreferrer" style={{ fontSize: 12 }}>
                  {selected.url}
                </a>
              )}
              {selected.summary && (
                <p style={{ marginTop: 8, fontSize: 13, color: "var(--muted)" }}>{selected.summary}</p>
              )}
            </div>
            <button className="btn-secondary" onClick={() => setSelected(null)} style={{ padding: "4px 10px" }}>✕</button>
          </div>
        </div>
      )}
    </div>
  );
}
