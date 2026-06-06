const Header = () => {
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
        <div>
          <div className="text-xl font-extrabold tracking-tight text-slate-950">AIHNC-Explorer</div>
          <div className="text-xs font-medium uppercase tracking-[0.18em] text-slate-500">
            Evidence-centered laryngoscopy video triage
          </div>
        </div>
        <div className="hidden items-center gap-3 text-sm font-medium text-slate-600 md:flex">
          <a href="#workflow" className="hover:text-blue-700">Workflow</a>
          <a href="#demo" className="hover:text-blue-700">Demo</a>
          <a href="#results" className="hover:text-blue-700">Evidence Review</a>
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-emerald-700 ring-1 ring-emerald-200">
            Demo mode ready
          </span>
        </div>
      </div>
    </header>
  );
};

export default Header;
