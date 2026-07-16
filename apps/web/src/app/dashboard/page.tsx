"use client";

import { useEffect, useState, useRef } from "react";
import { 
    Send, 
    Zap, 
    Users, 
    Activity, 
    Layout, 
    Settings, 
    Box, 
    Plus, 
    ArrowUp, 
    Check, 
    Bot, 
    Cpu, 
    Triangle,
    Github,
    ArrowUpRight,
    MessageSquare,
    Search,
    Globe,
    Layers,
    Shield
} from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api, apiFetch } from "@/lib/api";
import { motion, AnimatePresence } from "framer-motion";

export default function WorkspacePage() {
    const [taskInput, setTaskInput] = useState("");
    const [currentMissionId, setCurrentMissionId] = useState<string | null>(null);
    const queryClient = useQueryClient();
    const scrollRef = useRef<HTMLDivElement>(null);

    const { data: missionsData, isLoading } = useQuery({
        queryKey: ["missions"],
        queryFn: () => apiFetch("/api/missions"),
        refetchInterval: 3000,
    });

    const createMission = useMutation({
        mutationFn: (data: { objective: string }) => apiFetch("/api/missions", {
            method: "POST",
            body: JSON.stringify(data),
        }),
        onSuccess: (data) => {
            setCurrentMissionId(data.mission_id);
            setTaskInput("");
            queryClient.invalidateQueries({ queryKey: ["missions"] });
        },
    });

    const startTaskMutation = useMutation({
        mutationFn: (data: { objective: string }) => apiFetch(`/api/missions/${currentMissionId}/refine`, {
            method: "POST",
            body: JSON.stringify({ message: data.objective }),
        }),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ["missions"] });
        },
    });

    const missions = (missionsData?.missions || []) as any[];

    // Find the mission we're currently working with
    const activeMission = missions.find(m => 
        m.id === currentMissionId || 
        ['REFINING', 'ACTIVE', 'SUSPENDED', 'DEPLOYING'].includes(m.status)
    );
    
    const isRefining = activeMission?.status === 'REFINING';
    
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [activeMission?.events]);

    const handleStartMission = async () => {
        if (!taskInput.trim()) return;
        
        if (activeMission && isRefining) {
            try {
                await startTaskMutation.mutateAsync({ objective: taskInput });
                setTaskInput("");
            } catch (e) {
                console.error("Refinement failed", e);
            }
            return;
        }

        try {
            await createMission.mutateAsync({ objective: taskInput });
        } catch (e: any) { 
            console.error(e);
        }
    };

    const handleNewMission = () => {
        setCurrentMissionId(null);
        setTaskInput("");
    };

    const handleDeploy = async () => {
        if (!activeMission) return;
        try {
            await apiFetch(`/api/missions/${activeMission.id}/deploy_final`, { method: 'POST' });
            queryClient.invalidateQueries({ queryKey: ["missions"] });
        } catch (e) {
            console.error("Deployment failed", e);
        }
    };

    return (
        <div className="flex flex-col h-[calc(100vh-60px)] bg-slate-50/50 overflow-hidden">
            
            {/* ── Main Workspace Area ────────────────────────────────────────── */}
            <div className="flex-1 relative overflow-hidden flex flex-col">
                
                {!activeMission ? (
                    /* ── 🌌 CLEAN LANDING STATE (Claude-clone feel) ── */
                    <div className="flex-1 flex flex-col items-center justify-center p-6 bg-white">
                        <div className="w-full max-w-3xl flex flex-col items-center gap-12 -mt-12 animate-in fade-in slide-in-from-bottom-8 duration-1000">
                            
                            {/* Brand Mark */}
                            <div className="relative group">
                                <div className="absolute -inset-1 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-3xl blur opacity-25 group-hover:opacity-50 transition duration-1000 group-hover:duration-200"></div>
                                <div className="relative w-20 h-20 bg-white border border-slate-100 rounded-3xl flex items-center justify-center shadow-xl rotate-3 transform transition-transform group-hover:rotate-0">
                                    <span className="text-slate-900 text-3xl font-bold font-serif italic">C.</span>
                                </div>
                            </div>
                            
                            <div className="text-center space-y-4">
                                <h1 className="text-4xl lg:text-5xl font-serif text-slate-900 leading-tight">
                                    Good evening, Shreepad.
                                </h1>
                                <p className="text-xl text-slate-400 font-light max-w-lg mx-auto leading-relaxed">
                                    Your autonomous workforce is on standby. <br/>
                                    What sovereign mission shall we architect today?
                                </p>
                            </div>

                            {/* Hero Chat Interface */}
                            <div className="w-full bg-white border border-slate-200 rounded-[32px] p-2 pr-4 shadow-2xl shadow-slate-200/40 focus-within:border-slate-300 focus-within:ring-4 focus-within:ring-slate-100 transition-all">
                                <div className="flex items-end gap-3 px-4 py-3">
                                    <textarea 
                                        rows={1}
                                        placeholder="Deploy a full-stack landing page..."
                                        className="flex-1 bg-transparent border-none focus:ring-0 text-xl text-slate-800 placeholder-slate-300 resize-none outline-none py-2"
                                        value={taskInput}
                                        onChange={(e) => {
                                            setTaskInput(e.target.value);
                                            e.target.style.height = 'auto';
                                            e.target.style.height = e.target.scrollHeight + 'px';
                                        }}
                                        onKeyDown={(e) => {
                                            if (e.key === 'Enter' && !e.shiftKey) {
                                                e.preventDefault();
                                                handleStartMission();
                                            }
                                        }}
                                    />
                                    <button 
                                        onClick={handleStartMission}
                                        disabled={!taskInput.trim() || createMission.isPending}
                                        className="w-14 h-14 bg-slate-900 text-white rounded-2xl flex items-center justify-center hover:bg-black disabled:bg-slate-100 disabled:text-slate-300 transition-all active:scale-95 shadow-lg shadow-slate-200"
                                    >
                                        {createMission.isPending ? <Activity size={24} className="animate-spin" /> : <Send size={24} />}
                                    </button>
                                </div>
                            </div>

                            <div className="flex flex-wrap justify-center gap-3">
                                {['Architect a Fintech SaaS', 'Automate Market Intel', 'Build a Private CRM'].map(s => (
                                    <button 
                                        key={s}
                                        onClick={() => setTaskInput(s)}
                                        className="px-5 py-2.5 bg-slate-50 border border-slate-100 hover:border-slate-200 hover:bg-white text-slate-500 text-sm font-medium rounded-full transition-all hover:shadow-sm"
                                    >
                                        {s}
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>
                ) : (
                    /* ── 🚀 INDUSTRIAL DASHBOARD (Active Mission) ── */
                    <div className="flex-1 flex justify-center overflow-hidden bg-white">
                        
                        {/* ── MAIN CENTERED WORKSPACE ── */}
                        <div className="w-full max-w-4xl flex flex-col h-full border-x border-slate-100 shadow-sm relative">
                            
                            {/* Mission Status Header */}
                            <div className="px-8 py-5 border-b border-slate-50 flex items-center justify-between bg-white/80 backdrop-blur-xl sticky top-0 z-20">
                                <div className="flex items-center gap-3">
                                    <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse" />
                                    <h2 className="text-[11px] font-black uppercase tracking-[0.2em] text-slate-400">
                                        {isRefining ? 'Project Refinement' : 'Autonomous Workforce Active'}
                                    </h2>
                                </div>
                                <button 
                                    onClick={handleNewMission}
                                    className="p-2 hover:bg-slate-50 text-slate-400 rounded-lg transition-all"
                                    title="New Project"
                                >
                                    <Plus size={18} />
                                </button>
                            </div>

                            <div className="flex-1 overflow-y-auto w-full" ref={scrollRef}>
                                {isRefining ? (
                                    /* ── Refinement Chat ── */
                                    <div className="p-6 space-y-8">
                                        {activeMission.events?.map((e: any, i: number) => (
                                            <motion.div 
                                                key={i}
                                                initial={{ opacity: 0, y: 10 }}
                                                animate={{ opacity: 1, y: 0 }}
                                                className="flex gap-4 mb-6"
                                            >
                                                <div className={`w-8 h-8 rounded-xl flex-shrink-0 flex items-center justify-center font-bold text-[10px] text-white ${
                                                    e.data?.sender === 'USER' ? 'bg-slate-800' : 'bg-indigo-600 shadow-lg shadow-indigo-200'
                                                }`}>
                                                    {e.data?.sender === 'USER' ? 'U' : 'AI'}
                                                </div>
                                                <div className="flex-1 space-y-1.5 pt-1">
                                                    <div className="font-bold text-[10px] tracking-widest uppercase text-slate-400">
                                                        {e.data?.sender === 'USER' ? 'You' : 'Kernel Architect'}
                                                    </div>
                                                    <div className="text-[15px] text-slate-800 leading-relaxed font-serif">
                                                        {e.msg}
                                                    </div>
                                                    {e.data?.roster && (
                                                        <div className="mt-4 p-4 border border-slate-100 bg-slate-50 rounded-2xl w-full max-w-md space-y-3">
                                                            <div className="text-[10px] font-black uppercase tracking-wider text-slate-500">Proposed Workforce Roster</div>
                                                            <div className="space-y-2">
                                                                {e.data.roster.map((r: any, ri: number) => (
                                                                    <div key={ri} className="flex items-center gap-3 text-xs bg-white p-2 rounded-lg border border-slate-100 shadow-sm">
                                                                        <span className="w-1.5 h-1.5 bg-indigo-500 rounded-full" />
                                                                        <span className="font-bold text-slate-700 w-1/3 truncate">{r.role}</span>
                                                                        <span className="text-slate-400 font-mono text-[10px] bg-slate-50 px-2 py-0.5 rounded">{r.tier}</span>
                                                                    </div>
                                                                ))}
                                                            </div>
                                                        </div>
                                                    )}
                                                </div>
                                            </motion.div>
                                        ))}
                                    </div>
                                ) : (
                                    /* ── Workforce Grid ── */
                                    <div className="p-8">
                                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                            {activeMission.nodes?.map((node: any) => (
                                                <div key={node.id} className="group bg-white border border-slate-100 rounded-[24px] p-5 hover:border-indigo-200 hover:shadow-xl hover:shadow-indigo-50/50 transition-all duration-300">
                                                    <div className="flex items-start justify-between mb-4">
                                                        <div className="w-10 h-10 bg-slate-50 rounded-xl flex items-center justify-center text-slate-400 group-hover:bg-indigo-600 group-hover:text-white transition-colors">
                                                            <Bot size={20} />
                                                        </div>
                                                        <div className={`px-3 py-1 rounded-full text-[9px] font-black tracking-widest uppercase ${
                                                            node.status === 'SUCCESS' ? 'bg-emerald-50 text-emerald-600' : 'bg-blue-50 text-blue-600 animate-pulse'
                                                        }`}>
                                                            {node.status}
                                                        </div>
                                                    </div>
                                                    <h3 className="font-bold text-slate-800 mb-1">{node.role}</h3>
                                                    <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                                                        {node.currentTask || 'Initializing cognitive shell...'}
                                                    </p>
                                                    
                                                    <div className="mt-4 pt-4 border-t border-slate-50 flex items-center gap-2">
                                                        <div className="flex -space-x-1.5">
                                                            <div className="w-5 h-5 rounded-full bg-slate-100 border-2 border-white flex items-center justify-center"><Search size={8} /></div>
                                                            <div className="w-5 h-5 rounded-full bg-slate-100 border-2 border-white flex items-center justify-center"><Globe size={8} /></div>
                                                        </div>
                                                        <span className="text-[10px] font-bold text-slate-300 uppercase tracking-tighter">Tools Ready</span>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                )}
                            </div>

                            {/* PERSISTENT INPUT BAR FOR ACTIVE MISSIONS */}
                            <div className="p-6 border-t border-slate-50 bg-white shadow-[0_-10px_40px_rgba(0,0,0,0.02)] relative z-30">
                                <div className="w-full max-w-4xl mx-auto bg-slate-50 border border-slate-200 rounded-[28px] p-2 flex items-end gap-3 transition-all focus-within:bg-white focus-within:border-slate-300 focus-within:shadow-xl focus-within:shadow-slate-100">
                                    <textarea 
                                        rows={1}
                                        placeholder={isRefining ? "Reply to Kernel Architect..." : "Mission deployed. Monitor workforce or manually instruct..."}
                                        className="flex-1 bg-transparent border-none focus:ring-0 text-[15px] text-slate-800 placeholder-slate-400 resize-none outline-none py-2 px-4"
                                        value={taskInput}
                                        onChange={(e) => {
                                            setTaskInput(e.target.value);
                                            e.target.style.height = 'auto';
                                            e.target.style.height = Math.min(e.target.scrollHeight, 200) + 'px';
                                        }}
                                        onKeyDown={(e) => {
                                            if (e.key === 'Enter' && !e.shiftKey) {
                                                e.preventDefault();
                                                handleStartMission();
                                            }
                                        }}
                                    />
                                    {isRefining ? (
                                        <div className="flex items-center gap-2 pr-1">
                                            <button 
                                                onClick={handleStartMission}
                                                disabled={!taskInput.trim() || startTaskMutation.isPending}
                                                className="w-10 h-10 bg-slate-200 text-slate-600 rounded-xl flex items-center justify-center hover:bg-slate-300 transition-all disabled:opacity-50 active:scale-95"
                                            >
                                                {startTaskMutation.isPending ? <div className="w-5 h-5 border-2 border-slate-500 border-t-transparent rounded-full animate-spin" /> : <Send size={16} />}
                                            </button>
                                            <button 
                                                onClick={handleDeploy}
                                                className="px-5 h-10 bg-indigo-600 text-white text-[10px] font-black uppercase tracking-widest rounded-xl hover:bg-indigo-700 shadow-md shadow-indigo-200 transition-all active:scale-95 whitespace-nowrap"
                                            >
                                                Authorize
                                            </button>
                                        </div>
                                    ) : (
                                        <div className="pr-2">
                                            <button 
                                                onClick={handleStartMission}
                                                disabled={!taskInput.trim() || createMission.isPending}
                                                className="w-10 h-10 bg-slate-900 text-white rounded-xl hover:bg-black transition-all disabled:bg-slate-300 shadow-sm active:scale-95 flex items-center justify-center"
                                            >
                                                {createMission.isPending ? <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" /> : <Send size={16} />}
                                            </button>
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>


                    </div>
                )}
            </div>
        </div>
    );
}
