import axios from 'axios';
import { useState } from 'react';
import { FileVideo, PlayCircle, UploadCloud } from 'lucide-react';
import useFileStore from '../stores/fileStore';

const API_BASE = 'http://localhost:8000/api';
const DEMO_CASE_SEQUENCE = ['0218', '0178'];

function FileUpload() {
  const {
    file,
    setFile,
    clearFile,
    error,
    setError,
    isLoading,
    setIsLoading,
    setAnalysisResult,
    resetAnalysis,
  } = useFileStore();
  const [message, setMessage] = useState('');
  const [demoStep, setDemoStep] = useState(0);

  const validateFile = (selected) => {
    const allowedTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo'];
    if (!allowedTypes.includes(selected.type) && !selected.name.match(/\.(mp4|mov|avi)$/i)) {
      return 'Please upload an MP4, MOV, or AVI file.';
    }
    const maxSize = 800 * 1024 * 1024;
    if (selected.size > maxSize) return 'File is too large. Maximum size is 800MB.';
    return null;
  };

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (!selected) return;
    const validationError = validateFile(selected);
    if (validationError) {
      setError(validationError);
      clearFile();
      return;
    }
    setError('');
    setMessage('');
    setFile(selected);
    resetAnalysis();
  };

  const handleLoadDemo = async () => {
    const caseId = DEMO_CASE_SEQUENCE[Math.min(demoStep, DEMO_CASE_SEQUENCE.length - 1)];
    setIsLoading(true);
    setError('');
    setMessage('Loading curated demo case...');
    try {
      const response = await axios.get(`${API_BASE}/demo_case`, { params: { case_id: caseId } });
      setAnalysisResult(response.data.content);
      setDemoStep((prev) => Math.min(prev + 1, DEMO_CASE_SEQUENCE.length - 1));
      setMessage('Demo case loaded. Review the generated evidence below.');
    } catch (err) {
      setError(err.message || 'Could not load demo case. Is the backend running?');
    } finally {
      setIsLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!file) {
      setError('Please upload a file or load the demo case.');
      return;
    }
    setIsLoading(true);
    setError('');
    setMessage('Processing video and generating evidence review...');
    setAnalysisResult(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const response = await axios.post(`${API_BASE}/process_video/`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      if (response.data.success) {
        setAnalysisResult(response.data.content);
        setMessage('Processing complete. Review the generated evidence below.');
      } else {
        throw new Error(response.data.message || 'Analysis failed.');
      }
    } catch (err) {
      setError(err.message || 'An error occurred during analysis. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <section id="demo" className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
        <div className="max-w-2xl">
          <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-slate-100 px-3 py-1 text-xs font-bold uppercase tracking-wide text-slate-600">
            <UploadCloud className="h-4 w-4" /> Runnable demo
          </div>
          <h2 className="text-2xl font-black tracking-tight text-slate-950">Upload a laryngoscopy video or load a demo case</h2>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            The backend runs in safe demo mode. It selects reviewable laryngoscopy evidence frames, creates ROI crops, and returns an interface-ready evidence payload without requiring private model weights or cloud credentials.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button onClick={handleLoadDemo} className="rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm font-bold text-slate-800 hover:bg-slate-50" disabled={isLoading}>
            <PlayCircle className="mr-2 inline h-4 w-4" /> Load demo case
          </button>
          <button onClick={handleAnalyze} className="rounded-xl bg-slate-950 px-4 py-3 text-sm font-bold text-white hover:bg-slate-800 disabled:opacity-50" disabled={!file || isLoading}>
            {isLoading ? 'Processing...' : 'Analyze video'}
          </button>
        </div>
      </div>
      <div className="mt-6 rounded-3xl border border-dashed border-slate-300 bg-slate-50 p-6">
        <label className="flex cursor-pointer flex-col items-center justify-center gap-3 text-center">
          <FileVideo className="h-10 w-10 text-blue-700" />
          <span className="text-sm font-semibold text-slate-800">Choose MP4 / MOV / AVI video</span>
          <input type="file" className="hidden" accept=".mp4,.mov,.avi" onChange={handleFileChange} disabled={isLoading} />
          <span className="text-xs text-slate-500">Use de-identified video only. Demo mode is for interface review, not clinical use.</span>
        </label>
      </div>
      {file && <div className="mt-3 text-sm font-semibold text-emerald-700">Selected file: {file.name}</div>}
      {message && <div className="mt-3 rounded-xl bg-blue-50 px-4 py-3 text-sm font-medium text-blue-800">{message}</div>}
      {error && <div className="mt-3 rounded-xl bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">{error}</div>}
    </section>
  );
}

export default FileUpload;
