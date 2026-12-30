<img align="right" width="78" src="frontend/public/nobi/home-frames/frame-1.png" alt="Nobi, your space companion">

# NestAI

[简体中文](README.md) · **English**　　[Download ZIP](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip) · [Run locally](#run-locally)

**My roommate is asleep. I’d like to read a few more pages.**

NestAI is a personal space assistant for people living in dorms, renting rooms or sharing workspaces. Show Nobi a photo, explain what you want to do there and tell it what has to stay. Compare a few options and pick one small change you can try today.

| Original photo | Low · Storage | Standard · Lighting | Full · Shared space |
| :---: | :---: | :---: | :---: |
| ![Narrow aisle between two rows of loft beds](docs/dorm/original.jpg) | ![AI preview with belongings tucked under the beds](docs/dorm/low.jpg) | ![AI preview with warm light at each desk](docs/dorm/standard.jpg) | ![AI preview with plants and a rug in the shared aisle](docs/dorm/full.jpg) |

The first image is a real dorm. The next three are **AI previews** of the same room. Follow the bed frames, the aisle and the window at the far end as you compare the options.

**Try it offline.** [Download the ZIP](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip), extract it and open `docs/tour.html`. Drag the divider across the photo, switch budgets and see where each plan starts. No installation, account or API key required.

## Temporary rooms are where life happens

NestAI began with a campus observation. Someone assigns you a bed or a workstation. You clip on a lamp, hang a curtain or make room for a small object you love. Little by little, the place starts to feel like yours.

The photo shows a narrow aisle between two rows of beds. **It can’t tell you who falls asleep early and who likes to read late.** That’s why Nobi asks.

## From a photo to something you can try tonight

| 01　Upload a photo | 02　Talk about daily life | 03　Generate a plan and preview |
| :---: | :---: | :---: |
| ![A dorm photo ready for analysis](docs/dorm/upload-en.jpg) | ![Choosing to read before bed in the lifestyle chat](docs/dorm/chat-en.jpg) | ![A standard budget plan to keep light on the desk](docs/dorm/result-en.jpg) |

*Current interface with local sample data. The conversation below illustrates the dorm scenario.*

**Start with an ordinary day.** Add a photo in Grow. Leave the room as it is. The desk under the bed, belongings near the aisle and the distance to the next bed all offer clues.

**Talk through three questions.** Nobi asks about the routine you want before getting into constraints.

| Nobi asks | Example answers |
| --- | --- |
| What would you like to do before bed? | Read for a while. |
| What gets in the way? | My light shines straight across the aisle onto the opposite bed. |
| What needs to stay as it is? | The beds have to stay put and the aisle has to stay clear. |

**See how the answers shape the plan.** Storage would clear the aisle, but the light would still reach the other bed. Here, the standard plan’s task lighting and side panel address the reader’s concern. Plants and a rug can wait until everyone has a say.

> **A first step from Nobi**
>
> Angle your lamp down toward the page. Step into the aisle. Can you still see the bare bulb?

**Come back after trying it.** Save a plan to Next. Open the card for the full steps and tap **Update progress** to say what worked. Add a photo, ask Nobi for a letter or save a note for this room, such as “Keep the light away from the opposite bed.”

In **Me**, review, edit or delete memories, limit a preference to one space or pause memory altogether. Photos start private. Only posts you publish appear in the community feed.

<details>
<summary>Case study and demo credits</summary>

The photo and three previews come from pages 32–33 of NestAI’s 2026 midterm design review. The screenshots show the current interface with local sample data. The reading scenario, answers and advice were written to illustrate the flow. The previews show design possibilities. Only a follow-up with the residents can establish what changed in practice.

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
