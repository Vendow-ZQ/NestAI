<img align="right" width="78" src="frontend/public/nobi/home-frames/frame-1.png" alt="Nobi, your space companion">

# NestAI

[简体中文](README.md) · **English**　　[Download ZIP](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip) · [Run locally](#run-locally)

**A quick sketch takes ten minutes of tidying.**

NestAI is a personal space assistant. Show Nobi a photo of your workstation, rental or a corner at home. Tell it how you use the space. Compare a few ways to make it work for you and start with one small change.

| Studio desk · Original | Low · Organize parts | Standard · Sketching area | Full · New layout |
| :---: | :---: | :---: | :---: |
| ![A studio workstation shared by a computer and a physical model](docs/workspace/original.jpg) | ![AI preview with loose parts put away](docs/workspace/low.jpg) | ![AI preview with a lamp and drawing area on the left](docs/workspace/standard.jpg) | ![AI preview with a side panel, plants and shelving](docs/workspace/full.jpg) |

The first image is a real workstation. The next three are **AI previews** based on that photo. Which would you choose if you needed both your computer and your model within reach?

**Try it offline.** [Download the ZIP](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip), extract it and open `docs/tour.html`. Drag the divider across the photo, switch budgets and see where each plan starts. No installation, account or API key required.

## One desk, three ways to work

At this campus studio desk, mornings are for revising drawings on screen. Afternoons are for cutting model parts. By evening, a new idea needs sketching, but each switch means packing up the previous task.

A photo shows the tools and parts crowding the keyboard. **Only you know that the model taking up all that room is the first thing you’ll reach for tomorrow.**

## From a photo to a plan

| 01　Upload the desk photo | 02　Talk about work habits | 03　Generate and preview a plan |
| :---: | :---: | :---: |
| ![Workstation photo ready for analysis](docs/workspace/upload-en.jpg) | ![Choosing to sketch an idea in the lifestyle chat](docs/workspace/chat-en.jpg) | ![Standard plan with space for sketching](docs/workspace/result-en.jpg) |

*Current interface with local sample data. The conversation below illustrates the workstation scenario.*

Add a photo in **Grow**. Leave the desk as it is. Nobi asks about your routine before getting into constraints.

| Nobi asks | Example answers |
| --- | --- |
| What would you like to do at a moment’s notice? | Sketch an idea while it’s fresh. |
| What gets in the way? | There are so many parts on the desk that I can’t put down a sheet of A4 paper. |
| Any limits? | I use both screens and need the half-built model close by. |

**Why pick the middle option?** The low-budget plan clears loose parts. The standard plan adds a light and a drawing surface on the left while keeping both screens on the right. The full-budget preview opens up more space, but one screen disappears. For this person, the middle option fits best.

> **A first step from Nobi**
>
> Slide the keyboard back a little. Put a sheet of paper on the left and sketch a few lines. Does your elbow bump the laptop?

**Come back after trying it.** Save a plan to Next and open its card for the full steps. Tap **Update progress** to say what worked. Add a photo, ask Nobi for a letter or save a preference for this desk, such as “Keep enough space on the left for a sheet of A4 paper.”

In **Me**, review, edit or delete memories, limit a preference to this desk or pause memory altogether. Photos start private. Only posts you publish appear in the community feed.

<details>
<summary>Case study and demo credits</summary>

The photo and three previews come from pages 29–30 of NestAI’s 2026 midterm design review. The work routine, answers and advice illustrate the product flow. The previews show design possibilities. A follow-up with the user would establish what changed in practice.

</details>

## Run locally

### Try Next and Me first

Use Node.js and pnpm 9. These commands clone the project and start the frontend. If you extracted the ZIP, run just the last two commands from the project root. The built-in desk demo needs no email, database or model key.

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

[Product requirements](docs/NestAI_PRD_v1.1.md) · [Interactive design source](docs/NestAI_v1.1_preview.html) · [Local API docs](http://127.0.0.1:8000/docs)
