import { create } from "zustand";
import type { RunEvent } from "@/hooks/useRunWebSocket";

interface AuthRequest {
    auth_request_id: string;
    description: string;
    action_type: string;
    tool_name: string;
}

interface RunState {
    // Events per run
    events: Record<string, RunEvent[]>;
    statuses: Record<string, string>;
    authRequests: Record<string, AuthRequest | null>;
    costAccumulator: Record<string, number>;

    // Actions
    addEvent: (runId: string, event: RunEvent) => void;
    setRunStatus: (runId: string, status: string) => void;
    setAuthRequest: (runId: string, req: AuthRequest | null) => void;
    clearRun: (runId: string) => void;
}

export const useRunStore = create<RunState>((set) => ({
    events: {},
    statuses: {},
    authRequests: {},
    costAccumulator: {},

    addEvent: (runId, event) =>
        set((state) => {
            const existing = state.events[runId] ?? [];
            // Update cost accumulator
            let cost = state.costAccumulator[runId] ?? 0;
            if (event.event_type === "cost_update" && event.payload.total_cost_usd) {
                cost = event.payload.total_cost_usd as number;
            }
            return {
                events: { ...state.events, [runId]: [...existing, event] },
                costAccumulator: { ...state.costAccumulator, [runId]: cost },
            };
        }),

    setRunStatus: (runId, status) =>
        set((state) => ({
            statuses: { ...state.statuses, [runId]: status },
        })),

    setAuthRequest: (runId, req) =>
        set((state) => ({
            authRequests: { ...state.authRequests, [runId]: req },
        })),

    clearRun: (runId) =>
        set((state) => {
            const { [runId]: _e, ...events } = state.events;
            const { [runId]: _s, ...statuses } = state.statuses;
            const { [runId]: _a, ...authRequests } = state.authRequests;
            return { events, statuses, authRequests };
        }),
}));
