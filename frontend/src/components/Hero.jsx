import { Activity, BrainCircuit, ShieldCheck, Video } from 'lucide-react';

const Hero = () => {
  const cards = [
    { icon: Video, title: 'Video-to-evidence', text: 'Extracts candidate frames and glottis-visible views from noisy laryngoscopy videos.' },
    { icon: Activity, title: 'ROI-aware triage', text: 'Shows full-frame context and glottis ROI evidence for referral-risk review.' },
    { icon: BrainCircuit, title: 'Explanation layer', text: 'Summarizes case evidence, review priority, evidence reliability, and clinician verification points.' },
    { icon: ShieldCheck, title: 'Human-in-the-loop', text: 'Designed for triage support and evidence review, not autonomous diagnosis.' },
  ];

  return (
    <section className="overflow-hidden rounded-[2rem] border border-slate-200 bg-white shadow-sm">
      <div className="grid gap-8 p-8 lg:grid-cols-[1.15fr_0.85fr] lg:p-10">
        <div className="flex flex-col justify-center">
          <div className="mb-5 inline-flex w-fit items-center gap-2 rounded-full bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-800 ring-1 ring-blue-100">
            AIHNC-Explorer Demo
          </div>
          <h1 className="max-w-4xl text-4xl font-black tracking-tight text-slate-950 md:text-5xl">
            Interactive evidence review for laryngoscopy video triage
          </h1>
          <p className="mt-5 max-w-3xl text-lg leading-8 text-slate-600">
            AIHNC-Explorer turns raw endoscopy videos into selected evidence frames, glottis ROI crops,
            referral-risk summaries, review-priority cues, evidence-reliability signals, and optional evidence-query interactions for clinician review.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <a href="#demo" className="rounded-xl bg-slate-950 px-5 py-3 text-sm font-bold text-white shadow-sm hover:bg-slate-800">
              Run demo
            </a>
            <a href="#workflow" className="rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-800 hover:bg-slate-50">
              View workflow
            </a>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {cards.map(({ icon: Icon, title, text }) => (
            <div key={title} className="rounded-3xl border border-slate-200 bg-slate-50 p-5">
              <Icon className="mb-4 h-8 w-8 text-blue-700" />
              <h3 className="text-base font-bold text-slate-950">{title}</h3>
              <p className="mt-2 text-sm leading-6 text-slate-600">{text}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Hero;
