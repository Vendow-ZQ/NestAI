# 账号与图片迁移

前后端需一起升级。先在独立环境验证，再切换生产流量。旧版匿名登录、公开图片直链和直接提交回信正文的接口已停用。

## 部署前

1. 备份 Postgres 和 Storage。使用拥有 NestAI 表的后端数据库角色。新版本启动时用 SQLAlchemy 添加 login_sessions、uploaded_images、saved_actions 和 generation_jobs 四张表，并对所有 NestAI 表启用行级安全。核对已有策略，确保 anon 和 authenticated 角色无法通过 Data API 直接读写这些表。后端按已验证账号检查归属。
2. 将 nestai-uploads 设为[私有存储桶](https://supabase.com/docs/guides/storage/buckets/fundamentals)，核对对象策略，清理旧公开链接缓存。保持 PUBLIC_BASE_URL 和 CORS_ORIGINS 与实际部署一致。只在服务端配置 SUPABASE_SERVICE_ROLE_KEY。
3. 在 Supabase Auth 启用 [Email OTP](https://supabase.com/docs/guides/auth/auth-email-passwordless)，将 Magic Link 邮件模板改为包含 {{ .Token }} 的验证码邮件。配置发件服务和频率限制。后端设置 SUPABASE_URL 和 SUPABASE_PUBLISHABLE_KEY。已有部署未设置后者时会使用服务端的 service role key 请求 Auth。本地 SQLite 开发也要配置 Auth，使用本地文件时设 STORAGE_BACKEND=local。
4. 核对旧账户邮箱归属。登录会匹配已验证的同名邮箱。旧版邮箱为自行填写，存在争议或无邮箱的档案须先隔离并经人工核对，不能依据昵称合并。旧版收藏只保存在浏览器内存，升级后需重新收藏。旧会话和回信保留。

## 历史图片

新版默认拒绝未登记图片。旧版会话中的 URL 只能作为候选线索。先启动新后端完成建表，再在 backend 目录导出清单到仓库以外的私有位置。

```bash
umask 077
python migrate_images.py > "$HOME/nestai-review.json"
```

清单为对象路径到用户 ID 的映射。工具自动排除多账号冲突、无邮箱、非标准文件名和已登记对象。对照可信的上传记录或用户确认结果，删除所有归属不明的条目。仅导入已核对的映射。

```bash
python migrate_images.py --apply-reviewed "$HOME/nestai-review.json"
```

导入不会移动文件或覆盖已有登记。核对历史公开帖子是否仍有发布许可，撤下许可不明的帖子。用两个测试账号检查原图仅本人可见、发布图片可见、取消公开后无法再读取。旧图片未登记前，相关预览和图片生成不可用。

## 任务生命周期

- POST /api/sessions/{id}/feedback 在同一个事务中保存反馈、实际进度和回信任务。前端刷新只查询任务。重复提交当前相同反馈会复用正在生成或已完成的回信。
- POST /api/sessions/{id}/generate-images 返回任务 ID。GET /api/sessions/{id}/jobs/{jobId} 返回执行状态。结果页可从会话恢复出图任务。
- 后台执行使用 FastAPI 进程内工作线程和独立数据库连接。进程退出会中止执行。超过 15 分钟的任务会在查询或重试时标为失败，用户可重新提交。过期任务不能覆盖重试结果。没有独立队列或自动重放。
- OTP 登录返回 12 小时有效的会话令牌。前端存于 sessionStorage，退出时服务端撤销令牌。认证信息不放进图片 URL。

## Render 预览隔离

Render PR 预览会继承基础服务的环境变量。仅对已审核的仓库内分支启用手动预览。IS_PULL_REQUEST=true 时使用 RENDER_SERVICE_ID 生成专属 PostgreSQL schema 和 Storage 对象前缀。缺失有效的服务 ID 或未连接 PostgreSQL 时启动失败。预览与生产共用 Supabase Auth 和模型额度，使用测试邮箱和非私人样图。预览停止后单独核对测试数据的保留与清理。

开始联调前检查预览地址的 /health 返回 preview=true，并确保前端 VITE_API_BASE_URL 指向该预览地址。生产地址的健康接口只表示进程响应，不能替代验证码、图片、模型调用和回信的验证。
