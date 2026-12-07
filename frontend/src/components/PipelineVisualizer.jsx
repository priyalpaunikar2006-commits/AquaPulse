import React from 'react';
import { Scissors, Database, GitBranch, Droplets, Loader2 } from 'lucide-react';

const STATUS_BADGE = {
  EXECUTED: 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200',
  SKIPPED: 'bg-slate-100 text-slate-600 ring-1 ring-slate-200',
  BYPASSED: 'bg-amber-50 text-amber-700 ring-1 ring-amber-200',
};

export default function PipelineVisualizer({ trace, loading, mode }) {
  const isNormal = mode === 'normal';
  const s = trace?.stage_states;

  const slimmerState =
    s?.slimmer ||
    (trace ? (isNormal ? 'BYPASSED' : trace.tokens_saved > 0 ? 'EXECUTED' : 'SKIPPED') : null);
  const cacheState =
    s?.cache ||
    (trace ? (isNormal ? 'BYPASSED' : trace.route_taken === 'CACHE_HIT' ? 'EXECUTED' : 'SKIPPED') : null);
  const routerState =
    s?.router ||
    (trace ? (trace.route_taken === 'CACHE_HIT' ? 'BYPASSED' : 'EXECUTED') : null);
  const telemetryState = s?.telemetry || (trace ? 'EXECUTED' : null);

  const stages = [
    {
      id: 'slimmer',
      title: '1. Token Slimmer',
      icon: Scissors,
      state: slimmerState,
      detail: trace
        ? slimmerState === 'BYPASSED'
          ? 'Normal AI mode'
          : trace.tokens_saved > 0
            ? `Trimmed ${trace.tokens_saved} tokens`
            : 'No filler tokens'
        : 'Strips filler words',
    },
    {
      id: 'cache',
      title: '2. Semantic Cache',
      icon: Database,
      state: cacheState,
      detail: trace
        ? trace.route_taken === 'CACHE_HIT'
          ? '0.0 mL compute hit'
          : cacheState === 'BYPASSED'
            ? 'Bypassed (no pollution)'
            : 'Cache miss'
        : 'TF-IDF ≥ 0.88 lookup',
    },
    {
      id: 'router',
      title: '3. Complexity Router',
      icon: GitBranch,
      state: routerState,
      detail: trace
        ? routerState === 'BYPASSED'
          ? 'Skipped on cache hit'
          : `${trace.route_taken} • ${trace.model_used}`
        : 'SLM-Eco vs LLM-Heavy',
    },
    {
      id: 'telemetry',
      title: '4. Water Telemetry',
      icon: Droplets,
      state: telemetryState,
      detail: trace
        ? `${Number(trace.water_actual_ml || 0).toFixed(2)} mL • ${trace.latency_ms} ms`
        : 'kWh × WUE accounting',
    },
  ];

  return (
    <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {stages.map((stage) => {
          const Icon = stage.icon;
          const badgeClass = stage.state ? STATUS_BADGE[stage.state] || STATUS_BADGE.SKIPPED : '';
          return (
            <div
              key={stage.id}
              className={`flex items-center justify-between gap-2 rounded-lg border px-3 py-2 transition-all ${
                loading
                  ? 'border-teal-300 bg-teal-50/40'
                  : stage.state === 'EXECUTED'
                    ? 'border-emerald-200 bg-emerald-50/30'
                    : stage.state === 'BYPASSED'
                      ? 'border-amber-200 bg-amber-50/30'
                      : 'border-slate-100 bg-slate-50/60'
              }`}
            >
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  {loading ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin text-teal-600" />
                  ) : (
                    <Icon className="h-3.5 w-3.5 text-teal-600" />
                  )}
                  <span className="truncate text-xs font-semibold text-slate-800">{stage.title}</span>
                </div>
                <p className="mt-0.5 truncate text-[11px] text-slate-500">{stage.detail}</p>
              </div>
              {stage.state && !loading && (
                <span
                  className={`flex-shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold tracking-wide ${badgeClass}`}
                >
                  {stage.state}
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
