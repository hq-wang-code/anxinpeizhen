# 安心陪诊 · 客户交付与运维手册

> 本产品为真实可运行的 Django Web 应用，不是前端模拟演示。客户可直接注册、下单、陪诊师接单履约、管理员维护数据与大屏。

## 一、客户如何使用
1. 打开站点 → 「注册」创建就诊用户（账号建议用手机号）→ 登录。
2. 首页「立即预约」→ 选服务与院区 → 选档期 → 确认并支付（托管）→ 订单详情看进度。
3. 陪诊师由平台在后台开通/审核后，在「接单大厅」接单、打卡、提交小结。
4. 用户「确认履约」后自动结算，并可评价/投诉。
5. 管理端入口：运营后台 `/ops/`（需 admin 角色）；Django 数据维护 `/django-admin/`。

> 体验账号（评审用，正式运营请删除）：`user_demo/123456`、`companion_demo/123456`、`admin_demo/admin123`。

## 二、正式上线前必做
- [ ] 修改 `DJANGO_SECRET_KEY`（强随机），`DJANGO_DEBUG=0`，`DJANGO_ALLOWED_HOSTS` 填真实域名/IP。
- [ ] 绑定域名并启用 HTTPS（Docker 用 Caddy，或 Nginx + certbot）。
- [ ] 删除/替换示例数据：在 `/ops/` 或 `/django-admin/` 维护真实院区、服务价格、陪诊师；清理示例订单。
- [ ] 关闭或移除体验账号，改为客户自助注册 + 管理员开通陪诊师。
- [ ] 配置数据备份与日志轮转。

## 三、运行方式一：Docker（推荐）
```bash
cd anxinpeizhen
docker compose up -d --build
# 访问 http://服务器IP:8000 ；数据在 ./data/db.sqlite3
```

## 四、运行方式二：systemd + Gunicorn（Linux 主机）
```bash
sudo useradd -r -s /bin/false www-data 2>/dev/null || true
sudo mkdir -p /opt/anxinpeizhen /var/log/anxinpeizhen
sudo cp -r . /opt/anxinpeizhen && cd /opt/anxinpeizhen
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt gunicorn
mkdir -p data
sudo cp deploy/production.env.example /etc/anxinpeizhen.env   # 修改其中变量
sudo cp deploy/anxinpeizhen.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now anxinpeizhen
sudo chown -R www-data:www-data /opt/anxinpeizhen
```
Nginx/Caddy 反向代理见 `deploy/nginx.conf`、`deploy/Caddyfile`。

## 五、数据与备份
- SQLite：备份 `data/db.sqlite3`（停机或 `.backup` 热备）。
- MySQL：`mysqldump -u root -p anxinpeizhen > backup.sql`。
- 建议每日定时备份并异地留存。

## 六、日常运维
- 健康检查：`curl -f http://127.0.0.1:8000/login/`
- 日志：`journalctl -u anxinpeizhen -f` 或 `docker compose logs -f web`
- 更新：替换代码 → `python manage.py migrate` → `collectstatic` → 重启服务
- 并发：`WEB_WORKERS=2` 起步；高并发切换 MySQL 并加 worker / 负载均衡

## 七、合规提醒（对外展示必须一致）
平台仅提供生活服务类就医辅助（挂号协助、院内引导、排队陪同、单据交接、如实转述），不构成医疗服务；不诊疗、不判读检验结果、不给用药建议、不代替选择治疗方案；挂号费与检查费由用户自行向医院缴纳，平台不代收、不加价。