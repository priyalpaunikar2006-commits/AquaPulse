import React, { useEffect, useState, useCallback, useRef } from 'react';
import {
  Droplets,
  DollarSign,
  Zap,
  Sparkles,
  BarChart3,
  Play,
  Info,
  X,
  Leaf,
  MapPin,
  Cpu,
  RefreshCw,
  Paperclip,
  Camera,
  FileText,
  Image as ImageIcon,
  Receipt,
  Wand2,
} from 'lucide-react';
import PipelineVisualizer from './components/PipelineVisualizer.jsx';
import TelemetryCharts from './components/TelemetryCharts.jsx';
import SearchHistorySidebar from './components/SearchHistorySidebar.jsx';

const API_BASE = import.meta.env.VITE_API_URL || '';

const PRESETS = [
  { label: 'What is photosynthesis?', tag: 'Cache / Simple', prompt: 'What is photosynthesis?' },
  { label: 'Write a sick leave email', tag: 'SLM Route', prompt: 'Write a sick leave email for tomorrow' },
  {
    label: 'Debug a recursive SQL CTE query',
    tag: 'LLM Route',
    prompt: 'Debug a recursive SQL CTE query that causes infinite loops',
  },
  {
    label: 'Hey AI please kindly tell me what is DBMS?',
    tag: 'Token Slimmer',
    prompt: 'Hey AI please kindly tell me what is DBMS?',
  },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('playground');
  const [mode, setMode] = useState('eco'); // 'eco' | 'normal'
  const [region, setRegion] = useState('hot-in'); // 'hot-in' | 'cool-eu' | 'closed-eu'
  const [prompt, setPrompt] = useState(PRESETS[0].prompt);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [telemetry, setTelemetry] = useState(null);
  const [rollupPeriod, setRollupPeriod] = useState('daily');
  const [rollup, setRollup] = useState(null);
  const [assumptions, setAssumptions] = useState(null);
  const [showAssumptions, setShowAssumptions] = useState(false);
  const [providersStatus, setProvidersStatus] = useState({ groq: false, gemini: false });

  // Generate Image mode state
  const [imageGenMode, setImageGenMode] = useState(false);
  const [imageQualityTier, setImageQualityTier] = useState('eco_diagram'); // 'eco_diagram' | 'standard_hd'

  // Multimodal attachment state
  const [attachment, setAttachment] = useState(null);
  const fileInputRef = useRef(null);

  // Live Camera modal state
  const [cameraOpen, setCameraOpen] = useState(false);
  const [cameraError, setCameraError] = useState('');
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const fetchRollup = useCallback(async (periodValue) => {
    try {
      const res = await fetch(`${API_BASE}/api/telemetry/rollup?period=${periodValue}`);
      if (res.ok) {
        setRollup(await res.json());
      }
    } catch (err) {
      console.error(err);
    }
  }, []);

  const fetchTelemetry = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/telemetry`);
      if (!res.ok) throw new Error('Failed to load telemetry');
      const data = await res.json();
      if (data?.totals?.queries === 0) {
        await fetch(`${API_BASE}/api/seed`, { method: 'POST' });
        const seededRes = await fetch(`${API_BASE}/api/telemetry`);
        if (seededRes.ok) {
          setTelemetry(await seededRes.json());
          await fetchRollup(rollupPeriod);
          return;
        }
      }
      setTelemetry(data);
      await fetchRollup(rollupPeriod);
    } catch (err) {
      console.error(err);
    }
  }, [fetchRollup, rollupPeriod]);

  useEffect(() => {
    fetchTelemetry();
    fetch(`${API_BASE}/api/health`)
      .then((r) => r.json())
      .then((d) => {
        if (d?.providers) setProvidersStatus(d.providers);
      })
      .catch(() => {});
    fetch(`${API_BASE}/api/assumptions`)
      .then((r) => r.json())
      .then((d) => setAssumptions(d))
      .catch(() => {});
  }, [fetchTelemetry]);

  useEffect(() => {
    fetchRollup(rollupPeriod);
  }, [rollupPeriod, fetchRollup]);

  const stopCameraStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => stopCameraStream();
  }, [stopCameraStream]);

  const clearAttachment = () => {
    if (attachment?.previewUrl) URL.revokeObjectURL(attachment.previewUrl);
    setAttachment(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageGenMode(false);
    if (attachment?.previewUrl) URL.revokeObjectURL(attachment.previewUrl);
    const isImg = file.type.startsWith('image/');
    setAttachment({
      file,
      sourceType: isImg ? 'image' : 'document',
      previewUrl: isImg ? URL.createObjectURL(file) : null,
    });
    if (!prompt.trim()) {
      setPrompt(isImg ? 'Describe what is in this image' : 'Summarize this document');
    }
  };

  const openCamera = async () => {
    setImageGenMode(false);
    setCameraError('');
    setCameraOpen(true);
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError('Live camera API is unavailable in this browser or context. You can upload an image file instead.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch (err) {
      setCameraError(
        err?.name === 'NotAllowedError'
          ? 'Camera permission was denied. Allow camera access or upload an image file instead.'
          : 'No camera device was found or it is currently in use.'
      );
    }
  };

  const closeCamera = () => {
    stopCameraStream();
    setCameraOpen(false);
    setCameraError('');
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], `camera-${Date.now()}.jpg`, { type: 'image/jpeg' });
        if (attachment?.previewUrl) URL.revokeObjectURL(attachment.previewUrl);
        setAttachment({
          file,
          sourceType: 'camera',
          previewUrl: URL.createObjectURL(file),
        });
        if (!prompt.trim()) {
          setPrompt('Describe what is in this captured photo');
        }
        closeCamera();
      },
      'image/jpeg',
      0.85
    );
  };

  const handleInfer = async (e) => {
    e?.preventDefault();
    if (!prompt.trim() && !attachment) return;
    setLoading(true);
    setError('');
    try {
      let res;
      if (imageGenMode) {
        res = await fetch(`${API_BASE}/api/generate-image`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            prompt: prompt.trim(),
            mode,
            region,
            quality_tier: imageQualityTier,
          }),
        });
      } else if (attachment) {
        const fd = new FormData();
        fd.append(
          'prompt',
          prompt.trim() || (attachment.sourceType === 'document' ? 'Summarize this document' : 'Describe this image')
        );
        fd.append('mode', mode);
        fd.append('region', region);
        fd.append('source_type', attachment.sourceType);
        fd.append('file', attachment.file);
        res = await fetch(`${API_BASE}/api/infer-multimodal`, { method: 'POST', body: fd });
      } else {
        res = await fetch(`${API_BASE}/api/infer`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ prompt: prompt.trim(), mode, region }),
        });
      }
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || 'Inference request failed');
      }
      const data = await res.json();
      setResult(data);
      await fetchTelemetry();
    } catch (err) {
      setError(err.message || 'Unable to reach AquaPulse backend');
    } finally {
      setLoading(false);
    }
  };

  const handleReuseHistory = (pastPrompt, pastMode) => {
    clearAttachment();
    setImageGenMode(false);
    setPrompt(pastPrompt);
    if (pastMode === 'eco' || pastMode === 'normal') setMode(pastMode);
  };

  const totals = telemetry?.totals || {
    queries: 0,
    water_saved_ml: 0,
    cost_saved_usd: 0,
    cache_hits: 0,
    slm_routes: 0,
    llm_routes: 0,
  };

  const cacheHitRate =
    totals.queries > 0 ? ((totals.cache_hits / totals.queries) * 100).toFixed(1) : '0.0';

  const trace = result?.trace;
  const baselineWater = trace?.baseline_water_ml ?? trace?.water_baseline_ml ?? 0;
  const aquapulseWater = trace?.aquapulse_water_ml ?? trace?.water_actual_ml ?? 0;
  const baselineCost = trace?.baseline_cost_usd ?? 0;
  const aquapulseCost = trace?.aquapulse_cost_usd ?? 0;
  const savingsPct =
    trace?.savings_pct !== undefined
      ? trace.savings_pct
      : baselineWater > 0
        ? Number((((baselineWater - aquapulseWater) / baselineWater) * 100).toFixed(1))
        : 0;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Persistent Top Header */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          {/* Brand */}
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white shadow-sm">
              <Droplets className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-bold tracking-tight text-slate-900">AquaPulse</h1>
                <span className="rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-700 ring-1 ring-teal-200">
                  {providersStatus.groq || providersStatus.gemini ? 'Live API' : 'Demo Mode'}
                </span>
              </div>
              <p className="text-xs text-slate-500">Hydro-Aware AI Inference Gateway</p>
            </div>
          </div>

          {/* Live Global KPIs */}
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5">
              <Droplets className="h-4 w-4 text-teal-600" />
              <div>
                <div className="text-[10px] font-medium uppercase tracking-wide text-slate-500">
                  Water Saved
                </div>
                <div className="text-sm font-bold text-slate-900">
                  {Number(totals.water_saved_ml || 0).toFixed(2)} mL
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5">
              <DollarSign className="h-4 w-4 text-emerald-600" />
              <div>
                <div className="text-[10px] font-medium uppercase tracking-wide text-slate-500">
                  API Spend Saved (Demo Rate)
                </div>
                <div className="text-sm font-bold text-slate-900">
                  ${Number(totals.cost_saved_usd || 0).toFixed(4)}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5">
              <Zap className="h-4 w-4 text-amber-500" />
              <div>
                <div className="text-[10px] font-medium uppercase tracking-wide text-slate-500">
                  Cache Hit Rate
                </div>
                <div className="text-sm font-bold text-slate-900">{cacheHitRate}%</div>
              </div>
            </div>
          </div>

          {/* Mode Toggle + How Calculated */}
          <div className="flex items-center gap-3">
            <div className="flex items-center rounded-lg border border-slate-200 bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => setMode('normal')}
                className={`rounded-md px-3 py-1 text-xs font-semibold transition ${
                  mode === 'normal'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Normal AI
              </button>
              <button
                type="button"
                onClick={() => setMode('eco')}
                className={`flex items-center gap-1 rounded-md px-3 py-1 text-xs font-semibold transition ${
                  mode === 'eco'
                    ? 'bg-teal-600 text-white shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Leaf className="h-3.5 w-3.5" />
                AquaPulse Eco-Mode
              </button>
            </div>

            <button
              type="button"
              onClick={() => setShowAssumptions(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <Info className="h-3.5 w-3.5 text-teal-600" />
              How calculated
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mx-auto flex max-w-7xl gap-6 px-4 sm:px-6">
          <button
            type="button"
            onClick={() => setActiveTab('playground')}
            className={`flex items-center gap-2 border-b-2 py-2.5 text-sm font-semibold transition ${
              activeTab === 'playground'
                ? 'border-teal-600 text-teal-700'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <Sparkles className="h-4 w-4" />
            Inference Playground
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('dashboard')}
            className={`flex items-center gap-2 border-b-2 py-2.5 text-sm font-semibold transition ${
              activeTab === 'dashboard'
                ? 'border-teal-600 text-teal-700'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            <BarChart3 className="h-4 w-4" />
            Enterprise ESG & Cost Dashboard
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-4 py-5 sm:px-6">
        {activeTab === 'playground' ? (
          <div className="space-y-5">
            {/* 1. Top Pipeline Strip */}
            <PipelineVisualizer trace={trace} loading={loading} mode={mode} />

            {/* 2. Center Playground + Right Search History Sidebar */}
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              {/* Center Playground */}
              <div className="space-y-5 lg:col-span-8">
                <form
                  onSubmit={handleInfer}
                  className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <label htmlFor="prompt-input" className="text-sm font-semibold text-slate-900">
                      {imageGenMode ? 'Image Generation Prompt' : 'Prompt Input'}
                    </label>
                    <div className="flex flex-wrap gap-1.5">
                      {PRESETS.map((preset) => (
                        <button
                          key={preset.label}
                          type="button"
                          onClick={() => {
                            clearAttachment();
                            setImageGenMode(false);
                            setPrompt(preset.prompt);
                          }}
                          className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[11px] font-medium text-slate-700 transition hover:border-teal-300 hover:bg-teal-50/50 hover:text-teal-800"
                        >
                          {preset.tag}
                        </button>
                      ))}
                    </div>
                  </div>

                  <textarea
                    id="prompt-input"
                    rows={3}
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    placeholder={
                      imageGenMode
                        ? 'Describe the diagram, vector graphic, or image to generate...'
                        : 'Ask anything, or attach a document/image/camera photo for eco-routed analysis...'
                    }
                    className="w-full rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-900 placeholder-slate-400 focus:border-teal-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-600/20"
                  />

                  {/* Eco-Routed Image Generation Tier Bar */}
                  {imageGenMode && (
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-teal-200 bg-teal-50/40 px-3 py-2">
                      <div className="flex items-center gap-2 text-xs font-semibold text-teal-900">
                        <Wand2 className="h-3.5 w-3.5 text-teal-600" />
                        <span>Eco-Routed Image Tier:</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => setImageQualityTier('eco_diagram')}
                          className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                            imageQualityTier === 'eco_diagram'
                              ? 'bg-teal-600 text-white shadow-sm'
                              : 'bg-white text-slate-700 ring-1 ring-slate-200'
                          }`}
                        >
                          Eco / Diagram / Vector (0.0018 kWh)
                        </button>
                        <button
                          type="button"
                          onClick={() => setImageQualityTier('standard_hd')}
                          className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                            imageQualityTier === 'standard_hd'
                              ? 'bg-amber-600 text-white shadow-sm'
                              : 'bg-white text-slate-700 ring-1 ring-slate-200'
                          }`}
                        >
                          Standard / High-Detail (0.0120 kWh)
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Attachment Preview */}
                  {attachment && (
                    <div className="mt-3 flex items-center justify-between rounded-lg border border-teal-200 bg-teal-50/50 px-3 py-2">
                      <div className="flex min-w-0 items-center gap-2.5">
                        {attachment.previewUrl ? (
                          <img
                            src={attachment.previewUrl}
                            alt="Attachment preview"
                            className="h-10 w-10 rounded object-cover ring-1 ring-teal-200"
                          />
                        ) : (
                          <FileText className="h-5 w-5 flex-shrink-0 text-teal-600" />
                        )}
                        <div className="min-w-0">
                          <div className="truncate text-xs font-semibold text-slate-800">
                            {attachment.file.name}
                          </div>
                          <div className="text-[11px] text-slate-500">
                            {attachment.sourceType === 'camera'
                              ? 'Live camera capture'
                              : attachment.sourceType === 'image'
                                ? 'Image file'
                                : 'Document'}{' '}
                            • {(attachment.file.size / 1024).toFixed(1)} KB (cache bypassed)
                          </div>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={clearAttachment}
                        className="rounded p-1 text-slate-400 hover:bg-white hover:text-slate-700"
                        title="Remove attachment"
                      >
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  )}

                  {/* Controls Bar: Multimodal + Generate Image + Cooling Region + Run Request */}
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <input
                        ref={fileInputRef}
                        type="file"
                        accept=".txt,.md,.csv,.json,.log,.py,.js,.pdf,image/*"
                        onChange={handleFileChange}
                        className="hidden"
                      />
                      <button
                        type="button"
                        onClick={() => fileInputRef.current?.click()}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Paperclip className="h-3.5 w-3.5 text-teal-600" />
                        Upload Doc / Image
                      </button>
                      <button
                        type="button"
                        onClick={openCamera}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Camera className="h-3.5 w-3.5 text-teal-600" />
                        Live Camera
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          clearAttachment();
                          setImageGenMode((v) => !v);
                          if (!imageGenMode && (!prompt.trim() || PRESETS.some((p) => p.prompt === prompt))) {
                            setPrompt('Architecture diagram of water-efficient cloud inference router');
                          }
                        }}
                        className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                          imageGenMode
                            ? 'border-teal-600 bg-teal-50 text-teal-800 ring-1 ring-teal-600/30'
                            : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                        }`}
                      >
                        <Wand2 className="h-3.5 w-3.5 text-teal-600" />
                        Generate Image
                      </button>

                      {/* Cooling / Region Selector (all 3 WUE regimes: 5.6, 4.2, 1.2 L/kWh) */}
                      <div className="flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1">
                        <MapPin className="h-3.5 w-3.5 text-teal-600" />
                        <select
                          aria-label="Cooling region"
                          value={region}
                          onChange={(e) => setRegion(e.target.value)}
                          className="bg-transparent text-xs font-medium text-slate-700 focus:outline-none"
                        >
                          <option value="hot-in">Mumbai 36°C — Water Stressed (5.6 L/kWh)</option>
                          <option value="cool-eu">Stockholm 11°C — Standard (4.2 L/kWh)</option>
                          <option value="closed-eu">Nordic Closed-Loop — (1.2 L/kWh)</option>
                        </select>
                      </div>
                    </div>

                    <button
                      type="submit"
                      disabled={loading || (!prompt.trim() && !attachment)}
                      className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-5 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <Play className="h-4 w-4" />
                      {loading ? 'Running...' : imageGenMode ? 'Generate image' : 'Run request'}
                    </button>
                  </div>

                  {error && (
                    <p className="mt-3 rounded-lg bg-red-50 p-2.5 text-xs text-red-700 ring-1 ring-red-200">
                      {error}
                    </p>
                  )}
                </form>

                {/* Answer Output */}
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="mb-3 flex items-center justify-between border-b border-slate-100 pb-2">
                    <div className="flex items-center gap-2">
                      <Cpu className="h-4 w-4 text-teal-600" />
                      <h3 className="text-sm font-semibold text-slate-900">Answer Output</h3>
                    </div>
                    {trace && (
                      <span className="text-xs text-slate-500">
                        Model: <code className="rounded bg-slate-100 px-1.5 py-0.5">{trace.model_used}</code> •{' '}
                        {trace.latency_ms} ms
                      </span>
                    )}
                  </div>

                  {result ? (
                    <div className="space-y-3">
                      {result.image_url && (
                        <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-50 p-2">
                          <img
                            src={result.image_url}
                            alt="Generated output"
                            className="mx-auto max-h-72 w-auto rounded"
                          />
                        </div>
                      )}
                      <div className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">
                        {result.response}
                      </div>
                    </div>
                  ) : (
                    <p className="py-6 text-center text-sm text-slate-400">
                      Enter a prompt, attach a file/photo, or switch to <strong>Generate Image</strong> and click{' '}
                      <strong>Run request</strong>.
                    </p>
                  )}
                </div>

                {/* Decision Receipt + "Other AI vs. AquaPulse" Side-by-Side Comparison */}
                {trace && (
                  <div className="rounded-xl border border-teal-200 bg-gradient-to-br from-white to-teal-50/40 p-5 shadow-sm">
                    <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-teal-100 pb-2.5">
                      <div className="flex items-center gap-2">
                        <Receipt className="h-4 w-4 text-teal-600" />
                        <h3 className="text-sm font-semibold text-slate-900">Decision Receipt</h3>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                            trace.provenance === 'live'
                              ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
                              : 'bg-slate-100 text-slate-600 ring-1 ring-slate-200'
                          }`}
                        >
                          {trace.provenance || 'demo'}
                        </span>
                      </div>
                      <span
                        className={`rounded-full px-3 py-0.5 text-xs font-semibold text-white ${
                          savingsPct >= 0 ? 'bg-teal-600' : 'bg-amber-600'
                        }`}
                      >
                        {trace.route_taken} • {savingsPct >= 0 ? `${savingsPct}% Saved` : `${savingsPct}% Delta`}
                      </span>
                    </div>

                    <p className="mb-3 text-xs text-slate-700">
                      <strong>Routing Reason:</strong> {trace.route_reason || `Routed via ${trace.route_taken}`}
                    </p>

                    {/* Side-by-Side: Other AI vs. AquaPulse */}
                    <div className="mb-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div className="rounded-lg border border-slate-200 bg-white p-3">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                          Other / Standard AI (Unoptimized)
                        </div>
                        <div className="mt-1 flex items-baseline justify-between">
                          <span className="text-base font-bold text-slate-700">
                            {Number(baselineWater).toFixed(3)} mL
                          </span>
                          <span className="text-xs font-semibold text-slate-500">
                            ${Number(baselineCost).toFixed(5)} (Demo Rate)
                          </span>
                        </div>
                      </div>

                      <div className="rounded-lg border border-teal-300 bg-teal-50/50 p-3">
                        <div className="text-[10px] font-bold uppercase tracking-wider text-teal-700">
                          AquaPulse ({trace.route_taken})
                        </div>
                        <div className="mt-1 flex items-baseline justify-between">
                          <span className="text-base font-bold text-teal-800">
                            {Number(aquapulseWater).toFixed(3)} mL
                          </span>
                          <span className="text-xs font-semibold text-emerald-700">
                            ${Number(aquapulseCost).toFixed(5)} • {savingsPct}% saved
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
                      <div className="rounded-lg border border-slate-200 bg-white p-2.5">
                        <div className="text-[10px] uppercase text-slate-500">Water Saved</div>
                        <div className="mt-0.5 font-bold text-teal-700">
                          {Number(trace.water_saved_ml || 0) >= 0 ? '+' : ''}
                          {Number(trace.water_saved_ml || 0).toFixed(2)} mL
                        </div>
                      </div>
                      <div className="rounded-lg border border-slate-200 bg-white p-2.5">
                        <div className="text-[10px] uppercase text-slate-500">Energy Used</div>
                        <div className="mt-0.5 font-bold text-slate-800">
                          {Number(trace.energy_kwh || 0).toFixed(5)} kWh
                        </div>
                      </div>
                      <div className="rounded-lg border border-slate-200 bg-white p-2.5">
                        <div className="text-[10px] uppercase text-slate-500">Tokens (Base → Act)</div>
                        <div className="mt-0.5 font-bold text-slate-800">
                          {trace.tokens_baseline} → {trace.tokens_actual}
                        </div>
                      </div>
                      <div className="rounded-lg border border-slate-200 bg-white p-2.5">
                        <div className="text-[10px] uppercase text-slate-500">Cost Saved (Demo)</div>
                        <div className="mt-0.5 font-bold text-emerald-700">
                          ${Number(trace.cost_saved_usd || 0).toFixed(5)}
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Right Sidebar: Search History */}
              <div className="lg:col-span-4">
                <SearchHistorySidebar
                  logs={telemetry?.recent_logs}
                  onSelectPrompt={handleReuseHistory}
                />
              </div>
            </div>
          </div>
        ) : (
          /* Tab 2 — Enterprise ESG & Cost Dashboard */
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Enterprise ESG & Cost Telemetry</h2>
                <p className="text-xs text-slate-500">
                  Auditable freshwater and compute savings ledger across all routed inference calls
                </p>
              </div>
              <button
                type="button"
                onClick={fetchTelemetry}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Refresh
              </button>
            </div>

            {/* Summary Metric Cards */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs font-medium text-slate-500">Total Queries Routed</div>
                <div className="mt-1 text-2xl font-bold text-slate-900">{totals.queries}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs font-medium text-slate-500">Total Freshwater Saved</div>
                <div className="mt-1 text-2xl font-bold text-teal-600">
                  {Number(totals.water_saved_ml || 0).toFixed(2)} mL
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs font-medium text-slate-500">API Spend Saved (Demo Rate)</div>
                <div className="mt-1 text-2xl font-bold text-emerald-600">
                  ${Number(totals.cost_saved_usd || 0).toFixed(4)}
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs font-medium text-slate-500">Semantic Cache Hit Rate</div>
                <div className="mt-1 text-2xl font-bold text-amber-600">{cacheHitRate}%</div>
              </div>
            </div>

            {/* Charts + Time-Series Rollup */}
            <TelemetryCharts
              totals={totals}
              recentLogs={telemetry?.recent_logs}
              rollup={rollup}
              period={rollupPeriod}
              onPeriodChange={setRollupPeriod}
            />

            {/* Auditable ESG Query Ledger */}
            <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-200 px-5 py-3">
                <h3 className="text-sm font-semibold text-slate-900">ESG Query Ledger</h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-[11px] uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-4 py-2.5">Prompt</th>
                      <th className="px-4 py-2.5">Mode</th>
                      <th className="px-4 py-2.5">Route</th>
                      <th className="px-4 py-2.5">Model</th>
                      <th className="px-4 py-2.5 text-right">Baseline (mL)</th>
                      <th className="px-4 py-2.5 text-right">Actual (mL)</th>
                      <th className="px-4 py-2.5 text-right">Saved (mL)</th>
                      <th className="px-4 py-2.5 text-right">Latency</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(telemetry?.recent_logs || []).map((log) => (
                      <tr key={log.id} className="hover:bg-slate-50/70">
                        <td className="max-w-xs truncate px-4 py-2.5 font-medium text-slate-800">
                          {log.raw_prompt}
                        </td>
                        <td className="px-4 py-2.5 uppercase text-slate-600">{log.mode}</td>
                        <td className="px-4 py-2.5">
                          <span
                            className={`inline-flex rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                              log.route_taken === 'CACHE_HIT'
                                ? 'bg-emerald-50 text-emerald-700'
                                : log.route_taken === 'SLM-Eco'
                                  ? 'bg-teal-50 text-teal-700'
                                  : 'bg-amber-50 text-amber-700'
                            }`}
                          >
                            {log.route_taken}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 text-slate-600">{log.model_used}</td>
                        <td className="px-4 py-2.5 text-right text-slate-600">
                          {Number(log.water_baseline_ml || 0).toFixed(3)}
                        </td>
                        <td className="px-4 py-2.5 text-right text-slate-600">
                          {Number(log.water_actual_ml || 0).toFixed(3)}
                        </td>
                        <td className="px-4 py-2.5 text-right font-semibold text-teal-700">
                          {Number(log.water_saved_ml || 0) >= 0 ? '+' : ''}
                          {Number(log.water_saved_ml || 0).toFixed(2)}
                        </td>
                        <td className="px-4 py-2.5 text-right text-slate-500">{log.latency_ms} ms</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Live Camera Capture Modal */}
      {cameraOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-5 shadow-xl">
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Camera className="h-4 w-4 text-teal-600" />
                <h2 className="text-sm font-bold text-slate-900">Live Camera Capture</h2>
              </div>
              <button
                type="button"
                onClick={closeCamera}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {cameraError ? (
              <div className="space-y-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-800">
                <p>{cameraError}</p>
                <button
                  type="button"
                  onClick={() => {
                    closeCamera();
                    fileInputRef.current?.click();
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 font-semibold text-slate-800 shadow-sm ring-1 ring-slate-200 hover:bg-slate-50"
                >
                  <ImageIcon className="h-3.5 w-3.5 text-teal-600" />
                  Upload Image File Instead
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                <video
                  ref={videoRef}
                  autoPlay
                  playsInline
                  muted
                  className="h-60 w-full rounded-xl bg-slate-900 object-cover"
                />
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={closeCamera}
                    className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={capturePhoto}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
                  >
                    <Camera className="h-3.5 w-3.5" />
                    Capture Photo
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* "How calculated" Modal (live backend constants from GET /api/assumptions) */}
      {showAssumptions && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
          <div className="max-h-[85vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
              <h2 className="text-base font-bold text-slate-900">
                Hydro-Telemetry & Cost Assumptions
              </h2>
              <button
                type="button"
                onClick={() => setShowAssumptions(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {assumptions ? (
              <div className="space-y-4 text-xs text-slate-700">
                <div>
                  <h3 className="mb-1.5 font-semibold text-slate-900">
                    1. Energy per 1,000 Tokens (kWh)
                  </h3>
                  <ul className="space-y-1 rounded-lg bg-slate-50 p-3">
                    <li>
                      Heavy LLM (Baseline):{' '}
                      <strong>{assumptions.energy_rates_kwh_per_1k_tokens?.llm_heavy} kWh</strong>
                    </li>
                    <li>
                      SLM-Eco:{' '}
                      <strong>{assumptions.energy_rates_kwh_per_1k_tokens?.slm_eco} kWh</strong>
                    </li>
                    <li>
                      Cache Hit:{' '}
                      <strong>{assumptions.energy_rates_kwh_per_1k_tokens?.cache_hit} kWh</strong>
                    </li>
                  </ul>
                </div>

                <div>
                  <h3 className="mb-1.5 font-semibold text-slate-900">
                    2. Water Intensity Factors (Liters / kWh)
                  </h3>
                  <ul className="space-y-1 rounded-lg bg-slate-50 p-3">
                    {Object.entries(assumptions.water_intensity_factors_L_per_kWh || {}).map(
                      ([k, v]) => (
                        <li key={k}>
                          {k}: <strong>{v} L/kWh</strong>
                        </li>
                      )
                    )}
                  </ul>
                </div>

                <div>
                  <h3 className="mb-1.5 font-semibold text-slate-900">
                    3. Demo Pricing Rates (USD per 1K tokens — Demo Rate)
                  </h3>
                  <ul className="space-y-1 rounded-lg bg-slate-50 p-3">
                    {Object.entries(assumptions.demo_pricing_usd_per_1k_tokens || {}).map(
                      ([route, rates]) => (
                        <li key={route}>
                          {route}: <strong>${rates.input}</strong> input /{' '}
                          <strong>${rates.output}</strong> output
                        </li>
                      )
                    )}
                  </ul>
                </div>

                <p className="rounded-lg border border-teal-100 bg-teal-50/50 p-3 text-[11px] text-teal-900">
                  {assumptions.reference}
                </p>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Loading live constants from backend...</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
