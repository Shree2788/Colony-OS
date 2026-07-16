"use client";
import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { AlertCircle, CheckCircle, Loader2, X } from "lucide-react";

interface Toast {
    id: string;
    message: string;
    type: "error" | "loading" | "success";
}

export default function BrandedToaster() {
    const [toasts, setToasts] = useState<Toast[]>([]);

    useEffect(() => {
        const handleToast = (event: any) => {
            const { message, type } = event.detail;
            const id = Math.random().toString(36).substring(2, 9);
            
            // Limit concurrent toasts
            setToasts((prev) => [...prev.slice(-2), { id, message, type }]);

            if (type !== "loading") {
                setTimeout(() => {
                    setToasts((prev) => prev.filter((t) => t.id !== id));
                }, 5000);
            }
        };

        window.addEventListener("branded_toast", handleToast);
        return () => window.removeEventListener("branded_toast", handleToast);
    }, []);

    return (
        <div className="fixed top-6 right-6 z-[9999] flex flex-col gap-4 pointer-events-none max-w-sm w-full">
            <AnimatePresence>
                {toasts.map((toast) => (
                    <motion.div
                        key={toast.id}
                        initial={{ opacity: 0, x: 20, scale: 0.9 }}
                        animate={{ opacity: 1, x: 0, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.9, transition: { duration: 0.2 } }}
                        className="pointer-events-auto relative overflow-hidden bg-white border border-slate-200 p-5 shadow-[0_12px_40px_rgba(0,0,0,0.08)] rounded-2xl flex flex-col gap-3"
                    >
                        {/* Progress line for loading */}
                        {toast.type === "loading" && (
                            <div className="absolute top-0 left-0 w-full h-[2px] bg-white/5">
                                <motion.div 
                                    className="h-full bg-indigo-500"
                                    initial={{ width: "0%" }}
                                    animate={{ width: "100%" }}
                                    transition={{ duration: 7, ease: "linear" }}
                                />
                            </div>
                        )}

                        <div className="flex items-start gap-4">
                            <div className={`p-2 rounded-xl shrink-0 ${
                                toast.type === 'error' ? 'bg-red-500/10 text-red-500' : 
                                toast.type === 'success' ? 'bg-emerald-500/10 text-emerald-500' : 
                                'bg-indigo-500/10 text-indigo-400'
                            }`}>
                                {toast.type === "loading" && <Loader2 className="animate-spin" size={20} />}
                                {toast.type === "error" && <AlertCircle size={20} />}
                                {toast.type === "success" && <CheckCircle size={20} />}
                            </div>
                            
                            <div className="flex-1 pt-0.5">
                                <h4 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-1">
                                    {toast.type === 'error' ? 'System Notification' : toast.type === 'loading' ? 'Processing' : 'Success'}
                                </h4>
                                <p className="text-[13px] font-medium text-slate-700 leading-relaxed">
                                    {toast.message}
                                </p>
                            </div>

                            <button 
                                onClick={() => setToasts(prev => prev.filter(t => t.id !== toast.id))}
                                className="text-slate-600 hover:text-white transition-colors p-1"
                            >
                                <X size={14} />
                            </button>
                        </div>
                    </motion.div>
                ))}
            </AnimatePresence>
        </div>
    );
}
