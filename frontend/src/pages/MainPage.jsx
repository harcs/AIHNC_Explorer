import AnalysisResultCard from '../components/AnalysisResultCard';
import FileUpload from '../components/FileUpload';
import Hero from '../components/Hero';
import SystemWorkflow from '../components/SystemWorkflow';
import useFileStore from '../stores/fileStore';

function MainPage() {
  const { analysisResult } = useFileStore();
  return (
    <main className="mx-auto max-w-6xl space-y-8 px-4 py-6 md:px-6 md:py-8">
      <Hero />
      <SystemWorkflow />
      <FileUpload />
      {analysisResult && <AnalysisResultCard result={analysisResult} />}
      <div className="rounded-3xl border border-amber-200 bg-amber-50 px-5 py-4 text-sm leading-6 text-amber-900">
        <b>Responsible-use note:</b> This demo is for system demonstration and interface review. Outputs are intended for triage support and evidence review, not autonomous diagnosis.
      </div>
    </main>
  );
}

export default MainPage;
