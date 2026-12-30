# NestAI

[简体中文](README.md) · **English**

NestAI is a personal space assistant that learns how you use your home. Show Nobi a corner, explain what you want to do there, and point out what you want to keep. Nobi suggests a few changes and remembers the ones you choose to keep using.

| Grow · Start with a photo | Next · Try a small change | Me · Review your memories |
| :---: | :---: | :---: |
| [![Grow with a photo upload prompt and community feed](docs/screenshots/grow-en.png)](docs/screenshots/grow-en.png) | [![Next shows two steps for making room to write and an Update progress button](docs/screenshots/next-en.png)](docs/screenshots/next-en.png) | [![Me shows River’s desk preferences, bedtime routine and a letter from Nobi](docs/screenshots/me-en.png)](docs/screenshots/me-en.png) |

*Screenshots from the local development build. The people, illustrations and letter are part of the built-in demo. Select an image to enlarge it.*

## One desk, one evening

> “I’d like to write a few lines before bed, but I always have to clear my desk first. Can we leave the bear where it is?”

1. **Start with the desk as it is.** River adds a photo in Grow. Nobi uses the photo to ask about their routine, what gets in the way and how much they want to spend.
2. **Pick something to try tonight.** Of the three plans, River picks one that costs nothing. Slide the keyboard back, open the notebook and write a line. Does the wrist feel comfortable? The bear stays put.
3. **Come back after trying it.** Opening a saved card in Next shows the full plan. River taps **Update progress** to note which step helped, what felt awkward or how far they got.
4. **Choose what carries over.** In Me, River saves writing before bed as a general routine. Keeping the bear in sight belongs to this desk alone. That distinction matters when River asks about another room.

## Features

| Task | What you can do |
| --- | --- |
| Explore a space | Answer questions based on a photo. Compare low, standard and full budget plans, then preview a change using the original image. |
| Follow through | Save a plan to Next. Record progress and impressions, add a follow-up photo or ask Nobi for a letter. |
| Manage memory and privacy | Review space history and letters in Me. Edit or delete notes, or pause their use. Photos start private. Only published posts appear in the community feed. |
| Interact with Nobi | Tap Nobi for a reaction, use your device’s reduced motion setting and switch between English and Chinese. |

## Try the demo

Use Node.js and pnpm 9. The built-in demo runs entirely in the development frontend. You can explore it without an email address, database or model key.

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
