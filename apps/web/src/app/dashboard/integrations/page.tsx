"use client";
import React, { useState } from "react";
import {
    Search, Mail, Github, Slack, Database, Link2, Key, ArrowRight, X, ShieldCheck
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

// Only showing tools the user actually connects
const TOOL_INTEGRATIONS = [
    { id: "tavily", name: "Tavily Search", desc: "Enables real-time web research and verification.", icon: <Search size={18} />, status: "Not Set" },
    { id: "resend", name: "Resend", desc: "Automate outbound email and notifications.", icon: <Mail size={18} />, status: "Not Set" },
    { id: "github", name: "GitHub", desc: "Autonomous repo management and code review.", icon: <Github size={18} />, status: "Not Set" },
    { id: "slack", name: "Slack", desc: "Receive mission updates and handovers in your team chat.", icon: <Slack size={18} />, status: "Not Set" },
    { id: "notion", name: "Notion", desc: "Sync workforce knowledge with your workspace.", icon: <Database size={18} />, status: "Not Set" },
    { id: "stripe", name: "Stripe", desc: "Financial reconciliation and automated billing audits.", icon: <Link2 size={18} />, status: "Not Set" },
];

function IntegrationCard({ app, onClick }: { app: any; onClick: () => void }) {
    return (
        <motion.div
            whileHover={{ y: -2 }}
            className="bg-white border border-slate-100 rounded-2xl p-5 hover:border-slate-200 hover:shadow-sm transition-all cursor-pointer group"
            onClick={onClick}
        >
            <div className="flex items-start justify-between mb-4">
                <div className="w-10 h-10 bg-slate-50 border border-slate-100 rounded-xl flex items-center justify-center text-slate-400 group-hover:bg-indigo-50 group-hover:text-indigo-600 group-hover:border-indigo-100 transition-colors">
                    {app.icon}
                </div>
                <span className={`text-[9px] font-bold uppercase tracking-widest px-2.5 py-1.5 rounded-full ${
                    app.status === 'Connected' 
                        ? 'bg-emerald-50 text-emerald-600' 
                        : 'bg-slate-50 text-slate-300'
                }`}>
                    {app.status === 'Connected' ? '● Active' : 'Not Connected'}
                </span>
            </div>
            <h3 className="text-sm font-semibold text-slate-900 mb-1">{app.name}</h3>
            <p className="text-xs text-slate-400 leading-relaxed font-medium">{app.desc}</p>
        </motion.div>
    );
}

export default function IntegrationsPage() {
    const [selectedId, setSelectedId] = useState<string | null>(null);
    const selected = TOOL_INTEGRATIONS.find(a => a.id === selectedId);

    return (
        <div className="p-4 sm:p-6 lg:p-10 max-w-6xl mx-auto">
            {/* Header */}
            <div className="mb-10">
                <h1 className="text-2xl font-bold text-slate-900 tracking-tight mb-2">Connected Tools</h1>
                <p className="text-sm text-slate-400 max-w-lg leading-relaxed">
                    Connect your business stack to the workforce. Each connection enables specialized agent actions across your company.
                </p>
            </div>

            {/* Section: Tool Integrations */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-12">
                {TOOL_INTEGRATIONS.map((app) => (
                    <IntegrationCard key={app.id} app={app} onClick={() => setSelectedId(app.id)} />
                ))}
            </div>

            {/* Security Note */}
            <div className="bg-slate-50 rounded-2xl p-6 border border-slate-100 flex items-center gap-4">
                <div className="w-10 h-10 bg-white border border-slate-100 rounded-xl flex items-center justify-center shrink-0">
                    <ShieldCheck size={20} className="text-indigo-600" />
                </div>
                <p className="text-xs text-slate-500 font-medium leading-relaxed">
                    Credentials are encrypted in the Sovereign Vault. Your data is isolated from the reasoning engine and is only decrypted during secure action execution.
                </p>
            </div>

            {/* Config Drawer */}
            <AnimatePresence>
                {selectedId && selected && (
                    <>
                        <motion.div 
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                            onClick={() => setSelectedId(null)}
                            className="fixed inset-0 bg-black/20 backdrop-blur-sm z-[100]"
                        />
                        <motion.div 
                            initial={{ x: "100%" }}
                            animate={{ x: 0 }}
                            exit={{ x: "100%" }}
                            transition={{ type: "spring", damping: 30, stiffness: 300 }}
                            className="fixed right-0 top-0 bottom-0 w-full max-w-md bg-white border-l border-slate-100 z-[101] shadow-2xl flex flex-col"
                        >
                            <div className="flex items-center justify-between p-6 border-b border-slate-50">
                                <h2 className="text-lg font-bold text-slate-900">Configure {selected.name}</h2>
                                <button onClick={() => setSelectedId(null)} className="w-8 h-8 rounded-xl hover:bg-slate-50 flex items-center justify-center transition-colors">
                                    <X size={18} className="text-slate-400" />
                                </button>
                            </div>

                            <div className="flex-1 p-8 space-y-6">
                                <div>
                                    <label className="text-[10px] font-black text-slate-400 uppercase tracking-widest block mb-3">API Secret Key</label>
                                    <div className="flex items-center gap-3 p-4 bg-slate-50 rounded-2xl border border-slate-100 focus-within:border-indigo-200 transition-colors">
                                        <Key size={16} className="text-slate-300 shrink-0" />
                                        <input 
                                            type="password"
                                            placeholder="sk-••••••••••••" 
                                            className="flex-1 bg-transparent border-none focus:ring-0 text-sm outline-none font-mono" 
                                        />
                                    </div>
                                    <p className="text-[10px] text-slate-400 mt-3 font-medium">
                                        Found in your {selected.name} dashboard.
                                    </p>
                                </div>
                            </div>

                            <div className="p-6 border-t border-slate-50">
                                <button className="w-full bg-slate-900 text-white text-xs font-black py-4 rounded-2xl hover:bg-black transition-all flex items-center justify-center gap-2">
                                    Save Connection
                                    <ArrowRight size={16} />
                                </button>
                            </div>
                        </motion.div>
                    </>
                )}
            </AnimatePresence>
        </div>
    );
}
