# 部署到 Render（免费，固定 https 网址，别人电脑直接打开）

> 目标：得到形如 `https://anxinpeizhen.onrender.com/login/` 的**固定公网网址**，
> 别人电脑用浏览器直接打开，所有页面（用户端/陪诊师端/后台/大屏）可用，无需买服务器。
> 已内置 `render.yaml`（Docker 部署），无需手写命令。

## 前置
- 一个 **GitHub 账号**（免费）
- 一个 **Render 账号**（用 GitHub 登录即可，免费）

## 第 1 步：把代码放到 GitHub
1. 打开 https://github.com/new ，新建仓库（Repository name 例如 `anxinpeizhen`，选 Private 或 Public 均可）。
2. 进入仓库页面，点 **“uploading an existing file”**（或 Add file → Upload files）。
3. 把本项目文件夹（解压后的 `安心陪诊` 里的**所有内容**）拖进上传区：
   - 需要包含：`manage.py`、`requirements.txt`、`Dockerfile`、`render.yaml`、`config/`、`apps/`、`templates/`、`static/`、`deploy/`、`gunicorn.conf.py`、`.dockerignore` 等
   - **不要**上传 `.venv/`、`staticfiles/`、`dist/`、`__pycache__/`（GitHub 网页拖拽也尽量避开）
4. 点 **Commit changes** 提交。

## 第 2 步：在 Render 一键创建
1. 打开 https://dashboard.render.com ，用 GitHub 登录。
2. 点 **New +** → **Blueprint**。
3. 选择刚才的 GitHub 仓库 → Render 会自动读取 `render.yaml` → 点 **Apply / Create**。
   - 若没有 Blueprint 选项：点 **New + → Web Service** → 选仓库 → Render 会自动识别 **Docker**（Dockerfile + 端口自动识别）→ Plan 选 **Free** → Create。
4. 首次构建约 3–5 分钟（安装依赖、迁移、灌演示数据、收集静态）。

## 第 3 步：拿到网址并使用
- 构建完成后，Render 顶部会显示网址，例如：
  `https://anxinpeizhen.onrender.com`
- 别人电脑直接打开 `https://你的名字.onrender.com/login/`
- 账号：
  - 就诊用户 `user_demo / 123456`（也可点“注册”）
  - 陪诊师 `companion_demo / 123456`
  - 管理员 `admin_demo / admin123`（后台 `/ops/`，大屏 `/dashboard/`）

## 免费版须知（重要）
- **休眠**：免费实例约 15 分钟无访问会休眠；**下一次打开需等 ~30 秒冷启动**，之后正常。评审前先自己打开一次“预热”。
- **数据**：免费层使用临时磁盘，重启/重新部署会重置数据；系统在“空库时自动灌演示数据”，所以每次都能正常演示，但用户新增的数据不保证长期保留。
- 要**数据永久保留 + 不休眠**：升级 Render 付费（加持久磁盘）或改接免费 Postgres（需改 settings，可再找我配）。

## 常见问题
- 构建失败：多为缺少 `Dockerfile`/`render.yaml` 或上传不全；确保根目录有 `manage.py`、`Dockerfile`、`render.yaml`。
- 打开 403 CSRF：已放行 `https://*.onrender.com`；若换域名，把域名告诉我再加白名单。
- 页面无样式：确认环境变量 `SERVE_STATIC=1` 与 `collectstatic` 已在容器启动时执行（entrypoint 已包含）。

## 备选（不想用 GitHub）
- **PythonAnywhere**（免费、可上传 zip、支持 SQLite 持久）：可上传 `安心陪诊_源码.zip` 解压运行，但需手动配置 WSGI 与静态映射；需要的话我另给逐步清单。
- **Railway / Koyeb**：同样支持 Docker；生成固定 https 网址，操作类似（New Project → 选仓库/上传 → Docker）。