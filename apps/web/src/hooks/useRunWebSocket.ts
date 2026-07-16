import { useEffect, useRef, useCallback } from "react";
import { useRunStore } from "@/store/runStore";

export type RunEvent = {
    event_type: string;
    agent_tier?: string;
    payload: Record<string, unknown>;
    timestamp?: string;
};

export function useRunWebSocket(runId: string | null) {
    const wsRef = useRef<WebSocket | null>(null);
    const addEvent = useRunStore((s) => s.addEvent);
    const setRunStatus = useRunStore((s) => s.setRunStatus);
    const setAuthRequest = useRunStore((s) => s.setAuthRequest);

    const connect = useCallback(() => {
        if (!runId) return;

        const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
        const wsUrl = apiUrl.replace(/^http/, "ws");
        const ws = new WebSocket(`${wsUrl}/api/runs/${runId}/ws?token=stub`);
        wsRef.current = ws;

        ws.onopen = () => {
            console.log(`[WS] Connected to run ${runId}`);
        };

        ws.onmessage = (ev) => {
            try {
                const event: RunEvent = JSON.parse(ev.data);
                addEvent(runId, event);

                // Sync status to store
                if (event.event_type === "run_complete") setRunStatus(runId, "DONE");
                if (event.event_type === "run_failed") setRunStatus(runId, "FAILED");
                if (event.event_type === "run_cancelled") setRunStatus(runId, "CANCELLED");
                if (event.event_type === "awaiting_auth") setRunStatus(runId, "AWAITING_AUTH");

                // Auth gate
                if (event.event_type === "auth_required") {
                    setAuthRequest(runId, event.payload as { auth_request_id: string; description: string; action_type: string; tool_name: string });
                }
            } catch {
                // ignore parse errors
            }
        };

        ws.onerror = (err) => {
            console.error("[WS] Error:", err);
        };

        ws.onclose = () => {
            console.log(`[WS] Disconnected from run ${runId}`);
        };
    }, [runId, addEvent, setRunStatus, setAuthRequest]);

    useEffect(() => {
        connect();
        return () => {
            wsRef.current?.close();
        };
    }, [connect]);

    return wsRef;
}
