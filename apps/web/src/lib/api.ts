const MAX_RETRIES = 3;
const RETRY_DELAY = 7000;

export async function apiFetch(endpoint: string, options: RequestInit = {}, retryCount = 0): Promise<any> {
    try {
        const response = await fetch(endpoint, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...options.headers,
            },
        });

        if (response.status === 401) {
            if (typeof window !== "undefined") {
                window.dispatchEvent(new Event("unauthorized_access"));
            }
            return { error: "UNAUTHORIZED_ACCESS" };
        }

        if (response.status === 503 && retryCount < MAX_RETRIES) {
            await new Promise(resolve => setTimeout(resolve, RETRY_DELAY));
            return apiFetch(endpoint, options, retryCount + 1);
        }

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ detail: "System synchronize pending" }));
            const message = errorData.detail || `Error: ${response.status}`;
            
            // Silent Guard: We throw the error for the component to handle, but don't show intrusive overlays.
            throw new Error(message);
        }

        return response.json();
    } catch (error: any) {
        if (error.message === "Failed to fetch") {
            if (typeof window !== "undefined") {
                window.dispatchEvent(new CustomEvent("branded_toast", { 
                    detail: { message: "Connectivity lost. Check Kernel status.", type: "error" } 
                }));
            }
        }
        throw error;
    }
}
