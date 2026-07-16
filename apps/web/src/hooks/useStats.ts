/**
 * Colony.OS — Stats Hook
 * Fetches dashboard statistics from the backend.
 */
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";

export function useStats() {
    return useQuery({
        queryKey: ["stats"],
        queryFn: async () => {
            const agents = await apiFetch("/api/agents");
            const missions = await apiFetch("/api/missions");
            const approvals = await apiFetch("/api/missions/kernel/approvals");

            const activeMissionsCount = (missions.missions || []).filter((m: any) => m.status === "ACTIVE").length;
            const totalMissionsCount = (missions.missions || []).length;

            // Generate mock telemetry based on mission counts for the demo
            return {
                activeMissions: activeMissionsCount,
                fleetSize: (agents.agents || []).length,
                mcpDrivers: "8 Active",
                neuralState: "Ready",
                approvalsPending: (approvals.requests || []).length,
                computeBurn: `$${(totalMissionsCount * 0.15).toFixed(2)}`,
                costSaved: (totalMissionsCount * 45.50).toFixed(2), // $45 saved per task
                hoursSaved: totalMissionsCount * 1.5, // 1.5 hours saved per task
                optimizationLevel: "+34%",
                totalTokens: totalMissionsCount * 12500,
            };
        },
        refetchInterval: 5000, // Refresh every 5s for the War Room
    });
}
