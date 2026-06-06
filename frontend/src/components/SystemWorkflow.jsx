import { ArrowRight, Brain, ChartNoAxesColumnIncreasing, CheckCircle2, Crop, FileVideo, Hospital, MessageSquareText, ScanSearch } from 'lucide-react';

const steps = [
  { k: '1', title: 'Clinical input', icon: Hospital, color: 'text-blue-700', bg: 'bg-blue-50', text: 'De-identified laryngoscopy videos from clinical workflow.' },
  { k: '2', title: 'Preprocessing', icon: FileVideo, color: 'text-sky-700', bg: 'bg-sky-50', text: 'Frame extraction, blur/off-target filtering, glottis visibility scoring.' },
  { k: '3', title: 'Glottis localization', icon: ScanSearch, color: 'text-teal-700', bg: 'bg-teal-50', text: 'YOLO-style detector identifies glottis and produces ROI crops.' },
  { k: '4', title: 'ROI-aware triage', icon: Crop, color: 'text-orange-700', bg: 'bg-orange-50', text: 'Full-frame context and local ROI streams support referral-risk prediction.' },
  { k: '5', title: 'Review cues + explanation', icon: Brain, color: 'text-purple-700', bg: 'bg-purple-50', text: 'Review priority, evidence reliability, case summary, and verification points.' },
  { k: '6', title: 'Evidence interface', icon: ChartNoAxesColumnIncreasing, color: 'text-indigo-700', bg: 'bg-indigo-50', text: 'Timeline, video player, ROI/full-frame comparison, and structured summary.' },
  { k: '7', title: 'Triage output', icon: CheckCircle2, color: 'text-emerald-700', bg: 'bg-emerald-50', text: 'Monitor/discharge or specialist referral, with clinician final judgment.' },
];

const SystemWorkflow = () => {
  return (
    <section id="workflow" className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-6 flex flex-col justify-between gap-3 md:flex-row md:items-end">
        <div>
          <h2 className="text-2xl font-black tracking-tight text-slate-950">System flow</h2>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
            The workflow is optimized for a live evidence-review experience: upload/select a video, inspect selected frames, compare ROI/full-frame evidence, and review the triage output.
          </p>
        </div>
        <div className="inline-flex w-fit items-center gap-2 rounded-xl bg-slate-100 px-3 py-2 text-xs font-semibold text-slate-600">
          <MessageSquareText className="h-4 w-4" /> Optional VQA query panel
        </div>
      </div>
      <div className="grid gap-3 lg:grid-cols-7">
        {steps.map((step, idx) => {
          const Icon = step.icon;
          return (
            <div key={step.title} className="relative">
              <div className={`h-full rounded-3xl border border-slate-200 ${step.bg} p-4`}>
                <div className="mb-3 flex items-center gap-2">
                  <span className={`flex h-8 w-8 items-center justify-center rounded-full bg-white text-sm font-black ${step.color} shadow-sm`}>{step.k}</span>
                  <Icon className={`h-5 w-5 ${step.color}`} />
                </div>
                <h3 className="text-sm font-extrabold text-slate-950">{step.title}</h3>
                <p className="mt-2 text-xs leading-5 text-slate-600">{step.text}</p>
              </div>
              {idx < steps.length - 1 && <ArrowRight className="absolute -right-5 top-1/2 z-10 hidden h-5 w-5 -translate-y-1/2 text-slate-400 lg:block" />}
            </div>
          );
        })}
      </div>
    </section>
  );
};

export default SystemWorkflow;
