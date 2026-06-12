import { create } from "zustand";

type AgentEvent = {
  role: string;
  summary: string;
  output: string;
  score?: number | null;
};

type GateResult = {
  name: string;
  status: "passed" | "failed" | "skipped";
  output: string;
  blocking: boolean;
};

type RunState = {
  filename: string;
  brokenCode: string;
  errorMessage: string;
  testCode: string;
  finalCode: string;
  reasoning: string;
  accepted: boolean;
  gateResults: GateResult[];
  error: string;
  events: AgentEvent[];
  loading: boolean;
  setFilename: (value: string) => void;
  setBrokenCode: (value: string) => void;
  setErrorMessage: (value: string) => void;
  setTestCode: (value: string) => void;
  runPipeline: () => Promise<void>;
};

const WS_URL =
  import.meta.env.VITE_WS_URL?.trim() || "ws://localhost:8000/api/stream";

export const useRunStore = create<RunState>((set, get) => ({
  filename: "target.py",
  brokenCode: "def add(a, b):\n    return a - b\n",
  errorMessage: "Expected 5 but got -1",
  testCode: "from target import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
  finalCode: "",
  reasoning: "",
  accepted: false,
  gateResults: [],
  error: "",
  events: [],
  loading: false,
  setFilename: (value) => set({ filename: value }),
  setBrokenCode: (value) => set({ brokenCode: value }),
  setErrorMessage: (value) => set({ errorMessage: value }),
  setTestCode: (value) => set({ testCode: value }),
  runPipeline: async () => {
    set({
      loading: true,
      events: [],
      finalCode: "",
      reasoning: "",
      gateResults: [],
      error: "",
    });
    
    // We wrap WebSocket in a promise, but we handle message events reactively
    const ws = new WebSocket(WS_URL);

    await new Promise<void>((resolve, reject) => {
      ws.onopen = () => {
        ws.send(
          JSON.stringify({
            filename: get().filename,
            language: "python",
            broken_code: get().brokenCode,
            error_message: get().errorMessage,
            test_code: get().testCode,
          })
        );
      };

      ws.onmessage = (ev) => {
        const payload = JSON.parse(ev.data);
        if (payload.type === "agent_event") {
          set((s) => ({ events: [...s.events, payload] }));
        }

        if (payload.type === "done") {
          set({
            finalCode: payload.final_code,
            reasoning: payload.reasoning ?? "No reasoning returned.",
            accepted: payload.accepted,
            gateResults: payload.gate_results ?? [],
            loading: false,
          });
          ws.close();
          resolve();
        }
      };

      ws.onerror = () => {
        set({ loading: false, error: "WebSocket connection error. Make sure backend is running." });
        reject(new Error("WebSocket error"));
      };
    });
  },
}));
