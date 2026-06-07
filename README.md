# AIHNC-Explorer Demo Package

**AIHNC-Explorer** is a React/Vite + FastAPI demonstration system for **interactive evidence review in laryngoscopy video triage**. 
It links referral-risk outputs to selected evidence frames, glottis-localized ROI views, full-frame/ROI comparison, review cues, and concise verification guidance. 

## System flow ![AIHNC-Explorer system flow](figures/system_flow.png) 

## Interface overview ![AIHNC-Explorer interface](figures/interface.png)

## 1. Backend setup

Open terminal 1:

```bash
python -m venv venv
source venv/bin/activate   # macOS/Linux
# On Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements-demo.txt
python main.py
```

Backend health checks:

```bash
curl http://localhost:8000/
```

## 2. Frontend setup

Open terminal 2:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL, usually:

```text
http://localhost:5173/
```

## 3. UI walkthrough

The result page is organized around the demo:

1. **Evidence review summary**: referral risk, decision, review priority, evidence reliability.
2. **Evidence-frame player + timeline**: selected frames only, so the recording is stable.
3. **ROI / full-frame comparison**: full-frame evidence box beside the glottis ROI crop.
4. **Evidence-linked triage explanation**:
   - Case summary
   - Why this output
   - What clinician should verify
   - Limitations
5. **Detailed frame-level grounding**: collapsed by default as an expandable section.

## 4. Responsible-use note

AIHNC-Explorer supports triage evidence review. It is not an autonomous diagnosis system. Source video review, patient history, and clinician judgment remain required before any clinical action.





