"use client";

import React, { useEffect, useRef } from 'react';
import * as d3 from 'd3';

interface Node extends d3.SimulationNodeDatum {
    id: string;
    role: string;
    status: string;
    objective: string;
}

interface Edge extends d3.SimulationLinkDatum<Node> {
    source: string;
    target: string;
}

interface MissionGraphProps {
    nodes: Node[];
    edges: Edge[];
}

const MISSION_COLORS: Record<string, string> = {
    DEPLOYING: "#2563EB",
    ACTIVE: "#2563EB",
    SUSPENDED: "#D97706",
    COMPLETED: "#059669",
};

export default function MissionGraph({ nodes, edges }: MissionGraphProps) {
    const svgRef = useRef<SVGSVGElement>(null);

    useEffect(() => {
        if (!svgRef.current || !nodes.length) return;

        const width = svgRef.current.clientWidth;
        const height = svgRef.current.clientHeight;

        const svg = d3.select(svgRef.current);
        svg.selectAll("*").remove();

        const g = svg.append("g");

        svg.call(d3.zoom<SVGSVGElement, unknown>().on("zoom", (event) => {
            g.attr("transform", event.transform);
        }) as any);

        const simulation = d3.forceSimulation<Node>(nodes)
            .force("link", d3.forceLink<Node, Edge>(edges).id(d => d.id).distance(100))
            .force("charge", d3.forceManyBody().strength(-300))
            .force("center", d3.forceCenter(width / 2, height / 2));

        const link = g.append("g")
            .attr("stroke", "var(--border-main)")
            .attr("stroke-width", 1)
            .selectAll("line")
            .data(edges)
            .join("line");

        const node = g.append("g")
            .selectAll("g")
            .data(nodes)
            .join("g")
            .call(d3.drag<SVGGElement, Node>()
                .on("start", dragstarted)
                .on("drag", dragged)
                .on("end", dragended) as any);

        node.append("circle")
            .attr("r", 18)
            .attr("fill", "var(--bg-card)")
            .attr("stroke", d => MISSION_COLORS[d.status] || "var(--text-primary)")
            .attr("stroke-width", 1.5);

        node.append("text")
            .attr("dy", 4)
            .attr("text-anchor", "middle")
            .attr("fill", "var(--text-primary)")
            .attr("font-size", "10px")
            .attr("font-family", "var(--font-mono)")
            .text(d => d.role.substring(0, 1).toUpperCase());

        node.append("text")
            .attr("dy", 32)
            .attr("text-anchor", "middle")
            .attr("fill", "var(--text-secondary)")
            .attr("font-size", "11px")
            .attr("font-weight", "500")
            .text(d => d.role);

        simulation.on("tick", () => {
            link
                .attr("x1", d => (d.source as any).x)
                .attr("y1", d => (d.source as any).y)
                .attr("x2", d => (d.target as any).x)
                .attr("y2", d => (d.target as any).y);

            node
                .attr("transform", d => `translate(${d.x},${d.y})`);
        });

        function dragstarted(event: any) {
            if (!event.active) simulation.alphaTarget(0.3).restart();
            event.subject.fx = event.subject.x;
            event.subject.fy = event.subject.y;
        }

        function dragged(event: any) {
            event.subject.fx = event.x;
            event.subject.fy = event.y;
        }

        function dragended(event: any) {
            if (!event.active) simulation.alphaTarget(0);
            event.subject.fx = null;
            event.subject.fy = null;
        }

        return () => {
            simulation.stop();
        };
    }, [nodes, edges]);

    return (
        <svg
            ref={svgRef}
            width="100%"
            height="100%"
            className="graph-canvas"
            style={{ minHeight: 400, background: 'transparent' }}
        />
    );
}
