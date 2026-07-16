"use client";
import { useState } from "react";
import { Play, Plus, Clock, CheckCircle, XCircle, AlertTriangle, Eye, ShieldCheck, ShieldAlert } from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import styles from "./page.module.css";

const STATUS_CONFIG: Record<string, { label: string; icon: React.ReactNode; cls: string }> = {
    QUEUED: { label: "Queued", icon: <Clock size={10} />, cls: "badge-queued" },
    RUNNING: { label: "Running", icon: <Play size={10} />, cls: "badge-running" },
    AWAITING_AUTH: { label: "Auth Required", icon: <AlertTriangle size={10} />, cls: "badge-awaiting_auth" },
    DONE: { label: "Done", icon: <CheckCircle size={10} />, cls: "badge-done" },
    FAILED: { label: "Failed", icon: <XCircle size={10} />, cls: "badge-failed" },
    CANCELLED: { label: "Cancelled", icon: <XCircle size={10} />, cls: "badge-cancelled" },
};

function StatusBadge({ status }: { status: string }) {
    const cfg = STATUS_CONFIG[status] ?? STATUS_CONFIG.QUEUED;
    return (
        <span className={`status-badge ${cfg.cls}`}>
            {cfg.icon}
            {cfg.label}
        </span>
    );
}

export default function RunsPage() {
    const queryClient = useQueryClient();
    const { data: runsData, isLoading } = useQuery({
        queryKey: ["runs"],
        queryFn: () => apiFetch("/api/runs"),
        refetchInterval: 3000, // Refresh every 3s for live updates
    });

    const approveMutation = useMutation({
        mutationFn: (runId: string) =>
            apiFetch(`/api/runs/${runId}/approve`, { method: "POST" }),
        onSuccess: () => queryClient.invalidateQueries({ queryKey: ["runs"] }),
    });

    const runs = runsData?.runs || [];
    return (
        <div className={styles.page}>
            <div className="page-header">
                <div>
                    <h1 className="page-title">Agent Runs</h1>
                    <p className="page-subtitle">
                        Live execution log — every CEO Orchestrator task, step by step.
                    </p>
                </div>
                <a href="/dashboard/agents" className="btn btn-primary">
                    <Plus size={14} />
                    New Run
                </a>
            </div>

            {/* Filter bar */}
            <div className={styles.filters}>
                {["All", "Running", "Auth Required", "Done", "Failed"].map((f) => (
                    <button key={f} className={`${styles.filterChip} ${f === "All" ? styles.active : ""}`}>
                        {f}
                    </button>
                ))}
            </div>

            {/* Runs table */}
            <div className="card" style={{ padding: 0, overflow: "hidden" }}>
                {runs.length === 0 ? (
                    <div className="empty-state">
                        <Play size={40} />
                        <p style={{ fontSize: 15, fontWeight: 600, color: "var(--text-secondary)" }}>
                            No runs yet
                        </p>
                        <p>Trigger your first CEO Orchestrator run from the Command Center.</p>
                        <a href="/dashboard" className="btn btn-primary" style={{ marginTop: 8 }}>
                            Go to War Room →
                        </a>
                    </div>
                ) : (
                    <table className="table">
                        <thead>
                            <tr>
                                <th>Task</th>
                                <th>Status</th>
                                <th>Agent</th>
                                <th>Cost</th>
                                <th>Tokens</th>
                                <th>Created</th>
                                <th style={{ textAlign: "right" }}>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {runs.map((run: any) => (
                                <tr key={run.id}>
                                    <td style={{ color: "var(--text-primary)", maxWidth: 280, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                        {run.taskInput}
                                    </td>
                                    <td><StatusBadge status={run.status} /></td>
                                    <td>{run.agentName || "Orchestrator"}</td>
                                    <td style={{ fontFamily: "var(--font-mono)", color: "var(--accent-memory)" }}>
                                        ${run.totalCostUsd?.toFixed(4) || "0.0000"}
                                    </td>
                                    <td style={{ fontFamily: "var(--font-mono)" }}>
                                        {run.totalTokens?.toLocaleString() || 0}
                                    </td>
                                    <td style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                                        {new Date(run.createdAt).toLocaleTimeString()}
                                    </td>
                                    <td style={{ textAlign: "right" }}>
                                        <div style={{ display: "flex", gap: 8, justifyContent: "flex-end" }}>
                                            {run.status === "AWAITING_AUTH" && (
                                                <button
                                                    className="btn btn-primary"
                                                    style={{ padding: "4px 8px", fontSize: 11, background: "var(--status-caution)", borderColor: "var(--status-caution)" }}
                                                    onClick={() => approveMutation.mutate(run.id)}
                                                    disabled={approveMutation.isPending}
                                                >
                                                    <ShieldCheck size={12} />
                                                    Approve
                                                </button>
                                            )}
                                            <a href={`/dashboard/runs/${run.id}`} className="btn btn-ghost" style={{ padding: 4 }}>
                                                <Eye size={14} />
                                            </a>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    );
}
