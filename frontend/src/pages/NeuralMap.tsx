import { useEffect, useRef, useCallback, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";
import { getMindMap, buildMindMap } from "../lib/api";

// ── Types ─────────────────────────────────────────────────────────────────────

interface RawNode {
  id: string;
  label: string;
  type: string;
  url: string;
  summary: string;
}

interface GraphNode extends RawNode {
  x?: number;
  y?: number;
  __bckgDimensions?: [number, number];
}

interface GraphLink {
  source: string | GraphNode;
  target: string | GraphNode;
}

// ── Colour / size maps ────────────────────────────────────────────────────────

const NODE_COLOR: Record<string, string> = {
  root:     "#4f8ef7",
  category: "#a78bfa",
  article:  "#34d399",
  topic:    "#fbbf24",
};

const NODE_GLOW: Record<string, string> = {
  root:     "rgba(79,142,247,0.8)",
  category: "rgba(167,139,250,0.7)",
  article:  "rgba(52,211,153,0.6)",
  topic:    "rgba(251,191,36,0.5)",
};

const NODE_RADIUS: Record<string, number> = {
  root:     20,
  category: 14,
  article:  9,
  topic:    7,
};

const PARTICLE_COLOR: Record<string, string> = {
  root:     "#93c5fd",
  category: "#c4b5fd",
  article:  "#6ee7b7",
  topic:    "#fde68a",
};

// ── Canvas node painter ───────────────────────────────────────────────────────

function paintNode(
  node: GraphNode,
  ctx: CanvasRenderingContext2D,
  globalScale: number,
  selected: boolean,
) {
  const color  = NODE_COLOR[node.type]  ?? "#64748b";
  const glow   = NODE_GLOW[node.type]   ?? "rgba(100,116,139,0.5)";
  const r      = NODE_RADIUS[node.type] ?? 8;
  const cx     = node.x ?? 0;
  const cy     = node.y ?? 0;

  // ── Outer selection ring ──
  if (selected) {
    ctx.beginPath();
    ctx.arc(cx, cy, r + 5, 0, 2 * Math.PI);
    ctx.strokeStyle = "rgba(255,255,255,0.6)";
    ctx.lineWidth   = 1.5;
    ctx.stroke();
  }

  // ── Glow halo (two passes for depth) ──
  ctx.save();
  ctx.shadowColor = glow;
  ctx.shadowBlur  = selected ? 28 : 18;
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, 2 * Math.PI);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.restore();

  // ── Second, tighter glow ──
  ctx.save();
  ctx.shadowColor = glow;
  ctx.shadowBlur  = 8;
  ctx.beginPath();
  ctx.arc(cx, cy, r * 0.7, 0, 2 * Math.PI);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.restore();

  // ── Bright inner core ──
  const gradient = ctx.createRadialGradient(cx - r * 0.25, cy - r * 0.25, 0, cx, cy, r * 0.65);
  gradient.addColorStop(0, "rgba(255,255,255,0.9)");
  gradient.addColorStop(1, "rgba(255,255,255,0)");
  ctx.beginPath();
  ctx.arc(cx, cy, r * 0.65, 0, 2 * Math.PI);
  ctx.fillStyle = gradient;
  ctx.fill();

  // ── Label ──
  const minScale = node.type === "root" ? 0.1 : node.type === "category" ? 0.25 : 0.5;
  if (globalScale >= minScale) {
    const fontSize   = Math.min(12, Math.max(8, 11 / globalScale));
    const labelY     = cy + r + fontSize * 1.2;
    const label      = node.label.length > 22 ? node.label.slice(0, 20) + "…" : node.label;

    ctx.font         = `${node.type === "root" ? "bold " : ""}${fontSize}px -apple-system, sans-serif`;
    ctx.textAlign    = "center";
    ctx.textBaseline = "top";

    // Text shadow
    ctx.shadowColor  = "rgba(0,0,0,0.9)";
    ctx.shadowBlur   = 4;
    ctx.fillStyle    = "rgba(255,255,255,0.92)";
    ctx.fillText(label, cx, labelY);
    ctx.shadowBlur   = 0;
  }

  // Store radius for hit-testing
  node.__bckgDimensions = [r, r];
}

// ── Component ─────────────────────────────────────────────────────────────────

export default function NeuralMapPage() {
  const containerRef = useRef<HTMLDivElement>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const graphRef     = useRef<any>(null);

  const [graphData,  setGraphData]  = useState<{ nodes: GraphNode[]; links: GraphLink[] }>({ nodes: [], links: [] });
  const [selected,   setSelected]   = useState<GraphNode | null>(null);
  const [loading,    setLoading]    = useState(false);
  const [width,      setWidth]      = useState(800);
  const [height,     setHeight]     = useState(600);
  const [, setZoom] = useState(1);

  // ── Responsive canvas sizing ──
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const obs = new ResizeObserver(() => {
      setWidth(el.clientWidth);
      setHeight(el.clientHeight);
    });
    obs.observe(el);
    setWidth(el.clientWidth);
    setHeight(el.clientHeight);
    return () => obs.disconnect();
  }, []);

  // ── Load data ──
  const loadData = useCallback(async () => {
    const data = await getMindMap().catch(() => ({ nodes: [] as RawNode[], edges: [] as { source: string; target: string }[] }));
    if (!data.nodes?.length) return;
    setGraphData({
      nodes: data.nodes as GraphNode[],
      links: data.edges.map((e: { source: string; target: string }) => ({
        source: e.source,
        target: e.target,
      })),
    });
  }, []);

  useEffect(() => { loadData(); }, [loadData]);

  // ── Force tuning after graph mounts ──
  useEffect(() => {
    if (!graphRef.current || !graphData.nodes.length) return;
    const fg = graphRef.current as any;
    fg.d3Force("charge")?.strength(-320);
    fg.d3Force("link")?.distance((link: GraphLink) => {
      const src = link.source as GraphNode;
      const tgt = link.target as GraphNode;
      if (src.type === "root" || tgt.type === "root") return 120;
      if (src.type === "category" || tgt.type === "category") return 90;
      return 60;
    });
    fg.d3Force("center")?.strength(0.05);
  }, [graphData]);

  const handleBuild = async () => {
    setLoading(true);
    await buildMindMap().catch(() => {});
    await loadData();
    setLoading(false);
  };

  const handleNodeClick = useCallback((node: GraphNode) => {
    setSelected((prev) => (prev?.id === node.id ? null : node));
    graphRef.current?.centerAt(node.x, node.y, 600);
    graphRef.current?.zoom(2.5, 600);
  }, []);

  const handleBackgroundClick = useCallback(() => {
    setSelected(null);
  }, []);

  // ── Particle colour follows source node type ──
  const linkParticleColor = useCallback((link: GraphLink) => {
    const src = link.source as GraphNode;
    return PARTICLE_COLOR[src.type] ?? "#94a3b8";
  }, []);

  const linkColor = useCallback((link: GraphLink) => {
    const src = link.source as GraphNode;
    const base = NODE_COLOR[src.type] ?? "#475569";
    return base + "55"; // 33% opacity
  }, []);

  const nodePainter = useCallback(
    (node: GraphNode, ctx: CanvasRenderingContext2D, globalScale: number) => {
      paintNode(node, ctx, globalScale, selected?.id === node.id);
    },
    [selected],
  );

  const nodePointerAreaPaint = useCallback(
    (node: GraphNode, color: string, ctx: CanvasRenderingContext2D) => {
      const r = NODE_RADIUS[node.type] ?? 8;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(node.x ?? 0, node.y ?? 0, r + 4, 0, 2 * Math.PI);
      ctx.fill();
    },
    [],
  );

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* ── Header ── */}
      <div className="page-header" style={{ marginBottom: 12 }}>
        <div>
          <h1 className="page-title">Neural Map</h1>
          <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 2 }}>
            Force-directed graph · {graphData.nodes.length} neurons · {graphData.links.length} synapses
          </div>
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <button className="btn-secondary" style={{ fontSize: 12 }}
            onClick={() => { graphRef.current?.zoomToFit(400, 40); setSelected(null); }}>
            ⊡ Fit
          </button>
          <button className="btn-primary" onClick={handleBuild} disabled={loading}>
            {loading ? <><span className="spinner" /> Crawling…</> : "🔄 Rebuild"}
          </button>
        </div>
      </div>

      {/* ── Legend ── */}
      <div style={{ display: "flex", gap: 16, marginBottom: 12 }}>
        {Object.entries(NODE_COLOR).map(([type, color]) => (
          <div key={type} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12 }}>
            <span style={{
              width: 10, height: 10, borderRadius: "50%",
              background: color,
              boxShadow: `0 0 6px ${color}`,
              display: "inline-block",
            }} />
            {type}
          </div>
        ))}
      </div>

      {/* ── Canvas container + detail panel ── */}
      <div style={{ display: "flex", gap: 16, flex: 1, minHeight: 0 }}>
        <div
          ref={containerRef}
          style={{
            flex: 1,
            border: "1px solid var(--border)",
            borderRadius: "var(--radius)",
            background: "#05050f",
            overflow: "hidden",
            position: "relative",
          }}
        >
          {graphData.nodes.length === 0 ? (
            <div style={{
              position: "absolute", inset: 0, display: "flex",
              alignItems: "center", justifyContent: "center",
              color: "var(--muted)", fontSize: 14,
            }}>
              No data — click Rebuild to crawl the site
            </div>
          ) : (
            <ForceGraph2D<GraphNode, GraphLink>
              ref={graphRef}
              width={width}
              height={height}
              graphData={graphData}
              backgroundColor="#05050f"
              nodeCanvasObject={nodePainter}
              nodePointerAreaPaint={nodePointerAreaPaint}
              nodeLabel={(n) => `${n.label} (${n.type})`}
              onNodeClick={handleNodeClick}
              onBackgroundClick={handleBackgroundClick}
              linkColor={linkColor}
              linkWidth={1}
              linkDirectionalParticles={3}
              linkDirectionalParticleSpeed={0.004}
              linkDirectionalParticleWidth={2.5}
              linkDirectionalParticleColor={linkParticleColor}
              enableNodeDrag
              enableZoomInteraction
              onZoom={({ k }) => setZoom(k)}
              cooldownTicks={120}
              d3AlphaDecay={0.02}
              d3VelocityDecay={0.3}
              warmupTicks={60}
            />
          )}
        </div>

        {/* ── Node detail panel ── */}
        {selected && (
          <div style={{ width: 260, flexShrink: 0 }}>
            <div className="card" style={{ borderColor: NODE_COLOR[selected.type] + "66", height: "100%" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
                <span style={{
                  display: "inline-block",
                  width: 12, height: 12, borderRadius: "50%",
                  background: NODE_COLOR[selected.type],
                  boxShadow: `0 0 8px ${NODE_COLOR[selected.type]}`,
                  marginTop: 3, flexShrink: 0,
                }} />
                <button className="btn-secondary" onClick={() => setSelected(null)}
                  style={{ padding: "2px 8px", fontSize: 11 }}>✕</button>
              </div>
              <h3 style={{ marginBottom: 6, lineHeight: 1.4 }}>{selected.label}</h3>
              <div style={{ fontSize: 11, color: "var(--muted)", marginBottom: 10 }}>
                <span className="badge badge-draft">{selected.type}</span>
              </div>
              {selected.summary && (
                <p style={{ fontSize: 12, color: "var(--muted)", lineHeight: 1.6, marginBottom: 12 }}>
                  {selected.summary}
                </p>
              )}
              {selected.url && (
                <a href={selected.url} target="_blank" rel="noreferrer"
                  style={{ fontSize: 12, wordBreak: "break-all" }}>
                  {selected.url}
                </a>
              )}
              <div style={{ marginTop: 16, paddingTop: 12, borderTop: "1px solid var(--border)", fontSize: 11, color: "var(--muted)" }}>
                Connections: {graphData.links.filter(l => {
                  const sid = typeof l.source === "string" ? l.source : l.source.id;
                  const tid = typeof l.target === "string" ? l.target : l.target.id;
                  return sid === selected.id || tid === selected.id;
                }).length}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* ── Hint ── */}
      <div style={{ marginTop: 8, fontSize: 11, color: "var(--muted)" }}>
        Click a node to inspect · Drag to reposition · Scroll to zoom · Click background to deselect
      </div>
    </div>
  );
}
