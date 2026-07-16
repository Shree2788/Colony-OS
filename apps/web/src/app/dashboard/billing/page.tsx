"use client";

import { Check, ArrowRight, Clock, Cpu, Server } from "lucide-react";
import { motion } from "framer-motion";

const PLANS = [
    {
        id: "FREE",
        name: "Discovery",
        price: "₹0",
        period: "/mo",
        description: "Experience the Sovereign Kernel.",
        features: [
            "3 Missions per day",
            "1 CEO Architect",
            "Level 1 Priority Routing",
            "Local Memory Engine"
        ],
        btnLabel: "Current Plan",
        active: true,
        bestFor: "Individual"
    },
    {
        id: "STARTER",
        name: "Starter",
        price: "₹2,499",
        period: "/mo",
        description: "Perfect for freelancers and solopreneurs.",
        features: [
            "50 Missions per day",
            "3 Tool Integrations",
            "Priority Flash Routing",
            "Email Support",
            "Standard Compute Priority"
        ],
        btnLabel: "Upgrade to Starter",
        recommended: false,
        bestFor: "Professional"
    },
    {
        id: "PRO",
        name: "Professional",
        price: "₹7,999",
        period: "/mo",
        description: "The AI Operations standard for SMBs.",
        features: [
            "Unlimited Missions",
            "Unlimited Tool Access",
            "Elite Reasoning (CEO Model)",
            "Dedicated Node Priority",
            "Advanced Mission Templates",
            "Priority Support"
        ],
        btnLabel: "Go Professional",
        recommended: true,
        bestFor: "Enterprise"
    }
];

export default function BillingPage() {
    return (
        <div className="p-4 sm:p-6 lg:p-10 max-w-6xl mx-auto">
            {/* Header */}
            <div className="mb-10 text-center sm:text-left">
                <h1 className="text-2xl font-bold text-slate-900 tracking-tight mb-2">Subscription & Resources</h1>
                <p className="text-slate-500 text-sm max-w-xl leading-relaxed">
                    Manage your workforce capacity and scaling. Upgrade to unlock elite reasoning models and unlimited specialized nodes.
                </p>
            </div>

            {/* Stats Overview */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-12">
                <div className="bg-white border border-slate-100 rounded-2xl p-6 hover:shadow-sm transition-all group">
                    <div className="flex items-center gap-2 text-slate-400 text-[10px] font-bold uppercase tracking-widest mb-4 group-hover:text-indigo-500 transition-colors">
                        <Cpu size={14} />
                        Active Agents
                    </div>
                    <div className="text-3xl font-bold text-slate-900 tracking-tight mb-1">12</div>
                    <div className="text-xs text-slate-400">Nodes assigned to your tenant</div>
                </div>

                <div className="bg-white border border-slate-100 rounded-2xl p-6 hover:shadow-sm transition-all group">
                    <div className="flex items-center gap-2 text-slate-400 text-[10px] font-bold uppercase tracking-widest mb-4 group-hover:text-indigo-500 transition-colors">
                        <Clock size={14} />
                        Operational Time
                    </div>
                    <div className="text-3xl font-bold text-slate-900 tracking-tight mb-1">14h 22m</div>
                    <div className="text-xs text-slate-400">Total workforce compute this month</div>
                </div>

                <div className="bg-slate-900 rounded-2xl p-6 shadow-xl relative overflow-hidden group">
                    <div className="relative z-10 text-white/50 text-[10px] font-bold uppercase tracking-widest mb-4 flex items-center gap-2 group-hover:text-white transition-colors">
                        <Server size={14} />
                        Data Infrastructure
                    </div>
                    <div className="relative z-10 text-3xl font-bold text-white tracking-tight mb-1">Private</div>
                    <div className="relative z-10 text-xs text-white/60">Memory stored in Sovereign Vault</div>
                    <div className="absolute top-0 right-0 w-32 h-32 bg-indigo-500/10 blur-3xl rounded-full translate-x-10 -translate-y-10" />
                </div>
            </div>

            {/* Plan Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-16">
                {PLANS.map((plan) => (
                    <motion.div 
                        key={plan.id}
                        whileHover={{ y: -4 }}
                        className={`bg-white border rounded-3xl p-8 flex flex-col relative transition-all ${
                            plan.recommended 
                                ? 'border-slate-900 shadow-2xl ring-1 ring-slate-900' 
                                : 'border-slate-100'
                        }`}
                    >
                        {plan.recommended && (
                            <div className="absolute top-0 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-slate-900 text-white text-[10px] font-black uppercase tracking-widest px-4 py-1.5 rounded-full">
                                RECOMMENDED
                            </div>
                        )}
                        <div className="mb-6">
                            <span className="text-[10px] font-black uppercase tracking-widest text-indigo-500 mb-2 block">{plan.bestFor}</span>
                            <h3 className="text-xl font-bold text-slate-900 mb-1">{plan.name}</h3>
                            <div className="flex items-baseline gap-1 mb-2">
                                <span className="text-4xl font-black text-slate-900 tracking-tighter">{plan.price}</span>
                                <span className="text-slate-400 text-sm">{plan.period}</span>
                            </div>
                            <p className="text-xs text-slate-400 leading-relaxed">{plan.description}</p>
                        </div>

                        <ul className="space-y-4 mb-10 flex-1">
                            {plan.features.map((feature, i) => (
                                <li key={i} className="flex items-start gap-3">
                                    <div className={`mt-0.5 w-4 h-4 rounded-full flex items-center justify-center shrink-0 ${
                                        plan.recommended ? 'bg-indigo-100 text-indigo-600' : 'bg-slate-50 text-slate-300'
                                    }`}>
                                        <Check size={10} strokeWidth={3} />
                                    </div>
                                    <span className="text-xs text-slate-600 font-medium leading-tight">{feature}</span>
                                </li>
                            ))}
                        </ul>

                        <button className={`w-full py-4 rounded-2xl text-xs font-black transition-all flex items-center justify-center gap-2 ${
                            plan.recommended 
                                ? 'bg-slate-900 text-white hover:bg-black' 
                                : 'bg-slate-50 text-slate-900 hover:bg-slate-100'
                        }`}>
                            {plan.btnLabel}
                            {!plan.active && <ArrowRight size={14} />}
                        </button>
                    </motion.div>
                ))}
            </div>
            
        </div>
    );
}
