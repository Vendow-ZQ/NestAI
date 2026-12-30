<p align="right"><strong>简体中文</strong>　·　<a href="README.en.md">English</a></p>

![栖巢 NestAI — Your Personal Space Agent · 工位 AI 预览](docs/workspace/nestai.jpg)

<h1 align="center">让空间适应你的生活。</h1>

<p align="center">NestAI 是你的个人空间智能体。它从照片里读懂空间，在对话中了解你的日常，<br>再用你亲自试过、愿意保留的经验，为下一次改变提供建议。</p>

<p align="center"><a href="https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip">下载 NestAI</a>　 · 　<a href="#本地运行">本地运行</a>　 · 　<a href="#技术架构">技术架构</a></p>

<br>

## 照片里看得见一张桌子。看不见你的一天。

上午在双屏上改图，下午做模型，傍晚有了新的结构想法，想立刻画下来。桌子还是那张桌子，工作方式已经换了三次。

**NestAI 从一张真实照片开始。** Nobi 会结合画面里的布局和物品，问你想在这里做什么、哪里不顺手，以及什么必须留下。答案会和照片一起，成为生成方案的依据。

![从上传工位照片、讨论工作习惯到生成空间方案的三个界面](docs/workspace/product-zh.jpg)

<p align="center"><a href="docs/workspace/upload-zh.jpg">空间识别</a>　 · 　<a href="docs/workspace/chat-zh.jpg">生活方式对话</a>　 · 　<a href="docs/workspace/result-zh.jpg">方案预览</a></p>

## 给灵感留一张 A4 纸的位置。

这个工位的主人需要两块屏幕，也要随时接着做手边的模型。真正缺的，是一个想画就能画的地方。

NestAI 为同一空间生成三档预算方案。对照原图，取舍就变得具体了。

<p align="center">
  <img width="24%" src="docs/workspace/original.jpg" alt="工作室工位实拍">
  <img width="24%" src="docs/workspace/low.jpg" alt="低预算预览，归拢零件">
  <img width="24%" src="docs/workspace/standard.jpg" alt="标准预算预览，保留双屏并增加左侧照明">
  <img width="24%" src="docs/workspace/full.jpg" alt="高预算预览，重新分区">
</p>
<p align="center"><sub>从左至右　工位实拍　 / 　低预算　 / 　标准预算　 / 　预算充足　 · 　后三张为 AI 预览</sub></p>

最右边的方案腾出了更多桌面，却少了一块屏幕。**第三张保留了双屏，也给左手边补了一盏灯。** 对这个人来说，能一边看参考图、一边画草图，比多一排收纳更有价值。

在添置任何东西之前，先把键盘往里推一点，铺一张纸，试着画几笔。手肘是否碰到电脑，坐下来就知道了。

## 一次改动，成为下一次建议的起点。

保存在 **Next** 的方案可以随时继续。试过之后，记录哪一步有效，附上新照片，或收一封 Nobi 根据反馈写来的信。

当你确认「这张桌子的左侧要留给手绘」，这条偏好就可以参与下一次工位规划。换到另一个房间，它仍然只属于这张桌子。

**记忆由你决定。** 在 **Me** 中可以查看、修改、删除偏好，或暂停使用记忆。照片默认私有，只有主动发布的内容才会进入社区。

<sub>工位实拍及预览来自 NestAI 2026 年中期设计汇报第 29–30 页。工作情境和对话为案例演绎，当前界面使用本地示例数据。AI 预览仅供比较设计方向。</sub>

---

## 本地运行

[下载源码](https://github.com/Vendow-ZQ/NestAI/archive/refs/heads/main.zip) 或克隆仓库。运行前端需 Node.js 和 pnpm 9，后端使用 Python 3.11。

<details>
<summary><strong>安装与启动</strong>　前端、后端与模型配置</summary>

已解压源码时，从项目根目录执行最后两行即可启动前端。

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

离线工位对比可直接打开 `docs/tour.html`，无需启动服务。

</details>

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

<details>
<summary>构建、测试与部署</summary>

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

</details>

[产品需求](docs/NestAI_PRD_v1.1.md) · [交互设计稿源码](docs/NestAI_v1.1_preview.html) · [本地 API 文档](http://127.0.0.1:8000/docs)
