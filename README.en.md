<p align="right"><a href="README.md">简体中文</a>　·　<strong>English</strong></p>

![NestAI — Your Personal Space Agent · AI workspace preview](docs/workspace/nestai.jpg)

<h1 align="center">A space that adapts to your life.</h1>

<p align="center">NestAI is your personal space agent. It sees your space through photos, learns your routines through conversation,<br>and draws on the changes you choose to remember when planning what comes next.</p>

<p align="center"><a href="https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip">Download NestAI</a>　 · 　<a href="#run-locally">Run locally</a>　 · 　<a href="#architecture">Architecture</a></p>

<br>

## A photo shows the desk. It misses the day.

In the morning, you revise drawings across two screens. In the afternoon, you build a model. By evening, you have an idea for a new structure and want to sketch it before it slips away. One desk has already done three jobs.

**NestAI starts with a photo of your space.** Nobi uses the layout and objects in view to ask what you want to do, what gets in the way and what has to stay. Your answers shape the plans alongside the image.

![Three views of NestAI showing photo upload, a conversation about work habits and the generated plan](docs/workspace/product-en.jpg)

<p align="center"><a href="docs/workspace/upload-en.jpg">Spatial analysis</a>　 · 　<a href="docs/workspace/chat-en.jpg">Lifestyle chat</a>　 · 　<a href="docs/workspace/result-en.jpg">Plan preview</a></p>

## Room for a single sheet of paper.

The designer at this workstation needs both screens and a half-built model within reach. What’s missing is a clear stretch of desk where a sketch can begin at any moment.

NestAI generates three plans at different budgets. Seeing each one against the original makes the trade-offs visible.

<p align="center">
  <img width="24%" src="docs/workspace/original.jpg" alt="Original studio workstation">
  <img width="24%" src="docs/workspace/low.jpg" alt="Low budget preview with loose parts put away">
  <img width="24%" src="docs/workspace/standard.jpg" alt="Standard preview with two screens and a lamp on the left">
  <img width="24%" src="docs/workspace/full.jpg" alt="Full budget preview with a new layout">
</p>
<p align="center"><sub>Original photograph　 / 　Low　 / 　Standard　 / 　Full　 · 　The last three images are AI previews.</sub></p>

The far-right plan opens up more surface area, but one screen disappears. **The third image keeps both screens and adds light on the left.** For this designer, being able to glance at a reference while sketching matters more than another shelf.

The first change costs nothing. Slide the keyboard back, lay down a sheet of A4 paper and draw a few lines. You’ll know straight away if your elbow bumps the laptop.

## What works today informs the next plan.

A plan saved to **Next** stays available between sessions. Record what worked, add a new photo or ask Nobi for a letter reflecting on the change.

Confirm a preference like “Keep the left side clear for sketching” and NestAI can use it the next time you revisit this desk. A preference saved for this workspace stays here when you move on to another room.

**You control what Nobi remembers.** Review, edit or delete preferences in **Me**, or pause memory altogether. Photos are private by default. Only posts you publish appear in the community feed.

<sub>Workspace photo and previews from pages 29–30 of the NestAI 2026 midterm design review. The routine and conversation illustrate the case. Screens show the current interface with sample data. AI previews represent design possibilities.</sub>

---

## Run locally

[Download the source](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip) or clone the repository. The frontend uses Node.js and pnpm 9. The backend uses Python 3.11.

<details>
<summary><strong>Installation</strong>　Frontend, backend and model configuration</summary>

If you extracted the ZIP, run the last two commands from the project root to start the frontend.

```bash
git clone https://github.com/Vendow-ZQ/NestAI.git
cd NestAI
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend dev --host 127.0.0.1 --port 5197 --strictPort
```

Open [Grow](http://127.0.0.1:5197/grow?demo=1), [the desk plan](http://127.0.0.1:5197/next?demo=1#desk) or [River’s memories](http://127.0.0.1:5197/me?demo=1). Select **EN** in the upper right. Demo edits stay in the current tab’s session and can be reset.

### Try your own photo

Keep the frontend running. Open a second terminal at the repository root. These commands assume macOS or Linux, the default development settings and empty Supabase variables.

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python local.py
```

Open [local sign-in](http://127.0.0.1:5197/login) and select **Skip email · Try locally**. Use the exact host and port above. Only [local.py](backend/local.py) enables this sign-in path for local development. Data lives in SQLite and local files.

Live vision, planning, image generation and letters require compatible model services. Use the [environment template](backend/.env.example) to configure provider URLs, keys and model names in `backend/.env`, then restart the backend. External providers receive the photos or text needed for the requested task.

Open `docs/tour.html` to compare workstation previews offline without running a server.

</details>

## Architecture

```mermaid
flowchart TD
    UI["React · TypeScript · Vite · Zustand"] -->|REST| API["FastAPI"]
    API --> Auth["Supabase Auth · email codes"]
    API --> Vision["Photo analysis and adaptive questions"]
    API --> Flow["LangGraph · plans, previews and letters"]
    Vision --> Models["Vision, language and image models"]
    Flow --> Models
    API --> DB["SQLAlchemy · SQLite or Postgres"]
    API --> Files["StorageService · local files or private bucket"]
```

- **Requests and jobs** — The [web app](frontend/src/pages) calls the [API](backend/app/api), which checks sessions and resource ownership. Image and letter jobs have IDs so the client can retrieve their progress after a refresh.
- **Model workflows** — The [vision service](backend/app/services/vision_service.py) analyzes photos with P001. [LangGraph](backend/app/workflows/nestai_graph.py) coordinates planning (P002), image prompts (P003) and letters (P004). The [prompt files](prompts) describe each stage’s inputs and outputs.
- **Memory and storage** — The [memory service](backend/app/services/memory_service.py) selects confirmed notes for the current user and space. Pausing memory keeps these notes out of prompts. The [storage service](backend/app/services/storage_service.py) handles originals and generated images.

<details>
<summary>Build, test and deploy</summary>

### Development checks

Run from the repository root after installing the dependencies above.

```bash
pnpm --dir frontend build
cd backend
source .venv/bin/activate
python -m pip install pytest
python -m pytest -q test_regressions.py
```

### Cloud deployment

The [Vercel frontend](vercel.json) uses `VITE_API_BASE_URL` to reach FastAPI on [Render](render.yaml). Supabase provides email authentication, Postgres and private image storage. Keep service role and model keys on the backend.

Review the [account and image migration guide](docs/Account_upgrade.md) and [deployment guide](docs/Vercel_Render_Supabase_SOP.md) before deploying. Configure SMTP for users outside the team and verify the live model workflow before public release.

</details>

[Product requirements](docs/NestAI_PRD_v1.1.md) · [Interactive design source](docs/NestAI_v1.1_preview.html) · [Local API docs](http://127.0.0.1:8000/docs)
