/* eslint-disable react/prop-types */
import { useEffect, useMemo, useState } from 'react';
import {
  ClipboardList,
  Eye,
  HelpCircle,
  MessageSquareText,
  Pause,
  Play,
  RotateCcw,
  ShieldCheck,
  VideoOff,
} from 'lucide-react';

function MetricPill({ label, value, tone = 'blue' }) {
  const colors = {
    blue: 'bg-blue-50 text-blue-800 ring-blue-200',
    green: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
    purple: 'bg-purple-50 text-purple-800 ring-purple-200',
    orange: 'bg-orange-50 text-orange-800 ring-orange-200',
    rose: 'bg-rose-50 text-rose-800 ring-rose-200',
  };
  return (
    <div className={`rounded-2xl px-4 py-3 ring-1 ${colors[tone] || colors.blue}`}>
      <div className="text-xs font-bold uppercase tracking-wide opacity-70">{label}</div>
      <div className="mt-1 text-lg font-black">{value}</div>
    </div>
  );
}

function EvidenceFrame({ frame, isActive, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`min-w-[130px] rounded-2xl border p-2 text-left transition ${
        isActive ? 'border-orange-500 bg-orange-50 shadow-md' : 'border-slate-200 bg-white hover:border-blue-300'
      }`}
    >
      <img src={frame.detected_frame} alt={`Frame ${frame.id}`} className="h-20 w-full rounded-xl object-cover" />
      <div className="mt-2 flex items-center justify-between text-xs font-semibold text-slate-600">
        <span>Frame {frame.id}</span>
        <span>{frame.timestamp}s</span>
      </div>
      <div className="mt-1 text-[11px] text-slate-500">
        glottis evidence {frame.glottis_confidence} · image quality {frame.quality_score}
      </div>
      {frame.note && <div className="mt-1 line-clamp-2 text-[11px] font-medium text-slate-500">{frame.note}</div>}
    </button>
  );
}

function ExplanationBlock({ title, children, tone = 'slate' }) {
  const colors = {
    slate: 'bg-slate-50 ring-slate-200 text-slate-800',
    blue: 'bg-blue-50 ring-blue-100 text-blue-950',
    amber: 'bg-amber-50 ring-amber-100 text-amber-950',
    rose: 'bg-rose-50 ring-rose-100 text-rose-950',
    emerald: 'bg-emerald-50 ring-emerald-100 text-emerald-950',
    purple: 'bg-purple-50 ring-purple-100 text-purple-950',
  };
  return (
    <div className={`rounded-3xl p-4 text-sm leading-6 ring-1 ${colors[tone] || colors.slate}`}>
      <div className="mb-2 text-xs font-black uppercase tracking-wide opacity-80">{title}</div>
      {children}
    </div>
  );
}

function BulletList({ items }) {
  if (!items?.length) return <p className="text-slate-600">No additional items provided.</p>;
  return (
    <ul className="space-y-2">
      {items.map((item, index) => (
        <li key={`${index}-${item}`} className="flex gap-2">
          <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-current opacity-60" /> <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

function EvidenceSequencePlayer({ frames = [], activeIdx, onSelectFrame, sourceVideoUrl }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const active = frames?.[activeIdx] || frames?.[0];
  const maxIdx = Math.max(0, frames.length - 1);

  useEffect(() => {
    if (!isPlaying || frames.length <= 1) return undefined;
    const timer = window.setInterval(() => {
      onSelectFrame((activeIdx + 1) % frames.length);
    }, 850);
    return () => window.clearInterval(timer);
  }, [isPlaying, activeIdx, frames.length, onSelectFrame]);

  const reset = () => {
    setIsPlaying(false);
    onSelectFrame(0);
  };

  const prev = () => {
    setIsPlaying(false);
    onSelectFrame(Math.max(0, activeIdx - 1));
  };

  const next = () => {
    setIsPlaying(false);
    onSelectFrame(Math.min(maxIdx, activeIdx + 1));
  };

  if (!active) {
    return (
      <div className="flex h-[260px] flex-col items-center justify-center rounded-3xl border border-slate-200 bg-slate-100 p-6 text-center text-sm font-semibold text-slate-500">
        <VideoOff className="mb-3 h-10 w-10" />
        No selected evidence frames are available.
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-3xl border border-slate-200 bg-slate-950">
      <div className="relative flex h-[300px] items-center justify-center bg-black md:h-[360px]">
        <img
          src={active.detected_frame || active.full_frame}
          alt={`Evidence frame ${active.id}`}
          className="h-full w-full object-contain"
        />
        <div className="absolute left-4 top-4 rounded-full bg-black/70 px-3 py-1 text-xs font-bold text-white backdrop-blur">
          Evidence frame {active.id} · source frame {active.frame_index} · {active.timestamp}s
        </div>
        <div className="absolute bottom-4 right-4 rounded-2xl bg-white/90 px-3 py-2 text-xs font-bold text-slate-900 shadow">
          glottis evidence {active.glottis_confidence} · image quality {active.quality_score}
        </div>
      </div>

      <div className="border-t border-slate-800 bg-slate-950 px-4 py-3 text-white">
        <input
          type="range"
          min="0"
          max={maxIdx}
          step="1"
          value={activeIdx}
          onChange={(event) => {
            setIsPlaying(false);
            onSelectFrame(Number(event.target.value));
          }}
          className="w-full accent-orange-500"
          aria-label="Selected evidence-frame position"
        />
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-300">
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" onClick={() => setIsPlaying((v) => !v)} className="inline-flex items-center gap-1 rounded-full bg-white px-3 py-1.5 font-bold text-slate-950 transition hover:bg-orange-100">
              {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />} {isPlaying ? 'Pause evidence scan' : 'Play evidence scan'}
            </button>
            <button type="button" onClick={prev} className="rounded-full bg-slate-800 px-3 py-1.5 font-bold text-white transition hover:bg-slate-700">
              Previous
            </button>
            <button type="button" onClick={next} className="rounded-full bg-slate-800 px-3 py-1.5 font-bold text-white transition hover:bg-slate-700">
              Next
            </button>
            <button type="button" onClick={reset} className="inline-flex items-center gap-1 rounded-full bg-slate-800 px-3 py-1.5 font-bold text-white transition hover:bg-slate-700">
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </button>
          </div>
          <div className="font-semibold">
            {activeIdx + 1} / {frames.length} selected frames
          </div>
        </div>

        {sourceVideoUrl && (
          <details className="mt-3 rounded-2xl bg-slate-900 p-3 text-xs text-slate-300">
            <summary className="cursor-pointer font-bold text-slate-100">Open source video preview</summary>
            <video className="mt-3 max-h-[220px] w-full rounded-xl bg-black object-contain" src={sourceVideoUrl} controls playsInline preload="metadata" />
            <p className="mt-2">Use this native video preview for source-video scanning. The main viewer above is a reliable evidence-frame player for demo recording.</p>
          </details>
        )}
      </div>
    </div>
  );
}

function AnalysisResultCard({ result }) {
  const analysis = result?.analysis_result;
  const [activeIdx, setActiveIdx] = useState(0);
  const [question, setQuestion] = useState('');

  const firstQuestion = analysis?.vqa?.[0]?.question || '';

  useEffect(() => {
    setActiveIdx(0);
    setQuestion(firstQuestion);
  }, [analysis?.case_id, firstQuestion]);

  const active = analysis?.selected_frames?.[activeIdx];
  const videoSrc = analysis?.video_url || result?.output_video_url;

  const vqaAnswer = useMemo(() => {
    if (!analysis?.vqa?.length) return null;
    return analysis.vqa.find((item) => item.question === question) || analysis.vqa[0];
  }, [analysis, question]);

  if (!analysis) return null;

  const scorePercent = Math.round((analysis.referral_score || 0) * 100);
  const decisionTone = analysis.triage_decision?.includes('Further') ? 'orange' : 'green';
  const concise = analysis.concise_explanation || {};
  const detailed = analysis.detailed_grounding || {};
  const whyOutput = concise.why_output || [];
  const verificationPoints = concise.clinician_verification_points || analysis.explanation?.abnormalities?.slice(0, 3) || [];
  const limitations = concise.limitations || analysis.explanation?.limitations?.[0];

  const selectFrame = (idxOrUpdater) => {
    setActiveIdx((prev) => {
      const next = typeof idxOrUpdater === 'function' ? idxOrUpdater(prev) : idxOrUpdater;
      const maxIdx = Math.max(0, (analysis.selected_frames?.length || 1) - 1);
      return Math.min(Math.max(Number(next) || 0, 0), maxIdx);
    });
  };

  return (
    <section id="results" className="space-y-6">
      <div className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-start">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-amber-50 px-3 py-1 text-xs font-bold uppercase tracking-wide text-amber-800 ring-1 ring-amber-200">
              <ShieldCheck className="h-4 w-4" /> Human review required
            </div>
            <h2 className="text-3xl font-black tracking-tight text-slate-950">Evidence review summary</h2>
            <p className="mt-1 text-sm font-bold text-slate-700">{analysis.case_display_name || analysis.case_id}</p>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">{analysis.triage_rationale}</p>
          </div>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <MetricPill label="Referral risk" value={`${scorePercent}%`} tone={decisionTone} />
            <MetricPill label="Decision" value={analysis.triage_decision?.includes('Further') ? 'Refer' : 'Monitor'} tone={decisionTone} />
            <MetricPill label="Review priority" value={analysis.review_priority?.label || 'Moderate'} tone="purple" />
            <MetricPill label="Evidence reliability" value={analysis.evidence_reliability?.label || 'Moderate'} tone="blue" />
          </div>
        </div>
        <div className="mt-4 rounded-2xl bg-slate-50 px-4 py-3 text-xs font-semibold leading-5 text-slate-600 ring-1 ring-slate-200">
          Review priority is a workflow cue based on decision margin, selected-frame quality, and glottis-region evidence. Evidence reliability describes whether the selected frames are reviewable, not whether the output is clinically final.
        </div>
      </div>

      <div className="grid gap-6">
        <div className="rounded-[2rem] border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-4 flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h3 className="text-xl font-black text-slate-950">Evidence-frame player + timeline</h3>
              <p className="mt-1 text-sm text-slate-500">Scan selected evidence frames, move through the timeline, or open the source video preview if available.</p>
            </div>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold uppercase tracking-wide text-slate-600">Interactive evidence scan</span>
          </div>
          <EvidenceSequencePlayer frames={analysis.selected_frames || []} activeIdx={activeIdx} onSelectFrame={selectFrame} sourceVideoUrl={videoSrc} />
          <div className="mt-5 flex gap-3 overflow-x-auto pb-2">
            {analysis.selected_frames?.map((frame, idx) => (
              <EvidenceFrame key={frame.id} frame={frame} isActive={idx === activeIdx} onClick={() => selectFrame(idx)} />
            ))}
          </div>
        </div>

        <div className="space-y-6">
          <div className="rounded-[2rem] border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-4 text-xl font-black text-slate-950">ROI / full-frame comparison</h3>
            {active && (
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <div className="mb-2 text-xs font-bold uppercase tracking-wide text-blue-700">Full frame + evidence box</div>
                  <img src={active.detected_frame} alt="Detected frame" className="h-56 w-full rounded-3xl border border-blue-200 bg-slate-950 object-contain md:h-64" />
                </div>
                <div>
                  <div className="mb-2 text-xs font-bold uppercase tracking-wide text-orange-700">Glottis ROI crop</div>
                  <img src={active.roi_frame} alt="Glottis ROI" className="h-56 w-full rounded-3xl border border-orange-200 bg-slate-950 object-contain md:h-64" />
                </div>
              </div>
            )}
            {active?.note && <div className="mt-3 rounded-2xl bg-slate-50 px-4 py-3 text-sm font-medium text-slate-600 ring-1 ring-slate-200">Selected frame note: {active.note}</div>}
            {analysis.quality_method && <div className="mt-3 rounded-2xl bg-blue-50 px-4 py-3 text-xs font-semibold leading-5 text-blue-900 ring-1 ring-blue-100">{analysis.quality_method}</div>}
          </div>

          <div className="rounded-[2rem] border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-1 text-xl font-black text-slate-950">Evidence-linked triage explanation</h3>
            <p className="mb-4 text-sm text-slate-500">Concise summary for the demo UI; detailed frame-level grounding is available below.</p>
            <div className="grid gap-3">
              <ExplanationBlock title="Case summary" tone="blue">
                <p>{concise.case_summary || analysis.explanation?.summary || analysis.explanation?.overall_condition}</p>
              </ExplanationBlock>
              <div className="grid gap-3 md:grid-cols-2">
                <ExplanationBlock title="Why this output" tone="emerald">
                  <BulletList items={whyOutput} />
                </ExplanationBlock>
                <ExplanationBlock title="What clinician should verify" tone="rose">
                  <BulletList items={verificationPoints} />
                </ExplanationBlock>
              </div>
              <ExplanationBlock title="Limitations" tone="amber">
                <p>{limitations}</p>
              </ExplanationBlock>

              <details className="rounded-3xl border border-slate-200 bg-white p-4 text-sm leading-6 text-slate-700">
                <summary className="cursor-pointer text-xs font-black uppercase tracking-wide text-slate-700">
                  Detailed frame-level grounding
                </summary>
                <div className="mt-4 grid gap-3 md:grid-cols-2">
                  <ExplanationBlock title="Selected-frame grounding" tone="slate">
                    <BulletList items={detailed.frame_level || analysis.explanation?.evidence_grounding} />
                  </ExplanationBlock>
                  <ExplanationBlock title="Suggested review actions" tone="emerald">
                    <BulletList items={detailed.suggested_actions || analysis.explanation?.suggested_actions} />
                  </ExplanationBlock>
                </div>
              </details>
            </div>
          </div>
        </div>
      </div>

      <details className="rounded-[2rem] border border-slate-200 bg-white p-5 shadow-sm">
        <summary className="cursor-pointer text-xl font-black text-slate-950">
          <span className="inline-flex items-center gap-2"><MessageSquareText className="h-6 w-6 text-purple-700" /> Optional evidence query panel</span>
        </summary>
        <div className="mt-4">
          <select value={question} onChange={(e) => setQuestion(e.target.value)} className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm font-semibold text-slate-800">
            {analysis.vqa?.map((item) => <option key={item.question}>{item.question}</option>)}
          </select>
          <div className="mt-4 rounded-3xl bg-purple-50 p-4 text-sm leading-6 text-purple-950 ring-1 ring-purple-100">
            <div className="mb-2 flex items-center gap-2 font-black"><HelpCircle className="h-4 w-4" /> Answer</div>
            {vqaAnswer?.answer}
          </div>
          <div className="mt-3 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Evidence frames: {vqaAnswer?.evidence_frame_ids?.join(', ')}
          </div>
        </div>
      </details>

      <div className="rounded-[2rem] border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center gap-2 text-xl font-black text-slate-950"><ClipboardList className="h-6 w-6 text-blue-700" /> Evidence review capabilities</div>
        <div className="grid gap-3 md:grid-cols-3">
          <div className="rounded-3xl bg-slate-50 p-4 text-sm leading-6 text-slate-700 ring-1 ring-slate-200"><Eye className="mb-2 h-5 w-5 text-blue-700" /><b>Visible outputs:</b><br />selected frames, glottis boxes, ROI crops, referral risk, review priority, evidence reliability, and explanation.</div>
          <div className="rounded-3xl bg-slate-50 p-4 text-sm leading-6 text-slate-700 ring-1 ring-slate-200"><MessageSquareText className="mb-2 h-5 w-5 text-purple-700" /><b>User interactions:</b><br />scrub playback, inspect evidence, switch frames, compare ROI/full-frame views, and optionally query findings.</div>
          <div className="rounded-3xl bg-slate-50 p-4 text-sm leading-6 text-slate-700 ring-1 ring-slate-200"><ShieldCheck className="mb-2 h-5 w-5 text-emerald-700" /><b>Responsible framing:</b><br />triage support and evidence review, not autonomous diagnosis.</div>
        </div>
      </div>
    </section>
  );
}

export default AnalysisResultCard;
