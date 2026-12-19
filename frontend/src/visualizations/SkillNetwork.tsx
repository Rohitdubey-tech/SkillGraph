import * as d3 from "d3";
import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import { CATEGORY_COLORS } from "@/lib/palette";

export interface GNode {
  id: string; name: string; category: string; mentions: number; share: number; growth: number | null; trend: string | null;
  pagerank: number; degree: number; community: number | null; roles: string[]; level: number;
}
export interface GLink { source: string; target: string; count: number; npmi: number; weight: number; lift: number }
type SN = GNode & d3.SimulationNodeDatum;
type SL = Omit<GLink, "source" | "target"> & { source: SN | string; target: SN | string };

export interface NetworkHandle { focus: (id: string) => void; reset: () => void; zoom: (k: number) => void }

/** D3 force-directed skill co-occurrence graph: zoom/pan, drag, hover and click-to-highlight. */
const SkillNetwork = forwardRef<NetworkHandle, {
  nodes: GNode[]; links: GLink[]; selected: string | null; onSelect: (id: string | null) => void; height?: number;
}>(function SkillNetwork({ nodes, links, selected, onSelect, height = 640 }, handle) {
  const svgRef = useRef<SVGSVGElement>(null);
  const tipRef = useRef<HTMLDivElement>(null);
  const api = useRef<{ focus: (id: string) => void; reset: () => void; zoom: (k: number) => void; highlight: (id: string | null) => void } | null>(null);

  useImperativeHandle(handle, () => ({
    focus: (id) => api.current?.focus(id), reset: () => api.current?.reset(), zoom: (k) => api.current?.zoom(k),
  }));

  useEffect(() => {
    const svg = d3.select(svgRef.current!);
    svg.selectAll("*").remove();
    const width = svgRef.current!.clientWidth || 900;
    const ns: SN[] = nodes.map((n) => ({ ...n }));
    const ls: SL[] = links.map((l) => ({ ...l }));
    const maxM = d3.max(ns, (n) => n.mentions) ?? 1;
    const r = (n: GNode) => 4 + 16 * Math.sqrt(n.mentions / maxM);
    const adj = new Map<string, Set<string>>();
    ls.forEach((l) => {
      const s = String(l.source), t = String(l.target);
      if (!adj.has(s)) adj.set(s, new Set()); if (!adj.has(t)) adj.set(t, new Set());
      adj.get(s)!.add(t); adj.get(t)!.add(s);
    });

    // community regions: each modularity community gets its own anchor on a ring
    const comms = [...new Set(ns.map((n) => n.community ?? -1))];
    const sizes = new Map(comms.map((c) => [c, ns.filter((n) => (n.community ?? -1) === c).length]));
    comms.sort((a, b) => (sizes.get(b) ?? 0) - (sizes.get(a) ?? 0));
    const ring = Math.min(width, height) * 0.3;
    const anchor = new Map(comms.map((c, i) => {
      const a = (2 * Math.PI * i) / comms.length - Math.PI / 2;
      return [c, comms.length === 1 ? [width / 2, height / 2] : [width / 2 + Math.cos(a) * ring * 1.25, height / 2 + Math.sin(a) * ring]];
    }));
    const topLabel = new Set([...ns].sort((a, b) => b.mentions - a.mentions).slice(0, 28).map((n) => n.id));
    const showLabel = (d: SN, k: number) => topLabel.has(d.id) || r(d) * k > 11;

    const root = svg.append("g");
    const linkG = root.append("g").attr("stroke-linecap", "round");
    const nodeG = root.append("g");
    const labelG = root.append("g").attr("pointer-events", "none");

    const link = linkG.selectAll("line").data(ls).join("line")
      .attr("stroke", "#94a3b8").attr("stroke-opacity", (d) => 0.1 + d.weight * 0.4).attr("stroke-width", (d) => 0.6 + d.weight * 3.2);

    const node = nodeG.selectAll<SVGCircleElement, SN>("circle").data(ns).join("circle")
      .attr("r", r).attr("fill", (d) => CATEGORY_COLORS[d.category] ?? "#8b5cf6")
      .attr("stroke", "#080b14").attr("stroke-width", 2).style("cursor", "pointer");

    const label = labelG.selectAll<SVGTextElement, SN>("text").data(ns).join("text")
      .text((d) => d.name).attr("font-size", (d) => (r(d) > 9 ? 12 : 10.5)).attr("font-weight", (d) => (r(d) > 9 ? 600 : 500))
      .attr("fill", "#cbd5e1").attr("dx", (d) => r(d) + 4).attr("dy", 4)
      .attr("opacity", (d) => (showLabel(d, 1) ? 0.92 : 0)).style("paint-order", "stroke").attr("stroke", "#080b14").attr("stroke-width", 3);

    const sim = d3.forceSimulation(ns)
      .force("link", d3.forceLink<SN, SL>(ls as any).id((d) => d.id).distance((l) => 70 - l.weight * 30).strength((l) => 0.03 + l.weight * 0.25))
      .force("charge", d3.forceManyBody<SN>().strength((d) => -60 - r(d) * 9).distanceMax(320))
      .force("collide", d3.forceCollide<SN>().radius((d) => r(d) + 5))
      .force("x", d3.forceX<SN>((d) => anchor.get(d.community ?? -1)![0]).strength(0.13))
      .force("y", d3.forceY<SN>((d) => anchor.get(d.community ?? -1)![1]).strength(0.13));

    sim.on("tick", () => {
      link.attr("x1", (d: any) => d.source.x).attr("y1", (d: any) => d.source.y).attr("x2", (d: any) => d.target.x).attr("y2", (d: any) => d.target.y);
      node.attr("cx", (d) => d.x!).attr("cy", (d) => d.y!);
      label.attr("x", (d) => d.x!).attr("y", (d) => d.y!);
    });

    const zoom = d3.zoom<SVGSVGElement, unknown>().scaleExtent([0.25, 5]).on("zoom", (e) => {
      root.attr("transform", e.transform.toString());
      const k = e.transform.k;
      label.attr("opacity", (d) => (currentFocus ? (d.id === currentFocus || adj.get(currentFocus)?.has(d.id) ? 1 : 0.08) : showLabel(d, k) ? 0.92 : 0));
    });
    svg.call(zoom).on("dblclick.zoom", null);

    let currentFocus: string | null = null;
    const highlight = (id: string | null) => {
      currentFocus = id;
      const nb = id ? adj.get(id) ?? new Set() : null;
      node.transition().duration(220).attr("opacity", (d) => (!nb || d.id === id || nb.has(d.id) ? 1 : 0.12))
        .attr("stroke", (d) => (d.id === id ? "#f8fafc" : "#080b14"));
      link.transition().duration(220)
        .attr("stroke", (d: any) => (id && (d.source.id === id || d.target.id === id) ? "#a78bfa" : "#94a3b8"))
        .attr("stroke-opacity", (d: any) => (!id ? 0.1 + d.weight * 0.4 : d.source.id === id || d.target.id === id ? 0.35 + d.weight * 0.6 : 0.02));
      const k = d3.zoomTransform(svgRef.current!).k;
      label.attr("opacity", (d) => (nb ? (d.id === id || nb.has(d.id) ? 1 : 0.06) : showLabel(d, k) ? 0.92 : 0));
    };

    node.on("click", (e, d) => { e.stopPropagation(); onSelect(d.id); })
      .on("mouseenter", (e, d) => {
        const tip = tipRef.current!;
        tip.style.opacity = "1";
        tip.innerHTML = `<div style="font-weight:600;color:#f8fafc">${d.name}</div>
          <div style="color:#94a3b8;font-size:11.5px">${d.category}</div>
          <div style="margin-top:6px;display:grid;grid-template-columns:auto auto;gap:2px 14px;font-size:12px">
          <span style="color:#94a3b8">Share</span><span>${d.share.toFixed(1)}%</span>
          <span style="color:#94a3b8">Growth</span><span>${d.growth == null ? "—" : `${d.growth >= 0 ? "+" : "−"}${Math.abs(d.growth * 100).toFixed(0)}%`}</span>
          <span style="color:#94a3b8">Connections</span><span>${adj.get(d.id)?.size ?? 0}</span></div>`;
        if (!currentFocus) label.filter((x) => x.id === d.id).attr("opacity", 1);
      })
      .on("mousemove", (e) => {
        const box = svgRef.current!.getBoundingClientRect();
        const tip = tipRef.current!;
        tip.style.left = `${e.clientX - box.left + 14}px`; tip.style.top = `${e.clientY - box.top + 14}px`;
      })
      .on("mouseleave", () => { tipRef.current!.style.opacity = "0"; if (!currentFocus) highlight(null); })
      .call(d3.drag<SVGCircleElement, SN>()
        .on("start", (e, d) => { if (!e.active) sim.alphaTarget(0.25).restart(); d.fx = d.x; d.fy = d.y; })
        .on("drag", (e, d) => { d.fx = e.x; d.fy = e.y; })
        .on("end", (e, d) => { if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }));
    svg.on("click", () => onSelect(null));

    api.current = {
      highlight,
      focus: (id) => {
        const n = ns.find((x) => x.id === id);
        if (!n) return;
        svg.transition().duration(650).call(zoom.transform, d3.zoomIdentity.translate(width / 2, height / 2).scale(1.6).translate(-n.x!, -n.y!));
      },
      reset: () => svg.transition().duration(500).call(zoom.transform, d3.zoomIdentity),
      zoom: (k) => svg.transition().duration(300).call(zoom.scaleBy, k),
    };
    if (selected) setTimeout(() => highlight(selected), 0);
    return () => { sim.stop(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, links, height]);

  useEffect(() => { api.current?.highlight(selected); }, [selected]);

  return (
    <div className="relative">
      <svg ref={svgRef} width="100%" height={height} className="block cursor-grab active:cursor-grabbing" role="img"
        aria-label="Skill co-occurrence network. Use the list on the right or search to explore." />
      <div ref={tipRef} className="pointer-events-none absolute z-10 rounded-lg border border-line-2 bg-[#0f1626]/95 px-3 py-2 text-[12.5px] text-ink opacity-0 shadow-2xl transition-opacity" />
    </div>
  );
});

export default SkillNetwork;
