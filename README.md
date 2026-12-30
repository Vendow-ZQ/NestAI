<img align="right" width="78" src="frontend/public/nobi/home-frames/frame-1.png" alt="Nobi，栖巢的空间小助手">

# 栖巢 NestAI

**简体中文** · [English](README.en.md)　　[下载项目 ZIP](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip) · [本地运行](#本地运行)

**想画张草图，先得收拾十分钟。**

栖巢是一款个人空间助手。拍下你的工位、出租屋或家里的一个角落，告诉 Nobi 你平时怎么用它。它会根据照片和你的习惯给出几种改法，陪你从一件小事开始。

| 工位实拍 · 改造前 | 低预算 · 归拢零件 | 标准预算 · 留出画图区 | 预算充足 · 重新分区 |
| :---: | :---: | :---: | :---: |
| ![电脑和模型共用的工作室工位](docs/workspace/original.jpg) | ![AI 预览，收起桌面零件](docs/workspace/low.jpg) | ![AI 预览，左侧增加画图区和照明](docs/workspace/standard.jpg) | ![AI 预览，增加侧板、绿植和分层收纳](docs/workspace/full.jpg) |

左边是工位实拍，右边是基于同一张照片的三档 **AI 改造预览**。如果电脑和模型都得留在手边，你会选哪一种？

**想亲手试试？** [下载 ZIP](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip)，解压后双击 `docs/tour.html`。拖动白线对比原图，切换预算，看看每个方案从哪一步开始。离线案例无需安装、登录或密钥。

## 一张桌子，三种用法

这张桌子来自校园工作室。上午对着屏幕改图，下午切材料做模型，到了晚上，想把刚想到的结构画下来。每次换件事做，都得先给上一件事收尾。

照片里能看见挤在一起的电脑、工具和零件。**只有你知道，那个看起来最占地方的模型，明天一早还要接着做。**

## 从上传照片到选定方案

| 01　上传工位实拍 | 02　聊聊工作习惯 | 03　生成方案，预览变化 |
| :---: | :---: | :---: |
| ![上传工位照片，准备分析](docs/workspace/upload-zh.jpg) | ![生活方式问答，选择随手画张草图](docs/workspace/chat-zh.jpg) | ![标准预算方案，给草图留一块桌面](docs/workspace/result-zh.jpg) |

*当前版本界面，使用本地示例数据复现工位案例。以下问答为情境示例。*

从 **Grow** 添加照片，不用特意收拾。Nobi 会先了解你的日常，再问有哪些限制。

| Nobi 问 | 示例回答 |
| --- | --- |
| 在这张桌上，你最想随时做什么？ | 有想法时，能随手画张草图。 |
| 现在有什么不方便？ | 桌上全是零件，连一张 A4 纸都摊不开。 |
| 有哪些限制？ | 两块屏幕都要用，做到一半的模型也得放在手边。 |

**为什么选中间这档？** 低预算方案收起了散件。标准预算方案还给左侧补了灯，留出画板的位置，右侧两块屏幕依然能用。预算充足的预览里，桌面更宽敞了，却少了一块屏幕。对这个工位的主人来说，第二种更合适。

> **Nobi 的第一步**
>
> 先把键盘往里推一点，在左边铺张纸，画两笔。手肘会碰到电脑吗？

**试过之后再回来。** 把方案留到 Next，打开卡片就能看到完整步骤。点「更新进度」说说哪里顺手，哪里还得调。你可以补一张照片、请 Nobi 写封回信，或让它记住「这张桌子左边要能随时摊开一张 A4 纸」。

在 **Me** 里可以查看、修改或删除记忆，也可以暂停使用。偏好可以只适用于这个工位。个人照片默认私有，主动发布后才会进入社区。

<details>
<summary>案例来源与演示范围</summary>

工位实拍与三档预览取自 NestAI 2026 年中期设计汇报第 29–30 页。工作情境、问答和具体建议为讲解产品流程而编写。预览用于比较设计方向，实际效果需要使用者反馈确认。

</details>

## 本地运行

### 先试 Next 和 Me

使用 Node.js 和 pnpm 9。以下命令从 GitHub 克隆项目并启动前端。若已经解压 ZIP，直接在解压后的项目根目录运行最后两行。内置书桌样例无需邮箱、数据库或模型密钥。

```bash
git clone https://github.com/Vendow-ZQ/NestAI.git
cd NestAI
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend dev --host 127.0.0.1 --port 5197 --strictPort
```

打开 [Grow](http://127.0.0.1:5197/grow?demo=1) · [书桌方案](http://127.0.0.1:5197/next?demo=1#desk) · [小禾的记忆](http://127.0.0.1:5197/me?demo=1)。示例修改保存在当前标签页的会话中，可以随时重置。

### 用自己的照片体验

保留前端运行，在项目根目录另开终端。以下命令适用于 macOS 和 Linux。使用默认开发配置，留空 Supabase 相关变量。

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python local.py
```

打开 [本地登录页](http://127.0.0.1:5197/login)，选择「跳过邮箱，进入本地体验」。请使用上面的地址和端口。该入口仅由 [local.py](backend/local.py) 在本机开发模式提供，数据保存在 SQLite 和本地文件中。

真实视觉分析、方案生成、出图和回信需要相应的模型服务。参照 [环境变量模板](backend/.env.example) 配置 `backend/.env`，核对服务地址、密钥及模型名称，重启后端。使用外部模型时，相关照片或文字会发送给所选服务。

## 技术架构

```mermaid
flowchart TD
    UI["React · TypeScript · Vite · Zustand"] -->|REST| API["FastAPI"]
    API --> Auth["Supabase Auth · 邮箱验证码"]
    API --> Vision["照片分析与动态问卷"]
    API --> Flow["LangGraph · 方案、预览与回信"]
    Vision --> Models["视觉、文本与图像模型"]
    Flow --> Models
    API --> DB["SQLAlchemy · SQLite 或 Postgres"]
    API --> Files["StorageService · 本地文件或私有存储桶"]
```

- **请求与任务**　[前端页面](frontend/src/pages) 调用 [API](backend/app/api)。后端校验会话及资源归属，出图和回信任务按 ID 查询，刷新后可以找回进度。
- **模型工作流**　[视觉服务](backend/app/services/vision_service.py) 通过 P001 分析照片。[LangGraph](backend/app/workflows/nestai_graph.py) 编排 P002 方案、P003 图像提示词和 P004 回信。可在 [prompts](prompts) 查看各阶段的输入输出约定。
- **记忆与数据**　[记忆服务](backend/app/services/memory_service.py) 按用户和空间筛选已确认的偏好。暂停使用时不将这些偏好加入提示词。[存储服务](backend/app/services/storage_service.py) 负责原图与生成图的读写。

### 开发检查

在项目根目录运行，需先安装上面的前后端依赖。

```bash
pnpm --dir frontend build
cd backend
source .venv/bin/activate
python -m pip install pytest
python -m pytest -q test_regressions.py
```

### 云部署

前端通过 [Vercel](vercel.json) 部署，`VITE_API_BASE_URL` 指向 [Render](render.yaml) 上的 FastAPI。Supabase 提供邮箱登录、Postgres 和私有图片存储。服务角色密钥和模型密钥只放在后端。

部署前请阅读[账号与图片迁移](docs/Account_upgrade.md)和[部署手册](docs/Vercel_Render_Supabase_SOP.md)。对外开放前需配置可向普通用户发码的 SMTP，并验证真实模型链路。

[产品需求](docs/NestAI_PRD_v1.1.md) · [交互设计稿源码](docs/NestAI_v1.1_preview.html) · [本地 API 文档](http://127.0.0.1:8000/docs)
