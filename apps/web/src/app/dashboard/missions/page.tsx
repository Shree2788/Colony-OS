"use client";
import React, { useState, useEffect, useRef } from "react";
import { 
    Activity, 
    Brain, 
    Zap, 
    Shield, 
    Terminal, 
    CheckCircle, 
    Cpu,
    ArrowUp,
    MessageSquare,
    Workflow,
    TrendingUp,
    ShieldAlert,
    Clock,
    Search
} from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { motion, AnimatePresence } from "framer-motion";

const AGENTS: Record<string, { role: string; color: string }> = {
    CEO: { role: "Orchestrator", color: "#0F172A" },
    LOGIC: { role: "Execution Specialist", color: "#6366F1" },
    REFLEX: { role: "Observer Mode", color: "#10B981" },
    SYSTEM: { role: "Kernel Core", color: "#94A3B8" },
};

export default function WorkforcePage() {
    const queryClient = useQueryClient();
    const [selectedMissionId, setSelectedMissionId] = useState<string | null>(null);
    const scrollRef = useRef<HTMLDivElement>(null);

    const { data: missionsData } = useQuery({
        queryKey: ["missions"],
        queryFn: () => apiFetch("/api/missions"),
        refetchInterval: 3000,
    });

    const missions = (missionsData?.missions || []) as any[];
    const selectedMission = missions.find((m: any) => m.id === selectedMissionId) || (missions.length > 0 ? missions[0] : null);

    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [selectedMission?.events]);

    const getAgentStyle = (sender: string) => {
        if (sender?.includes("CEO")) return AGENTS.CEO;
        if (sender?.includes("WORKER") || sender?.includes("SPECIALIST")) return AGENTS.LOGIC;
        if (sender?.includes("OBSERVER")) return AGENTS.REFLEX;
        return AGENTS.SYSTEM;
    };

    return (
        <div className="flex flex-col h-[calc(100vh-60px)] bg-slate-50 overflow-hidden">
            
            {/* WORKFORCE NAVIGATION */}
            <div className="bg-white border-b border-slate-200 px-8 py-4 flex items-center justify-between shrink-0">
                <div className="flex items-center gap-4">
                    <div className="w-10 h-10 bg-indigo-600 rounded-xl flex items-center justify-center text-white shadow-lg">
                        <Terminal size={20} />
                    </div>
                    <div>
                        <h1 className="text-xl font-semibold text-slate-800 tracking-tight leading-none mb-1">
                            Mission Workforce
                        </h1>
                        <p className="text-[11px] text-slate-400 font-bold uppercase tracking-widest">
                            Autonomous Operations Live
                        </p>
                    </div>
                </div>

                <div className="flex items-center gap-4">
                    <div className="relative group">
                        <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={14} />
                        <input 
                            type="text" 
                            placeholder="Search missions..." 
                            className="pl-9 pr-4 py-2 bg-slate-50 border border-slate-100 rounded-lg text-xs outline-none focus:border-indigo-400 transition-all w-64"
                        />
                    </div>
                    <div className="w-px h-6 bg-slate-100" />
                    <button className="p-2 text-slate-400 hover:bg-slate-50 rounded-lg transition-all">
                        <Activity size={18} />
                    </button>
                </div>
            </div>

            <div className="flex-1 flex overflow-hidden">
                {/* MISSIONS LIST */}
                <div className="w-80 border-r border-slate-200 bg-white overflow-y-auto">
                    <div className="px-4 py-3 border-b border-slate-50 flex items-center justify-between">
                        <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Active Threads</span>
                        <span className="text-[10px] bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full">{missions.length}</span>
                    </div>
                    <div className="p-2 space-y-1">
                        {missions.map((m: any) => (
                            <button 
                                key={m.id}
                                onClick={() => setSelectedMissionId(m.id)}
                                className={`w-full text-left p-4 rounded-2xl transition-all ${selectedMission?.id === m.id ? 'bg-indigo-50 border border-indigo-100 shadow-sm' : 'hover:bg-slate-50'}`}
                            >
                                <div className="flex justify-between items-start mb-2">
                                    <span className={`text-[9px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-md ${m.status === 'ACTIVE' ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-200 text-slate-600'}`}>
                                        {m.status}
                                    </span>
                                    <span className="text-[9px] text-slate-300 font-mono">#{m.id.slice(0,6)}</span>
                                </div>
                                <div className="text-[13px] font-semibold text-slate-700 truncate mb-1">
                                    {m.objective}
                                </div>
                                <div className="text-[10px] text-slate-400 flex items-center gap-1.5">
                                    <Clock size={10} /> {new Date(m.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                </div>
                            </button>
                        ))}
                    </div>
                </div>

                {/* MISSION VIEW */}
                <div className="flex-1 flex flex-col overflow-hidden">
                    {selectedMission ? (
                        <>
                            {/* MISSION HEADER */}
                            <div className="bg-indigo-600 px-8 py-6 text-white flex justify-between items-center shrink-0">
                                <div className="flex items-center gap-6">
                                    <div>
                                        <h2 className="text-2xl font-serif tracking-tight leading-none mb-2">
                                            {selectedMission.objective}
                                        </h2>
                                        <div className="flex items-center gap-4 text-indigo-200 text-[11px] font-bold tracking-widest uppercase">
                                            <div className="flex items-center gap-1.5 bg-indigo-500/50 px-2 py-1 rounded">
                                                <Zap size={12} /> {selectedMission.totalTokens} Tokens
                                            </div>
                                            <div className="flex items-center gap-1.5 bg-white/10 px-2 py-1 rounded">
                                                <Cpu size={12} /> Dynamic {selectedMission.nodes?.length || 0} Agent Mesh
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                <div className="flex items-center gap-3">
                                    <button className="bg-white/10 hover:bg-white/20 p-2.5 rounded-xl transition-all"><Shield size={20} /></button>
                                    <button className="bg-white/10 hover:bg-white/20 p-2.5 rounded-xl transition-all"><Activity size={20} /></button>
                                </div>
                            </div>

                            <div className="flex-1 grid grid-cols-1 xl:grid-cols-3 overflow-hidden">
                                
                                {/* COL 1: WORKFORCE LAYOUT */}
                                <div className="border-r border-slate-200 flex flex-col bg-slate-50/50">
                                    <div className="px-6 py-5 border-b border-slate-100 flex items-center justify-between">
                                        <h3 className="text-[11px] font-bold text-slate-400 tracking-[0.2em] uppercase flex items-center gap-2">
                                            <Workflow size={14} className="text-indigo-500" />
                                            Agent Workforce
                                        </h3>
                                    </div>
                                    <div className="flex-1 overflow-y-auto p-6 space-y-4 custom-scrollbar">
                                        {selectedMission.nodes?.map((node: any) => (
                                            <motion.div 
                                                initial={{ opacity: 0, x: -10 }}
                                                animate={{ opacity: 1, x: 0 }}
                                                key={node.id} 
                                                className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition-all group"
                                            >
                                                <div className="flex items-center justify-between mb-3">
                                                    <div className="flex items-center gap-2">
                                                        <div className={`w-1.5 h-1.5 rounded-full ${node.status === 'COMPLETED' ? 'bg-emerald-500' : 'bg-indigo-500 animate-pulse'}`} />
                                                        <span className="text-[10px] font-bold text-slate-900 uppercase tracking-widest">{node.role}</span>
                                                    </div>
                                                    <span className="text-[9px] bg-slate-50 text-slate-400 px-2 py-0.5 rounded font-mono group-hover:text-indigo-500 transition-colors uppercase">{node.model}</span>
                                                </div>
                                                <p className="text-xs text-slate-600 leading-relaxed italic mb-3">"{node.objective}"</p>
                                                <div className="flex items-center gap-1.5 pt-3 border-t border-slate-50">
                                                    {node.tools?.map((tool: string) => (
                                                        <span key={tool} className="text-[8px] bg-indigo-50 text-indigo-400 px-1.5 py-0.5 rounded font-bold uppercase tracking-tighter">{tool}</span>
                                                    ))}
                                                </div>
                                            </motion.div>
                                        ))}
                                    </div>
                                </div>

                                {/* COL 2-3: LIVE OPERATIONS LOG */}
                                <div className="xl:col-span-2 flex flex-col bg-white">
                                    <div className="px-8 py-5 border-b border-slate-50 flex items-center justify-between">
                                        <h3 className="text-[11px] font-bold text-slate-400 tracking-[0.2em] uppercase flex items-center gap-2">
                                            <Terminal size={14} className="text-emerald-500" />
                                            Operation Stream (Real-Time)
                                        </h3>
                                        <div className="flex items-center gap-2">
                                            <div className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-pulse" />
                                            <span className="text-[9px] font-bold text-emerald-600 tracking-widest uppercase">Live Telemetry</span>
                                        </div>
                                    </div>
                                    <div 
                                        ref={scrollRef}
                                        className="flex-1 overflow-y-auto p-8 space-y-6 custom-scrollbar bg-[radial-gradient(#f1f5f9_1px,transparent_1px)] [background-size:20px_20px]"
                                    >
                                        {selectedMission.events?.map((event: any, i: number) => {
                                            const agent = getAgentStyle(event.data?.sender || "");
                                            const isSystem = event.lvl === 'info' && (!event.data?.sender || event.data.sender === 'SYSTEM');
                                            
                                            return (
                                                <motion.div 
                                                    initial={{ opacity: 0, y: 10 }}
                                                    animate={{ opacity: 1, y: 0 }}
                                                    key={i} 
                                                    className="flex gap-6"
                                                >
                                                    <div className="flex flex-col items-center pt-1 shrink-0">
                                                        <div className="w-9 h-9 rounded-xl border border-slate-100 bg-white shadow-sm flex items-center justify-center overflow-hidden">
                                                            {isSystem ? <Activity size={18} className="text-slate-300" /> : <div className="w-full h-full" style={{ backgroundColor: agent.color }} />}
                                                        </div>
                                                        <div className="w-px h-full bg-slate-50 mt-4" />
                                                    </div>
                                                    <div className="flex-1 pb-4">
                                                        <div className="flex items-center justify-between mb-2">
                                                            <div className="flex items-center gap-2">
                                                                <span className="text-[10px] font-bold text-slate-900 uppercase tracking-[0.1em]">{isSystem ? "SYSTEM" : agent.role}</span>
                                                                <span className="text-[9px] text-slate-300 font-mono tracking-tighter">{new Date(event.createdAt).toLocaleTimeString([], { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit'})}</span>
                                                            </div>
                                                            {event.data?.sender && (
                                                                <span className="text-[8px] border border-slate-100 bg-slate-50 text-slate-400 px-2 py-0.5 rounded uppercase font-bold tracking-widest">{event.data.sender}</span>
                                                            )}
                                                        </div>
                                                        <div className={`p-4 rounded-2xl text-[13px] leading-relaxed shadow-sm border ${isSystem ? 'bg-slate-50 border-slate-100 text-slate-500 italic' : 'bg-white border-slate-50 text-slate-700'}`}>
                                                            {event.msg}
                                                        </div>
                                                    </div>
                                                </motion.div>
                                            );
                                        })}

                                        {(!selectedMission.events || selectedMission.events.length === 0) && (
                                            <div className="h-full flex flex-col items-center justify-center text-slate-300 gap-4 opacity-50">
                                                <Activity size={48} className="animate-pulse" />
                                                <span className="text-[11px] font-bold uppercase tracking-widest">Awaiting Operation Telemetry...</span>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            </div>
                        </>
                    ) : (
                        <div className="flex-1 flex items-center justify-center bg-slate-50">
                            <div className="max-w-md w-full bg-white p-12 rounded-[40px] shadow-2xl shadow-indigo-100/50 border border-slate-100 text-center">
                                <div className="w-20 h-20 bg-indigo-50 rounded-3xl flex items-center justify-center mx-auto mb-8">
                                    <Activity size={40} className="text-indigo-400" />
                                </div>
                                <h3 className="text-2xl font-serif tracking-tight text-slate-800 mb-4">No Active Workforce</h3>
                                <p className="text-slate-500 text-sm leading-relaxed mb-10">
                                    Your dynamic army is awaiting instructions. Architect a new mission in the Workspace to begin.
                                </p>
                                <button 
                                    onClick={() => window.location.href = '/dashboard'}
                                    className="bg-indigo-600 hover:bg-black text-white px-10 py-4 rounded-2xl text-xs font-bold uppercase tracking-widest transition-all shadow-xl shadow-indigo-600/20 active:scale-95"
                                >
                                    Deploy First Mission
                                </button>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
