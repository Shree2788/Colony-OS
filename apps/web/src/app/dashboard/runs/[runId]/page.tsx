"use client";

import { useEffect, useState, useRef } from "react";
import { useParams } from "next/navigation";
import {
    Play,
    ArrowLeft,
    Cpu,
    Zap,
    Brain,
    Clock,
    ShieldAlert,
    CheckCircle,
    Terminal,
    Bot,
    ExternalLink,
    ChevronRight,
    Search
} from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import styles from "./page.module.css";

type Event = {
    type: string;
    node: string;
    message: string;
    content?: any;
    timestamp: string;
};

export default function RunDetailsPage() {
    const { runId } = useParams();
    const queryClient = useQueryClient();
    const [events, setEvents] = useState<Event[]>([]);
    const [wsStatus, setWsStatus] = useState<"connecting" | "open" | "closed">("connecting");
    const scrollRef = useRef<HTMLDivElement>(null);

    // ── Fetch Run Metadata ─────────────────────────────────────────────────────
    const { data: run, isLoading } = useQuery({
        queryKey: ["run", runId],
        queryFn: () => apiFetch(`/api/runs/${runId}`),
        refetchInterval: (query) => (query.state.data?.status === "RUNNING" || query.state.data?.status === "AWAITING_AUTH" ? 5000 : false)
    });

    // ── WebSocket for Live Stream ──────────────────────────────────────────────
    useEffect(() => {
        if (!runId || run?.status !== "RUNNING") return;

        const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
        const wsUrl = `${protocol}//${window.location.host}/api/runs/ws/${runId}`;
        const ws = new WebSocket(wsUrl);

        ws.onopen = () => setWsStatus("open");
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            setEvents((prev) => [...prev, data]);
        };
        ws.onclose = () => setWsStatus("closed");

        return () => ws.close();
    }, [runId, run?.status]);

    // Auto-scroll logic
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [events]);

    const approveMutation = useMutation({
        mutationFn: () => apiFetch(`/api/runs/${runId}/approve`, { method: "POST" }),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["run", runId] });
            setEvents((prev) => [...prev, {
                type: "AUTH_APPROVED",
                node: "UI",
                message: "Authorization granted by User",
                timestamp: new Date().toISOString()
            }]);
        },
    });

    if (isLoading) return <div className="loading-state">Initializing neural link...</div>;
    if (!run) return <div className="error-state">Run not found</div>;

    return (
        <div className={styles.page}>
            <div className={styles.topNav}>
                <a href="/dashboard/runs" className={styles.backBtn}>
                    <ArrowLeft size={14} />
                    Back to Ledger
                </a>
                <div className={styles.runMeta}>
                    <span className={styles.runId}>ID: {runId}</span>
                    <span className={styles.timestamp}>{new Date(run.createdAt).toLocaleString()}</span>
                </div>
            </div>

            <div className={styles.layout}>
                {/* Main: Thought Stream */}
                <div className={styles.main}>
                    <div className={styles.streamHeader}>
                        <div className={styles.streamTitle}>
                            <Terminal size={16} />
                            Live Thought Stream
                            {run.status === "RUNNING" && <span className="live-dot" />}
                        </div>
                        <div className={styles.wsTag} data-status={wsStatus}>
                            {wsStatus === "open" ? "FEED ACTIVE" : "HISTORY VIEW"}
                        </div>
                    </div>

                    <div className={styles.streamContainer} ref={scrollRef}>
                        {/* Initial objective */}
                        <div className={styles.eventItem}>
                            <div className={styles.eventIcon}><Bot size={14} /></div>
                            <div className={styles.eventBody}>
                                <div className={styles.eventHead}>ORCHESTRATOR COMMENCED</div>
                                <div className={styles.objective}>{run.taskInput}</div>
                            </div>
                        </div>

                        {events.map((event, idx) => (
                            <div key={idx} className={styles.eventItem} data-node={event.node} data-lvl={event.type === 'outcome' ? 'outcome' : 'normal'}>
                                <div className={styles.eventIcon}>
                                    {event.node === "router" && <Zap size={14} />}
                                    {event.node === "ceo" && <Brain size={14} />}
                                    {event.node === "worker" && <Cpu size={14} />}
                                    {event.type === "AUTH_APPROVED" && <CheckCircle size={14} />}
                                    {event.type === "outcome" && <CheckCircle size={14} className="text-emerald-500" />}
                                </div>
                                <div className={styles.eventBody}>
                                    <div className={styles.eventHead}>
                                        {event.node?.toUpperCase() || "SYSTEM"} :: {event.type.replace("_", " ")}
                                    </div>
                                    <div className={styles.eventMsg}>{event.message}</div>
                                    {event.content && (
                                        <div className={styles.outcomeArtifact}>
                                            {event.type === 'outcome' ? (
                                                <div className="bg-emerald-50 border border-emerald-100 p-6 rounded-xl space-y-4">
                                                    <h3 className="text-emerald-800 font-serif text-lg">Final Mission Intelligence</h3>
                                                    <div className="prose prose-slate text-sm max-w-none whitespace-pre-wrap">
                                                        {typeof event.content === 'string' ? event.content : (event.content as any).final_artifact}
                                                    </div>
                                                    
                                                    <div className="grid grid-cols-2 gap-4 mt-6 pt-6 border-t border-emerald-100">
                                                        <div>
                                                            <span className="text-[10px] text-emerald-600 uppercase font-bold tracking-widest">Human Labor Saved</span>
                                                            <div className="text-2xl font-serif text-emerald-900">{(event.content as any).human_hours_saved || 0} hrs</div>
                                                        </div>
                                                        <div>
                                                            <span className="text-[10px] text-emerald-600 uppercase font-bold tracking-widest">Labor Cost Saving</span>
                                                            <div className="text-2xl font-serif text-emerald-900">₹{(event.content as any).cost_saving?.toLocaleString() || 0}</div>
                                                        </div>
                                                    </div>
                                                </div>
                                            ) : (
                                                <pre className={styles.eventContent}>
                                                    {JSON.stringify(event.content, null, 2)}
                                                </pre>
                                            )}
                                        </div>
                                    )}
                                </div>
                            </div>
                        ))}

                        {run.status === "AWAITING_AUTH" && (
                            <div className={styles.authGate}>
                                <ShieldAlert size={24} className={styles.authIcon} />
                                <h3>Action Authorization Required</h3>
                                <p>The agent is requesting permission to perform a sensitive operation.</p>
                                <div className={styles.authActions}>
                                    <button
                                        className="btn btn-primary"
                                        onClick={() => approveMutation.mutate()}
                                        disabled={approveMutation.isPending}
                                    >
                                        Approve Action
                                    </button>
                                    <button className="btn btn-ghost">Reject</button>
                                </div>
                            </div>
                        )}

                        {run.status === "DONE" && (
                            <div className={styles.doneMessage}>
                                <CheckCircle size={20} />
                                Objective Accomplished.
                            </div>
                        )}
                    </div>
                </div>

                {/* Sidebar: Run Stats */}
                <div className={styles.sidebar}>
                    <div className="card">
                        <h4 className={styles.sidebarHeader}>Run Diagnostics</h4>
                        <div className={styles.statLine}>
                            <span className={styles.statLabel}>Status</span>
                            <span className={`status-badge badge-${run.status.toLowerCase()}`}>
                                {run.status}
                            </span>
                        </div>
                        <div className={styles.statLine}>
                            <span className={styles.statLabel}>Total Spend</span>
                            <span className={styles.statVal}>${run.totalCostUsd?.toFixed(4) || "0.0000"}</span>
                        </div>
                        <div className={styles.statLine}>
                            <span className={styles.statLabel}>Tokens</span>
                            <span className={styles.statVal}>{run.totalTokens?.toLocaleString() || 0}</span>
                        </div>
                        <div className={styles.statLine}>
                            <span className={styles.statLabel}>Model Fleet</span>
                            <div className={styles.fleetTags}>
                                <span className="tier-ceo">Opus 4.6</span>
                                <span className="tier-worker">Sonnet 4.6</span>
                            </div>
                        </div>
                    </div>

                    <div className="card" style={{ marginTop: 20 }}>
                        <h4 className={styles.sidebarHeader}>Privacy Vault Links</h4>
                        <div className={styles.vaultLink}>
                            <Search size={12} />
                            Memory Check: Intent classified
                        </div>
                        <div className={styles.vaultLink}>
                            <ExternalLink size={12} />
                            CRM Context pulled
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
