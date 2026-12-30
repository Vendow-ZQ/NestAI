# 栖巢 NestAI

**简体中文** · [English](README.en.md)

栖巢是一款懂你生活习惯的个人空间助手。拍下常用的一角，告诉 Nobi 你想在这里做什么、舍不得挪走什么。它会给出几种改法，陪你试一试，再记住你觉得顺手的那一种。

| Grow · 拍下日常 | Next · 试一个办法 | Me · 看看 Nobi 记得什么 |
| :---: | :---: | :---: |
| [![栖巢首页，添加照片入口和社区动态](docs/screenshots/grow-zh.png)](docs/screenshots/grow-zh.png) | [![睡前书写方案，包含两步调整和更新进度按钮](docs/screenshots/next-zh.png)](docs/screenshots/next-zh.png) | [![小禾的书桌偏好、睡前习惯和 Nobi 的回信](docs/screenshots/me-zh.png)](docs/screenshots/me-zh.png) |

*以上为本地开发版的实际截图。人物、空间插画和回信均来自内置示例。点击图片可放大。*

## 从一张书桌开始

> “我想睡前写几行字，可每次都得先收拾桌子。还有，能不能别动那只小熊？”

1. **拍下现在的样子。** 小禾在 Grow 添加一张书桌照片。Nobi 根据照片提几个问题，了解她的日常、想改变的地方和预算。
2. **选一个今晚能试的办法。** 小禾比较三档方案，选了不用花钱的一种。把键盘往里推，摊开笔记本，试写一行，看看手腕舒不舒服。小熊还在原处。
3. **回来告诉 Nobi。** 小禾打开 Next 里保存的卡片，直接看到完整步骤。点「更新进度」，就能说哪一步顺手，哪一步还有点麻烦。做了一半也可以记下来。
4. **决定下次要记住什么。** 在 Me 里，小禾把「睡前喜欢写几行字」记为日常，把「抬头能看见小熊」留给这张书桌。以后换个房间，偏好也有各自的适用范围。

## 产品功能

| 场景 | 可以做什么 |
| --- | --- |
| 空间分析与预览 | 根据照片生成问题，结合回答对比低预算、标准预算和预算充足三档方案。选定后可用原图生成改造预览。 |
| 行动与回信 | 主动保存的方案进入 Next。记录进度和感受后，可补充照片或请 Nobi 写封回信。 |
| 记忆与隐私 | 在 Me 查看空间记录和来信，编辑或删除偏好，也可暂停使用记忆。个人照片默认私有，主动发布的内容才会出现在社区。 |
| 陪伴与语言 | Nobi 会回应轻触，支持减少动态效果。界面可随时切换中文和英文。 |

## 体验示例

使用 Node.js 和 pnpm 9，在终端运行以下命令。浏览内置示例只需前端，无需邮箱、数据库或模型密钥。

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
