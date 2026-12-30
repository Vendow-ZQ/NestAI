<img align="right" width="78" src="frontend/public/nobi/home-frames/frame-1.png" alt="Nobi，栖巢的空间小助手">

# 栖巢 NestAI

**简体中文** · [English](README.en.md)　　[下载项目 ZIP](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip) · [本地运行](#本地运行)

**室友睡了，我还想读几页。**

栖巢是一款个人空间助手，给住宿舍、租房和共用工位的人。拍一张照片，告诉 Nobi 你想怎么过、哪些东西不能动。它会给你几种改法，帮你挑一件今天就能试的小事。

| 真实宿舍 · 改造前 | 低预算 · 收纳 | 标准预算 · 局部照明 | 预算充足 · 共同布置 |
| :---: | :---: | :---: | :---: |
| ![两排上床下桌之间的宿舍过道](docs/dorm/original.jpg) | ![AI 预览，把过道边的物品收进床下](docs/dorm/low.jpg) | ![AI 预览，书桌亮起暖色台灯](docs/dorm/standard.jpg) | ![AI 预览，窗边绿植与过道地毯](docs/dorm/full.jpg) |

第一张是实拍，右侧三张是基于同一空间的 **AI 改造预览**。留意床架、过道和尽头的窗户。你可以在熟悉的房间里比较不同选择。

**想亲手试试？** [下载 ZIP](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip)，解压后双击 `docs/tour.html`。拖动白线对比原图，切换预算，看看每个方案从哪一步开始。离线案例无需安装、登录或密钥。

## 临时住的地方，也值得过得舒服

栖巢最初来自校园里的观察。工位按位置分，床位按宿舍分。住进去的人却会给自己夹一盏灯、挂一块布，或在桌边给喜欢的小东西腾个位置。

看一眼照片，能发现两排床之间的过道很窄。**照片告诉不了你，谁习惯早睡，谁想在熄灯后再读几页。** 这就是 Nobi 要先聊几句的原因。

## 从一张照片到今晚能做的事

| 01　上传照片 | 02　聊聊日常 | 03　生成方案，预览变化 |
| :---: | :---: | :---: |
| ![上传宿舍实拍，准备开始分析](docs/dorm/upload-zh.jpg) | ![生活方式问答，选择晚上安静读会儿书](docs/dorm/chat-zh.jpg) | ![标准预算方案，把光留在自己的桌上](docs/dorm/result-zh.jpg) |

*当前版本界面，使用本地示例数据复现宿舍案例。以下问答为情境示例。*

**先拍下日常。** 从 Grow 添加一张照片，不用特意收拾。床下的书桌、摆在过道边的杂物、灯和邻床的位置，都是有用的线索。

**再问三件事。** 从想做的事问起，最后再谈限制。

| Nobi 问 | 这位住户的回答示例 |
| --- | --- |
| 睡前，你最想在这里做什么？ | 安静读会儿书。 |
| 现在有什么不方便？ | 灯一开，光就照到了对面的床。 |
| 有哪些东西不能动？ | 床架不能挪，也不能占过道。 |

**让回答改变方案。** 整理过道可以让大家走得更方便，却解决不了夜读的问题。这个例子里，标准预算的局部照明和侧挡板更贴合需求。至于地毯、绿植这些会改变公共区域的物件，留给室友一起决定。

> **Nobi 的第一步**
>
> 先把手边的灯朝书页转一点。再走到过道看一眼，还能直接看见亮着的灯泡吗？

**试过之后再回来。** 把选中的方案留到 Next。打开卡片就能看到完整步骤，点「更新进度」说说哪一步有用。可以补一张照片、请 Nobi 写封回信，也可以告诉它「下次在这间宿舍，记得帮我避开邻床」。

在 **Me** 里，你可以查看、修改、删除这些记忆，或暂停使用。偏好可以只适用于一个空间。个人照片默认私有，主动发布后才会进入社区。

<details>
<summary>案例来源与演示范围</summary>

照片与三档预览取自 NestAI 2026 年中期设计汇报第 32–33 页。操作截图使用当前版本界面和本地示例数据。夜读情境、问答和具体建议为讲解产品流程而编写。预览展示设计可能性，实际改造效果需要住户反馈确认。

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
