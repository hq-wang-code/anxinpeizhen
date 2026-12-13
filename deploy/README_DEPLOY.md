# 安心陪诊 · 上线与在线演示手册

> 说明：本仓库的构建沙箱**无公网入站能力、也无云账号/域名权限**，因此无法直接签发一个长期可访问的公网地址。
> 下面给出三种可落地的上线方式与**可复制的命令**，任选其一即可得到稳定的在线演示地址。
> 所有方式都基于本安装包内已就绪的代码与演示数据。

演示账号：`user_demo/123456`、`companion_demo/123456`、`admin_demo/admin123`。

---

## 方式一：单容器 Docker（推荐，最稳、最少依赖）

前置：一台可访问公网的云主机（华为云 ECS / 阿里云 ECS 等），已安装 Docker 与 Compose。

```bash
# 上传并解压安装包
unzip anxinpeizhen_install_*.zip && cd anxinpeizhen

# 后台构建并启动
docker compose up -d --build

# 查看状态（健康检查为 healthy 即稳定）
docker compose ps
```

访问：`http://<云主机公网IP>:8000`

- 数据持久化在 `./data/db.sqlite3`，重启不丢；空库首次启动会自动写入演示数据。
- 云主机**安全组需放行 8000 端口**。
- 常见问题：若打不开，检查安全组、`docker compose logs -f web`。

> 如需 80/443 + 域名 + HTTPS，见方式二，或在 compose 中追加 nginx / Caddy 服务（`deploy/` 已提供配置）。

---

## 方式二：云主机 + Gunicorn + Nginx + HTTPS（有域名时）

```bash
# 1) 上传解压后进入目录，创建虚拟环境并安装
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt gunicorn
python manage.py migrate
python manage.py seed_demo        # 仅首次
python manage.py collectstatic --noinput

# 2) 启动 gunicorn（生产设置）
export DJANGO_SETTINGS_MODULE=config.settings.prod
export DJANGO_SECRET_KEY="$(python -c 'import secrets;print(secrets.token_urlsafe(48))')"
export DJANGO_ALLOWED_HOSTS="demo.your-domain.com"
export SERVE_STATIC=0
gunicorn config.wsgi:application -c gunicorn.conf.py   # 监听 0.0.0.0:8000
```

配置 Nginx（使用 `deploy/nginx.conf`，把 `server_name` 改成你的域名、把 `proxy_pass` 指向 `127.0.0.1:8000`、`alias` 指向 `staticfiles/` 绝对路径）：

```bash
sudo cp deploy/nginx.conf /etc/nginx/conf.d/anxin.conf
sudo nginx -t && sudo systemctl reload nginx
# 申请证书（自动配置 HTTPS）
sudo certbot --nginx -d demo.your-domain.com
```

用 systemd 守护 gunicorn（`Restart=always`），并用 `certbot renew` 定时续证，即可长期稳定在线。

---

## 方式三：评审期临时公网地址（最快，几分钟）

在本机（或内网服务器）先启动站点：

```bash
python manage.py runserver 0.0.0.0:8000
```

再开一条命令，用内网穿透生成临时公网 HTTPS 地址（评审期间可用）：

```bash
# 方案 A：Cloudflare 快速隧道（无需注册，输出 https://xxx.trycloudflare.com）
cloudflared tunnel --url http://127.0.0.1:8000

# 方案 B：ngrok（需账号，输出 https://xxx.ngrok-free.app）
ngrok http 8000
```

- 该地址在隧道进程存活期间有效，适合评审当天演示；关闭进程即失效。
- 需要长期固定地址，请用方式一/二绑定域名。

---

## 华为云 ECS 一步到位（方式一）

1. 购买 ECS（可用比赛代金券），系统选 Linux，开放安全组入方向 `8000`（或 `80/443`）。
2. 用 `scp` 上传 `anxinpeizhen_install_*.zip`，`unzip` 后 `docker compose up -d --build`。
3. 浏览器访问 `http://<ECS 公网IP>:8000`，用 `admin_demo/admin123` 演示后台与大屏。

---

## 稳定性检查清单

- [ ] 进程守护：Docker `restart: unless-stopped` 或 systemd `Restart=always`
- [ ] 健康检查：`docker compose ps` 显示 healthy；或 `curl -f http://IP:8000/login/`
- [ ] 数据备份：定期备份 `./data/db.sqlite3`（或 MySQL 备份）
- [ ] 日志：`docker compose logs -f web` / gunicorn `accesslog`、`errorlog`
- [ ] 演示前预跑一遍核心闭环：登录 → 下单 → 接单 → 打卡 → 小结 → 确认 → 评价
- [ ] 若并发较高：gunicorn `workers=3` 可调大；静态资源交给 Nginx
- [ ] 敏感信息：生产务必设置强 `DJANGO_SECRET_KEY`，不要提交 `.env`

---

## 为什么需要你自己提供服务器/域名

公网可访问地址必须由一个具备**公网 IP 与入站端口**的环境承载，并绑定域名/证书。
当前构建沙箱只能本机运行、无公网入站与云账号，故无法代为生成稳定的公网 URL。
按上面任一方式在**你的云主机**上执行命令即可得到正式演示地址；如需，我可继续：
- 生成 Docker 化的一键部署命令清单；
- 提供 GitHub Actions 自动部署到指定云平台的配置；
- 针对你的云厂商（华为云/阿里云/腾讯云）给出逐步图文步骤。