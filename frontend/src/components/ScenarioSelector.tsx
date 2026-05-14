import { useEffect, useState } from "react";
import type { Scenario } from "../types";

interface Props {
  connected: boolean;
  running: boolean;
  onStart: (scenarioId: string) => void;
  onStop: () => void;
  scenarioName: string;
}

export default function ScenarioSelector({
  connected,
  running,
  onStart,
  onStop,
  scenarioName,
}: Props) {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [selected, setSelected] = useState("");

  useEffect(() => {
    fetch("/api/scenarios")
      .then((r) => r.json())
      .then((data: Scenario[]) => {
        setScenarios(data);
        if (data.length > 0) setSelected(data[0].id);
      })
      .catch(() => {});
  }, []);

  return (
    <div className="flex items-center gap-3">
      <select
        value={selected}
        onChange={(e) => setSelected(e.target.value)}
        disabled={running}
        className="bg-zinc-800 border border-zinc-700 text-zinc-200 text-sm rounded-lg px-3 py-1.5 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50"
      >
        {scenarios.map((s) => (
          <option key={s.id} value={s.id}>
            {s.name}
          </option>
        ))}
      </select>

      {!running ? (
        <button
          onClick={() => onStart(selected)}
          disabled={!connected || !selected}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 disabled:bg-zinc-700 disabled:text-zinc-500 text-white text-sm font-medium px-4 py-1.5 rounded-lg transition-colors"
        >
          <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor">
            <path
              fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z"
              clipRule="evenodd"
            />
          </svg>
          Start
        </button>
      ) : (
        <button
          onClick={onStop}
          className="flex items-center gap-2 bg-red-600 hover:bg-red-500 text-white text-sm font-medium px-4 py-1.5 rounded-lg transition-colors"
        >
          <svg className="w-4 h-4" viewBox="0 0 20 20" fill="currentColor">
            <path
              fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 001 1h4a1 1 0 001-1V8a1 1 0 00-1-1H8z"
              clipRule="evenodd"
            />
          </svg>
          Stop
        </button>
      )}

      {running && scenarioName && (
        <span className="text-xs text-zinc-400 ml-2">
          Running: {scenarioName}
        </span>
      )}

      <div className="ml-auto flex items-center gap-2">
        <span
          className={`w-2 h-2 rounded-full ${connected ? "bg-emerald-400" : "bg-red-500"}`}
        />
        <span className="text-xs text-zinc-500">
          {connected ? "Connected" : "Disconnected"}
        </span>
      </div>
    </div>
  );
}
