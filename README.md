# SendAI

Indoor commercial gym boulders. Photograph a problem, confirm the holds, get a numbered sequence sized to you.

Python OpenCV and NumPy read holds. A graph search with reach envelopes from your height, ape index or wingspan, and Font grade writes the beta. Copy is templated from those numbers. No LLMs, no neural nets, no cloud vision APIs.

The product is a mobile-first dark gym web app in front of that pipeline, served by FastAPI.

## What you do

1. Photograph or upload the wall.
2. Pick the problem colour if more than one cluster comes back.
3. Confirm start, used, and finish. Tap to fix anything detection got wrong. Add missed holds.
4. Enter height, ape index or wingspan, and Font grade. Tap two points on a known length for scale (otherwise centimetres use a labelled 12 cm hold-width assumption).
5. Walk the numbered sequence.

No vision API keys. Height and scale are yours to set on each problem.

## Layout

| Path | Role |
| --- | --- |
| `sendai/detect.py` | Decode the photo; propose holds and colour clusters |
| `sendai/geometry.py` | Scale cue, wingspan, reach envelope |
| `sendai/sequence.py` | Graph search over confirmed holds |
| `sendai/coach.py` | Templated climber-language copy from geometry |
| `sendai/pipeline.py` | Detect and plan orchestration |
| `server/app.py` | `POST /api/detect`, `POST /api/plan`, gym UI |
| `web/` | Vite + React gym UI |

Detection, sequence search, and coach templates are stable interfaces. Fill those modules without changing field names the UI already consumes.

## Run

Python 3.11+, [uv](https://docs.astral.sh/uv/) 0.13+, and Node 22.

```bash
uv sync
cd web && npm install && npm run build && cd ..
uv run uvicorn server.app:app --reload --port 8000
```

Open `http://127.0.0.1:8000`. For UI work, run `npm run dev` in `web/` (proxies `/api` to port 8000) alongside uvicorn.

```bash
uv run pytest
```

Installs are locked in `uv.lock`. `uv sync --locked` fails if that file is stale. pip still works during the transition: `pip install -e ".[dev]"` or `pip install -r requirements-dev.txt && pip install -e .`.

## Out of this version

Outdoor rock, video form analysis, social sharing, training plans.
