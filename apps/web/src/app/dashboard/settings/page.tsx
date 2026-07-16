"use client";
import React, { useState, useEffect } from "react";
import {
    Shield, Zap, CreditCard, Lock, ArrowUpRight, Cpu, BadgeCheck, BookOpen, Fingerprint
} from "lucide-react";
import { apiFetch } from "@/lib/api";

export default function SettingsPage() {
    const [memory, setMemory] = useState<any>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => { fetchMemory(); }, []);

    const fetchMemory = async () => {
        try {
            const data = await apiFetch("/api/memory");
            setMemory(data);
        } catch (e) { console.error(e); }
        finally { setLoading(false); }
    };

    const purgeKnowledge = async () => {
        if (confirm("Purge all workforce knowledge?")) {
            await apiFetch("/api/memory/knowledge", { method: "DELETE" });
            fetchMemory();
        }
    };

    return (
        <div className="p-4 sm:p-6 lg:p-10 max-w-5xl mx-auto">
            {/* Header — clean */}
            <div className="mb-10">
                <h1 className="text-2xl font-bold text-slate-900 tracking-tight mb-2">Settings</h1>
                <p className="text-sm text-slate-400">
                    Manage your workforce security, knowledge base, and subscription.
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* LEFT: Knowledge Base (takes 2 cols on desktop) */}
                <div className="lg:col-span-2 space-y-6">
                    {/* Knowledge Card */}
                    <div className="bg-white border border-slate-100 rounded-2xl overflow-hidden min-h-[400px] flex flex-col">
                        <div className="flex items-center justify-between p-6 border-b border-slate-50 bg-slate-50/50">
                            <div className="flex items-center gap-3">
                                <div className="w-10 h-10 bg-indigo-50 border border-indigo-100 rounded-xl flex items-center justify-center text-indigo-600">
                                    <BookOpen size={20} />
                                </div>
                                <h3 className="text-base font-bold text-slate-900">Workforce Knowledge</h3>
                            </div>
                            <button 
                                onClick={purgeKnowledge}
                                className="text-[10px] font-bold text-red-500 hover:text-red-100 px-4 py-2 rounded-xl bg-red-50 transition-all uppercase tracking-widest"
                            >
                                Purge All
                            </button>
                        </div>
                        <div className="p-8 flex-1">
                            {memory?.knowledge?.length > 0 ? (
                                <div className="space-y-4">
                                    {memory.knowledge.map((fact: string, i: number) => (
                                        <div key={i} className="flex gap-4 group">
                                            <span className="text-indigo-300 font-mono font-black text-xs mt-1 shrink-0">{(i + 1).toString().padStart(2, '0')}</span>
                                            <p className="text-sm text-slate-600 leading-relaxed font-medium group-hover:text-slate-900 transition-colors">{fact}</p>
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <div className="h-full flex flex-col items-center justify-center py-20 gap-4 text-slate-300">
                                    <div className="w-16 h-16 bg-slate-50 rounded-full flex items-center justify-center">
                                        <Zap size={32} className="opacity-20" />
                                    </div>
                                    <div className="text-center">
                                        <p className="text-sm font-bold text-slate-400 mb-1">Knowledge Base Empty</p>
                                        <p className="text-xs font-medium opacity-60">Deploy a mission to start training your workforce.</p>
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>
                </div>

                {/* RIGHT: Security + Subscription */}
                <div className="space-y-6">
                    {/* Action Approvals */}
                    <div className="bg-white border border-slate-100 rounded-2xl p-6 hover:border-slate-200 transition-all">
                        <div className="flex items-center gap-3 mb-4">
                            <div className="w-10 h-10 bg-emerald-50 text-emerald-600 border border-emerald-100 rounded-xl flex items-center justify-center shadow-sm">
                                <BadgeCheck size={20} />
                            </div>
                            <h3 className="text-base font-bold text-slate-900">Action Approvals</h3>
                        </div>
                        <p className="text-xs text-slate-500 leading-relaxed font-medium mb-5">
                            Human-in-the-loop is mandatory for sensitive operations like cross-domain writes or financial authorizations.
                        </p>
                        <div className="flex items-center justify-between p-4 bg-emerald-50/50 rounded-2xl border border-emerald-100/50">
                            <span className="text-[10px] font-black text-emerald-600 uppercase tracking-widest">Active Protection</span>
                            <Shield size={16} className="text-emerald-500" />
                        </div>
                    </div>

                    {/* Subscription */}
                    <div className="bg-slate-900 rounded-3xl p-8 relative overflow-hidden shadow-2xl group cursor-pointer">
                        <div className="absolute top-0 right-0 w-40 h-40 bg-indigo-500/20 blur-[64px] -mr-16 -mt-16 rounded-full group-hover:bg-indigo-500/30 transition-all duration-500" />
                        <div className="relative z-10">
                            <div className="flex items-center gap-2 mb-6">
                                <Zap size={14} className="text-white fill-white" />
                                <span className="text-[10px] font-black text-white/50 uppercase tracking-widest">Colony Pro</span>
                            </div>
                            <h3 className="text-xl font-black text-white mb-2 tracking-tight">Executive Tier</h3>
                            <p className="text-xs text-slate-400 leading-relaxed font-medium mb-8">
                                High-concurrency mission swarms and priority kernel scheduling.
                            </p>
                            <button className="w-full bg-white text-slate-900 text-xs font-black py-4 rounded-2xl hover:bg-slate-50 transition-all flex items-center justify-center gap-2 shadow-xl">
                                UPGRADE NOW
                                <ArrowUpRight size={16} />
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
