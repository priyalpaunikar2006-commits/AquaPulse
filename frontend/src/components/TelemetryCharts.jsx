import React from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  Tooltip,
  Legend,
} from 'chart.js';
import { Bar, Doughnut } from 'react-chartjs-2';
import { Calendar, Droplets, TrendingUp } from 'lucide-react';

ChartJS.register(CategoryScale, LinearScale, BarElement, ArcElement, Tooltip, Legend);

const PERIODS = [
  { id: 'daily', label: 'Daily' },
  { id: 'weekly', label: 'Weekly' },
  { id: 'monthly', label: 'Monthly' },
  { id: 'yearly', label: 'Yearly' },
];

export default function TelemetryCharts({ totals, recentLogs, rollup, period, onPeriodChange }) {
  const recentSlice = [...(recentLogs || [])].slice(0, 8).reverse();

  const barData = {
    labels: recentSlice.map((log, i) => {
      const text = log.raw_prompt || `Query ${i + 1}`;
      return text.length > 22 ? text.slice(0, 22) + '…' : text;
    }),
    datasets: [
      {
        label: 'Baseline Water (mL)',
        data: recentSlice.map((l) => Number((l.water_baseline_ml || 0).toFixed(3))),
        backgroundColor: 'rgba(148, 163, 184, 0.7)',
        borderRadius: 6,
      },
      {
        label: 'AquaPulse Water (mL)',
        data: recentSlice.map((l) => Number((l.water_actual_ml || 0).toFixed(3))),
        backgroundColor: 'rgba(13, 148, 136, 0.85)',
        borderRadius: 6,
      },
    ],
  };

  const barOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
        labels: { boxWidth: 12, font: { size: 11 } },
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        title: { display: true, text: 'Freshwater (mL)', font: { size: 11 } },
      },
      x: {
        ticks: { font: { size: 10 } },
      },
    },
  };

  const rollupBarData = {
    labels: [`${(period || 'daily').toUpperCase()} Rollup`],
    datasets: [
      {
        label: 'Water Consumed (mL)',
        data: [Number(rollup?.water_consumed_ml || 0)],
        backgroundColor: 'rgba(245, 158, 11, 0.85)',
        borderRadius: 6,
      },
      {
        label: 'Water Saved (mL)',
        data: [Number(rollup?.water_saved_ml || 0)],
        backgroundColor: 'rgba(13, 148, 136, 0.9)',
        borderRadius: 6,
      },
    ],
  };

  const rollupBarOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
        labels: { boxWidth: 12, font: { size: 11 } },
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        title: { display: true, text: 'Freshwater (mL)', font: { size: 11 } },
      },
    },
  };

  const cacheHits = totals?.cache_hits || 0;
  const slmRoutes = totals?.slm_routes || 0;
  const llmRoutes = totals?.llm_routes || 0;

  const doughnutData = {
    labels: ['Cache Hit (0 mL)', 'SLM-Eco Route', 'LLM-Heavy Route'],
    datasets: [
      {
        data: [cacheHits, slmRoutes, llmRoutes],
        backgroundColor: ['#10B981', '#0D9488', '#F59E0B'],
        borderColor: '#ffffff',
        borderWidth: 2,
      },
    ],
  };

  const doughnutOptions = {
    responsive: true,
    maintainAspectRatio: false,
    cutout: '64%',
    plugins: {
      legend: {
        position: 'bottom',
        labels: { boxWidth: 12, font: { size: 11 } },
      },
    },
  };

  return (
    <div className="space-y-6">
      {/* Time-Series Water Rollup (Daily / Weekly / Monthly / Yearly) */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-teal-600" />
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                Time-Series Water Rollup (Consumed vs. Saved)
              </h3>
              <p className="text-xs text-slate-500">
                Aggregated from persisted SQLite logs ({rollup?.query_count || 0} queries • Provenance:{' '}
                <span className="font-semibold uppercase text-teal-700">
                  {rollup?.provenance || 'demo'}
                </span>
                )
              </p>
            </div>
          </div>

          <div className="flex items-center rounded-lg border border-slate-200 bg-slate-100 p-1">
            {PERIODS.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => onPeriodChange(p.id)}
                className={`rounded-md px-3 py-1 text-xs font-semibold transition ${
                  period === p.id
                    ? 'bg-teal-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:col-span-7 lg:grid-cols-2">
            <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
              <div className="flex items-center gap-1 text-[11px] font-medium text-slate-500">
                <Droplets className="h-3.5 w-3.5 text-amber-500" />
                Water Consumed
              </div>
              <div className="mt-1 text-lg font-bold text-slate-900">
                {Number(rollup?.water_consumed_ml || 0).toFixed(2)} mL
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
              <div className="flex items-center gap-1 text-[11px] font-medium text-slate-500">
                <Droplets className="h-3.5 w-3.5 text-teal-600" />
                Water Saved
              </div>
              <div className="mt-1 text-lg font-bold text-teal-700">
                {Number(rollup?.water_saved_ml || 0).toFixed(2)} mL
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
              <div className="flex items-center gap-1 text-[11px] font-medium text-slate-500">
                <TrendingUp className="h-3.5 w-3.5 text-emerald-600" />
                Net Delta (Saved - Used)
              </div>
              <div
                className={`mt-1 text-lg font-bold ${
                  Number(rollup?.net_delta_ml || 0) >= 0 ? 'text-emerald-700' : 'text-amber-700'
                }`}
              >
                {Number(rollup?.net_delta_ml || 0) >= 0 ? '+' : ''}
                {Number(rollup?.net_delta_ml || 0).toFixed(2)} mL
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
              <div className="text-[11px] font-medium text-slate-500">Cost Saved (Demo Rate)</div>
              <div className="mt-1 text-lg font-bold text-emerald-700">
                ${Number(rollup?.cost_saved_usd || 0).toFixed(4)}
              </div>
            </div>
          </div>

          <div className="h-44 lg:col-span-5">
            <Bar data={rollupBarData} options={rollupBarOptions} />
          </div>
        </div>
      </div>

      {/* Existing Per-Query Comparison + Routing Split */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <h3 className="mb-1 text-sm font-semibold text-slate-900">
            Baseline Water vs. AquaPulse Water (Last 8 Queries)
          </h3>
          <p className="mb-4 text-xs text-slate-500">
            Compares unoptimized Heavy-LLM water footprint against AquaPulse Eco-Routing
          </p>
          <div className="h-64">
            <Bar data={barData} options={barOptions} />
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="mb-1 text-sm font-semibold text-slate-900">Routing Split</h3>
          <p className="mb-4 text-xs text-slate-500">
            Distribution across Cache, SLM-Eco, and LLM-Heavy
          </p>
          <div className="h-64">
            <Doughnut data={doughnutData} options={doughnutOptions} />
          </div>
        </div>
      </div>
    </div>
  );
}
