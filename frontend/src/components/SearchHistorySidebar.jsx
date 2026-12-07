import React from 'react';
import { History, Droplets, RotateCcw } from 'lucide-react';

function routeBadge(route) {
  if (route === 'CACHE_HIT') {
    return { label: 'Cache Hit', cls: 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200' };
  }
  if (route === 'SLM-Eco') {
    return { label: 'SLM', cls: 'bg-teal-50 text-teal-700 ring-1 ring-teal-200' };
  }
  return { label: 'LLM', cls: 'bg-amber-50 text-amber-700 ring-1 ring-amber-200' };
}

export default function SearchHistorySidebar({ logs, onSelectPrompt }) {
  const recent = (logs || []).slice(0, 12);

  return (
    <aside className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-center justify-between border-b border-slate-100 pb-2.5">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-teal-600" />
          <h3 className="text-sm font-semibold text-slate-900">Search History</h3>
        </div>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
          {recent.length} recent
        </span>
      </div>

      {recent.length === 0 ? (
        <p className="py-6 text-center text-xs text-slate-400">
          No requests logged yet. Run a prompt to populate history.
        </p>
      ) : (
        <div className="max-h-[620px] space-y-2 overflow-y-auto pr-1">
          {recent.map((log) => {
            const badge = routeBadge(log.route_taken);
            const isMultimodal =
              log.raw_prompt?.startsWith('[Doc:') ||
              log.raw_prompt?.startsWith('[Image:') ||
              log.raw_prompt?.startsWith('[Camera]');
            const cleanPrompt = log.raw_prompt?.replace(/^\[(Doc:[^\]]+|Image:[^\]]+|Camera)\]\s*/, '') || '';

            return (
              <button
                key={log.id}
                type="button"
                onClick={() => onSelectPrompt(cleanPrompt, log.mode)}
                title="Click to reuse this prompt"
                className="group w-full rounded-lg border border-slate-200/80 bg-slate-50/60 p-2.5 text-left transition hover:border-teal-300 hover:bg-teal-50/30"
              >
                <div className="flex items-start justify-between gap-2">
                  <p className="line-clamp-2 text-xs font-medium text-slate-800 group-hover:text-teal-900">
                    {log.raw_prompt}
                  </p>
                  <RotateCcw className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-slate-300 group-hover:text-teal-600" />
                </div>

                <div className="mt-2 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${badge.cls}`}>
                      {badge.label}
                    </span>
                    {isMultimodal && (
                      <span className="rounded bg-slate-200/70 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
                        Media
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-1 text-[11px] text-slate-600">
                    <Droplets className="h-3 w-3 text-teal-600" />
                    <span>{Number(log.water_actual_ml || 0).toFixed(2)} mL</span>
                    {Number(log.water_saved_ml || 0) > 0 && (
                      <span className="font-semibold text-emerald-700">
                        (-{Number(log.water_saved_ml).toFixed(2)})
                      </span>
                    )}
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </aside>
  );
}
