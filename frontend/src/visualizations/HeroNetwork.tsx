import * as d3 from "d3";
import { useEffect, useRef } from "react";
import { api } from "@/lib/api";
import { CATEGORY_COLORS } from "@/lib/palette";

type N = d3.SimulationNodeDatum & { id: string; name: string; r: number; color: string };
type L = d3.SimulationLinkDatum<N> & { w: number };

const FALLBACK = ["Python", "SQL", "AWS", "Docker", "Kubernetes", "React", "RAG", "LLMs", "Spark", "dbt", "Airflow",
  "PyTorch", "Pandas", "Power BI", "Terraform", "Snowflake", "LangChain", "MLOps", "Statistics", "Tableau"];

/** Animated skill network for the landing hero. Uses the live co-occurrence graph when the API is up. */
export default function HeroNetwork() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext("2d")!;
    let raf = 0, alive = true;
    let nodes: N[] = [], links: L[] = [];
    const mouse = { x: -999, y: -999 };
    const pulses: { l: L; t: number; speed: number }[] = [];
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const size = () => {
      const r = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = r.width * dpr; canvas.height = r.height * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      return r;
    };
    let box = size();

    const build = (ns: { id: string; name: string; mentions: number; category: string }[], ls: { source: string; target: string; weight: number }[]) => {
      const max = d3.max(ns, (n) => n.mentions) ?? 1;
      nodes = ns.map((n) => ({ id: n.id, name: n.name, r: 3 + 9 * Math.sqrt(n.mentions / max), color: CATEGORY_COLORS[n.category] ?? "#8b5cf6",
        x: box.width * (0.15 + Math.random() * 0.7), y: box.height * (0.15 + Math.random() * 0.7) }));
      const ids = new Set(nodes.map((n) => n.id));
      links = ls.filter((l) => ids.has(l.source) && ids.has(l.target)).map((l) => ({ source: l.source, target: l.target, w: l.weight })) as L[];
      const sim = d3.forceSimulation(nodes)
        .force("link", d3.forceLink<N, L>(links).id((d) => d.id).distance(70).strength((l) => 0.05 + l.w * 0.3))
        .force("charge", d3.forceManyBody().strength(-90))
        .force("center", d3.forceCenter(box.width / 2, box.height / 2))
        .force("collide", d3.forceCollide<N>().radius((d) => d.r + 14))
        .force("x", d3.forceX(box.width / 2).strength(0.02)).force("y", d3.forceY(box.height / 2).strength(0.04))
        .alphaTarget(reduce ? 0 : 0.012).velocityDecay(0.5);
      sim.on("tick", () => {});
    };

    api<{ nodes: any[]; links: any[] }>("/api/skills/network?max_nodes=46&min_npmi=0.18")
      .then((g) => alive && build(g.nodes, g.links.sort((a, b) => b.weight - a.weight).slice(0, 110)))
      .catch(() => alive && build(FALLBACK.map((n, i) => ({ id: n, name: n, mentions: 100 - i * 4, category: "Generative AI" })),
        FALLBACK.slice(1).map((n, i) => ({ source: FALLBACK[Math.floor(i / 3)], target: n, weight: 0.4 }))));

    const draw = () => {
      ctx.clearRect(0, 0, box.width, box.height);
      for (const n of nodes) {
        const labelRoom = n.r > 6.5 ? n.name.length * 6.4 + 10 : 8;
        n.x = Math.max(n.r + 8, Math.min(box.width - n.r - labelRoom, n.x ?? 0));
        n.y = Math.max(n.r + 14, Math.min(box.height - n.r - 34, n.y ?? 0));
      }
      const near = (n: N) => Math.hypot((n.x ?? 0) - mouse.x, (n.y ?? 0) - mouse.y) < 110;
      for (const l of links) {
        const s = l.source as N, t = l.target as N;
        const hot = near(s) || near(t);
        ctx.strokeStyle = hot ? "rgba(167,139,250,0.45)" : `rgba(148,163,184,${0.05 + l.w * 0.16})`;
        ctx.lineWidth = hot ? 1.2 : 0.8;
        ctx.beginPath(); ctx.moveTo(s.x!, s.y!); ctx.lineTo(t.x!, t.y!); ctx.stroke();
      }
      if (!reduce && links.length && Math.random() < 0.18 && pulses.length < 26)
        pulses.push({ l: links[Math.floor(Math.random() * links.length)], t: 0, speed: 0.006 + Math.random() * 0.01 });
      for (let i = pulses.length - 1; i >= 0; i--) {
        const p = pulses[i]; p.t += p.speed;
        if (p.t >= 1) { pulses.splice(i, 1); continue; }
        const s = p.l.source as N, t = p.l.target as N;
        const x = s.x! + (t.x! - s.x!) * p.t, y = s.y! + (t.y! - s.y!) * p.t;
        const g = ctx.createRadialGradient(x, y, 0, x, y, 6);
        g.addColorStop(0, "rgba(34,211,238,0.95)"); g.addColorStop(1, "rgba(34,211,238,0)");
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill();
      }
      for (const n of nodes) {
        const hot = near(n);
        ctx.fillStyle = n.color;
        ctx.globalAlpha = hot ? 1 : 0.85;
        ctx.beginPath(); ctx.arc(n.x!, n.y!, n.r + (hot ? 1.5 : 0), 0, Math.PI * 2); ctx.fill();
        ctx.globalAlpha = 1;
        ctx.strokeStyle = "#080b14"; ctx.lineWidth = 2; ctx.stroke();
        if (n.r > 6.5 || hot) {
          ctx.font = `${hot ? 600 : 500} 11.5px Inter Variable, sans-serif`;
          ctx.fillStyle = hot ? "#f8fafc" : "rgba(203,213,225,0.75)";
          ctx.fillText(n.name, n.x! + n.r + 5, n.y! + 4);
        }
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    const onMove = (e: MouseEvent) => { const r = canvas.getBoundingClientRect(); mouse.x = e.clientX - r.left; mouse.y = e.clientY - r.top; };
    const onLeave = () => { mouse.x = -999; mouse.y = -999; };
    const onResize = () => { box = size(); };
    canvas.addEventListener("mousemove", onMove); canvas.addEventListener("mouseleave", onLeave); window.addEventListener("resize", onResize);
    return () => { alive = false; cancelAnimationFrame(raf); canvas.removeEventListener("mousemove", onMove); canvas.removeEventListener("mouseleave", onLeave); window.removeEventListener("resize", onResize); };
  }, []);
  return <canvas ref={ref} className="h-full w-full" aria-label="Animated network of related skills" role="img" />;
}
