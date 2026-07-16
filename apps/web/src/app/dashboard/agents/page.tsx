"use client";
import { useState } from "react";
import { Bot, Plus, Cpu, Zap, Brain, Network, Trash2, ExternalLink } from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import styles from "./page.module.css";

const TIER_CONFIG = {
    CEO: { icon: <Brain size={14} />, label: "claude-4-7-opus", color: "var(--accent-ceo)", desc: "Hierarchical planner" },
    WORKER: { icon: <Cpu size={14} />, label: "claude-4-7-sonnet", color: "var(--accent-worker)", desc: "Computer Use executor" },
    ROUTER: { icon: <Network size={14} />, label: "gemini-3.1-flash-lite", color: "var(--accent-router)", desc: "Task triage & routing" },
    MEMORY: { icon: <Zap size={14} />, label: "gemini-3.1-flash-lite", color: "var(--accent-memory)", desc: "CRM memory & recall" },
} as const;

type Tier = keyof typeof TIER_CONFIG;

export default function AgentsPage() {
    const queryClient = useQueryClient();
    const [showForm, setShowForm] = useState(false);
    const [form, setForm] = useState({ name: "", type: "CEO" as Tier });

    // ── Fetch Agents ───────────────────────────────────────────────────────────
    const { data: agentsData, isLoading } = useQuery({
        queryKey: ["agents"],
        queryFn: () => apiFetch("/api/agents"),
    });

    // ── Create Agent ──────────────────────────────────────────────────────────
    const createMutation = useMutation({
        mutationFn: (newAgent: { name: string; type: string; model_tier: string }) =>
            apiFetch("/api/agents", {
                method: "POST",
                body: JSON.stringify(newAgent),
            }),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["agents"] });
            setShowForm(false);
            setForm({ name: "", type: "CEO" as Tier });
        },
    });

    const agents = agentsData?.agents || [];

    return (
        <div className={styles.page}>
            <div className="page-header">
                <div>
                    <h1 className="page-title">Agent Configs</h1>
                    <p className="page-subtitle">
                        Configure your CEO and Worker agents. Each maps to a specific model tier.
                    </p>
                </div>
                <button className="btn btn-primary" onClick={() => setShowForm(true)}>
                    <Plus size={14} />
                    New Agent
                </button>
            </div>

            {/* Model Tier Cards */}
            <div className={styles.tierGrid}>
                {(Object.entries(TIER_CONFIG) as [Tier, typeof TIER_CONFIG[Tier]][]).map(
                    ([tier, cfg]) => (
                        <div key={tier} className={styles.tierCard}>
                            <div className={styles.tierIcon} style={{ color: cfg.color, background: cfg.color + "18" }}>
                                {cfg.icon}
                            </div>
                            <div>
                                <div className={styles.tierName}>{tier}</div>
                                <div className={styles.tierModel}>{cfg.label}</div>
                                <div className={styles.tierDesc}>{cfg.desc}</div>
                            </div>
                        </div>
                    )
                )}
            </div>

            {/* Agent List */}
            {agents.length > 0 ? (
                <div className="card" style={{ padding: 0 }}>
                    <table className="table">
                        <thead>
                            <tr>
                                <th>Name</th>
                                <th>Tier</th>
                                <th>Type</th>
                                <th>Status</th>
                                <th style={{ textAlign: "right" }}>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {agents.map((agent: any) => (
                                <tr key={agent.id}>
                                    <td style={{ fontWeight: 600 }}>{agent.name}</td>
                                    <td>
                                        <div className="status-badge" style={{
                                            background: TIER_CONFIG[agent.modelTier as Tier]?.color + "18",
                                            color: TIER_CONFIG[agent.modelTier as Tier]?.color,
                                            borderColor: TIER_CONFIG[agent.modelTier as Tier]?.color + "33"
                                        }}>
                                            {agent.modelTier}
                                        </div>
                                    </td>
                                    <td>{agent.type}</td>
                                    <td>
                                        <div className="status-badge status-success">Active</div>
                                    </td>
                                    <td style={{ textAlign: "right" }}>
                                        <button className="btn btn-ghost" style={{ padding: 4 }}>
                                            <Trash2 size={14} />
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            ) : !isLoading && (
                <div className="card">
                    <div className="empty-state">
                        <Bot size={40} />
                        <p style={{ fontSize: 15, fontWeight: 600, color: "var(--text-secondary)" }}>
                            No agents configured
                        </p>
                        <p>Create your first CEO agent to start orchestrating tasks.</p>
                        <button
                            className="btn btn-primary"
                            style={{ marginTop: 8 }}
                            onClick={() => setShowForm(true)}
                        >
                            <Plus size={14} /> Create CEO Agent
                        </button>
                    </div>
                </div>
            )}

            {/* Create Form Modal */}
            {showForm && (
                <div className={styles.modalOverlay} onClick={() => setShowForm(false)}>
                    <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
                        <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 24 }}>
                            New Agent Config
                        </h2>

                        <div className={styles.formGroup}>
                            <label className={styles.label}>Agent Name</label>
                            <input
                                className="input"
                                placeholder="e.g. Sales CEO, Slack Worker..."
                                value={form.name}
                                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                            />
                        </div>

                        <div className={styles.formGroup}>
                            <label className={styles.label}>Model Tier</label>
                            <div className={styles.tierSelect}>
                                {(Object.keys(TIER_CONFIG) as Tier[]).map((t) => (
                                    <button
                                        key={t}
                                        className={`${styles.tierBtn} ${form.type === t ? styles.tierBtnActive : ""}`}
                                        style={form.type === t ? { borderColor: TIER_CONFIG[t].color, color: TIER_CONFIG[t].color } : {}}
                                        onClick={() => setForm((f) => ({ ...f, type: t }))}
                                    >
                                        {TIER_CONFIG[t].icon}
                                        {t}
                                    </button>
                                ))}
                            </div>
                            <p className={styles.tierHint}>
                                Model: <code>{TIER_CONFIG[form.type].label}</code>
                            </p>
                        </div>

                        <div className={styles.formActions}>
                            <button className="btn btn-ghost" onClick={() => setShowForm(false)}>
                                Cancel
                            </button>
                            <button
                                className="btn btn-primary"
                                disabled={!form.name.trim()}
                                onClick={() => {
                                    createMutation.mutate({
                                        name: form.name,
                                        type: form.type,
                                        model_tier: form.type, // Mapping type to tier for now
                                    });
                                }}
                            >
                                Create Agent
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
