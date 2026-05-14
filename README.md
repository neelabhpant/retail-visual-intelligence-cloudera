# Retail Visual Intelligence

Real-time computer-vision platform for retail stores. YOLOv8 person detection and tracking emit structured zone-dwell events; deterministic Python agents (inventory, staffing, historical, recommendation) correlate those events with operational data from a DuckDB store and produce prioritized actions. A FastAPI WebSocket streams annotated frames, detection events, and agent activity to a React + TypeScript dashboard.

## Architecture

```
┌────────── Frontend (React + TS) ──────────┐
│  VideoFeed │ AgentActivityFeed │ Store    │
│            │                   │ Panel    │
└────────────────┬──────────────────────────┘
                 │ WebSocket
┌────────────────▼──────────────────────────┐
│              Backend (FastAPI)            │
│                                           │
│  CV Pipeline (YOLOv8 + BoTSORT)           │
│        │                                  │
│        ▼ detection events                 │
│  Agent Orchestrator                       │
│        │                                  │
│        ▼                                  │
│  Inventory │ Staffing │ Historical │ Reco │
│        │       │          │          │    │
│        └───────┴──────────┴──────────┘    │
│                    │                      │
│                    ▼                      │
│             DuckDB store                  │
└───────────────────────────────────────────┘
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- A retail video clip (mp4) — see [Video & model assets](#video--model-assets)

## Backend setup

```bash
cd backend
python -m venv ../venv
source ../venv/bin/activate
pip install -r requirements.txt
```

Initialize the DuckDB store with seed data:

```bash
python -m backend.data.init_db
```

Run the API + WebSocket server (from the repo root):

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

The YOLOv8 weights (`yolov8s.pt`) are downloaded automatically by `ultralytics` on first run.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

The dev server runs on `http://localhost:5173` and connects to the backend WebSocket at `ws://localhost:8000/ws/stream`.

## Configuration

Copy `.env.example` to `.env` at the repo root and fill in values you want to use:

- `OPENAI_API_KEY` — optional, enables natural-language executive summaries from the recommendation agent.
- `OPENSEARCH_*` — only needed if you wire product recognition to a real OpenSearch index. The default product matcher returns mock results when OpenSearch is not reachable.

## Scenarios

Scenarios live in `backend/config/scenarios/` as JSON. Each scenario specifies a video file, zone polygons, dwell thresholds, and the agent chain. The frontend's scenario selector lists everything in that directory.

To add a scenario:

1. Drop your video file somewhere readable from the backend process.
2. Create a new JSON config modeled on `dwell_convenience_store.json`.
3. Define zones as pixel-space polygons against the first frame of your video.

## Video & model assets

This repo intentionally does not check in video files or the YOLOv8 weights. Provide your own:

- Place your video at the path referenced by the scenario JSON (e.g. `video/your_clip.mp4`).
- `yolov8s.pt` is fetched automatically by ultralytics; no manual download needed.

## Project layout

```
backend/
  main.py                  FastAPI app + WebSocket
  cv_pipeline.py           YOLO + tracking + zone logic
  shrink_detector.py       Suspicious-behavior heuristics
  product_matcher.py       CLIP + OpenSearch product matcher
  agents/                  Inventory, staffing, historical, recommendation, …
  data/init_db.py          DuckDB schema + seed data
  config/scenarios/        Scenario configs (zones, thresholds, agents)
frontend/
  src/
    components/            VideoFeed, AgentActivityFeed, StoreDataPanel, …
    hooks/                 useWebSocket
    types/                 Shared TS types
```

## Tech stack

- **CV**: ultralytics YOLOv8, BoTSORT tracker, Shapely for zone polygons, OpenCV for I/O and annotation
- **Backend**: FastAPI, WebSockets, DuckDB
- **Frontend**: React 19, TypeScript, Tailwind, Vite
- **Optional**: OpenSearch + CLIP for product recognition; OpenAI for summary generation

## License

MIT
