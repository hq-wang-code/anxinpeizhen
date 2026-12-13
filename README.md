# 安心陪诊 · 标准化就医辅助对接平台（Django Web 版）

面向真实用户的常规 Web App：为独自、异地就医及行动不便者，对接经过核验的陪诊师，
协助挂号、院内引导、排队、取报告取药与如实转述医嘱。**平台仅提供生活服务类就医辅助，
不构成医疗服务。**

> 首页一眼看懂：做什么、点哪里、多少钱、怎么查进度。视觉服从清楚，温暖只作点缀。

---

## 一、技术栈

- Django 5.0（>=5.0,<5.1） · Python 3.10–3.13
- Jinja2 模板（业务页全部 Jinja2；DjangoTemplates 仅保留 `/django-admin/`）
- 数据库：SQLite（默认开箱即用） / MySQL 8（`.env` 的 `DB_BACKEND` 切换，PyMySQL 注册为 MySQLdb）
- 原生 CSS（三层 warm → app → cozy）+ 原生 JS（四个，均 `defer`）
- 图表：自研纯 SVG，**不引 CDN、外部字体、图标库，断网可跑**，无构建工具

## 二、目录结构

```
.
├── manage.py
├── requirements.txt
├── .env.example
├── config/
│   ├── settings/{__init__,base,dev,prod}.py
│   ├── jinja2.py          # Jinja2 环境（url/static/过滤器）
│   ├── urls.py  wsgi.py  asgi.py
├── apps/
│   ├── common/            # 留痕、口径常量、context、permissions、门户首页/关于
│   ├── accounts/          # 账号（User）、就诊人（Patient）、登录/个人中心
│   ├── catalog/           # 医院院区 / 服务类型 / 时段 / 陪诊师档案
│   ├── orders/            # 订单/节点/评价/投诉/结算；services.py 状态机唯一入口 + 匹配打分
│   ├── welfare/           # 公益名额台账与申请
│   ├── work/              # 陪诊师端（待办/大厅/订单/打卡/小结/结算/档案）
│   └── ops/               # 运营后台、风控工单、合作机构、metrics.py 唯一指标出口、
│                          # 数据大屏、JSON 指标、CSV 导出、seed_demo 命令
├── templates/             # 36 个 HTML（含 base.html、macros.html、partials/ops_nav.html）
├── static/
│   ├── css/{warm,app,cozy}.css
│   └── js/{warm,app,charts,cozy}.js
├── scripts/
│   ├── selfcheck.py           # 端到端自检（页面 200 + POST 闭环）
│   ├── make_offline_snapshot.py
│   └── screenshot.py          # Chromium 无头截图
├── docs/screenshots/      # 1440 / 500 截图
└── offline/               # 可 file:// 直接打开的离线快照
```

## 三、快速开始（PyCharm）

```bash
# 1. 安装依赖
python -m pip install -r requirements.txt

# 2. 初始化数据库
python manage.py migrate

# 3. 写入演示数据
python manage.py seed_demo

# 4. 启动
python manage.py runserver 127.0.0.1:8000
```

浏览器访问 <http://127.0.0.1:8000>。

## 四、体验账号

| 端 | 账号 | 密码 |
|---|---|---|
| 就诊用户 | `user_demo` | `123456` |
| 陪诊师 | `companion_demo` | `123456` |
| 运营管理员 | `admin_demo` | `admin123` |

顶部信息条「体验账号」下拉可一键切换身份。

## 五、功能清单

**门户**：首页、服务与价格（边界 / 费用公示 / 红钱禁止清单 / 八节点 SOP）、选择院区、找陪诊师、关于我们、登录。
**用户端**：订单列表、档期网格、确认页（逐项列出服务费 / 可选意外险 / 院内代缴预算）、支付结果、订单详情（时间轴含时间 / 操作人 / 凭证）、评价与投诉、个人中心。
**公益专区**：名额批次台账、凭证申请与进度。
**陪诊师端**：工作台、接单大厅（匹配理由 + 高风险标记）、我的订单、服务打卡、服务小结、收入结算、培训档案。
**运营后台**：总览、资质审核（结论可解释）、全量订单、稽查详情、风险工单、投诉处理、公益台账、合作机构、操作日志。
**数据大屏**：纯 SVG（今日订单 / 完成率 / 平均接单 / 佣金 / 公益使用率 / 七日趋势 / 院区分布 / 陪诊师榜单 / 收入构成）。
**数据接口**：`/ops/metrics.json`（JSON 指标）、`/ops/reports/export.csv`（CSV 导出）。

## 六、订单状态机与口径

七态：待接单 → 已接单 → 服务中 → 待确认 → 已完成；旁路：已取消 / 投诉中。

**所有流转统一走 `apps/orders/services.py::apply_transition`**，负责校验合法性、写 `OrderNode` 时间轴、生成 `Settlement`、记 `OperationLog`；视图不直接改状态。

**匹配四项加权**（权重在 `.env`）：时段 20% / 院区熟悉度 30% / 评分与好评率 30% / 特殊需求 20%，理由可解释并展示给陪诊师与稽查。

**指标唯一出口** `apps/ops/metrics.py::overview()`：后台首页、大屏、JSON、报表共用同一份计算，防止同一指标两个数。

## 七、切换 MySQL 8

```env
DB_BACKEND=mysql
DB_NAME=anxinpeizhen
DB_USER=root
DB_PASSWORD=yourpassword
DB_HOST=127.0.0.1
DB_PORT=3306
```

并安装驱动（`requirements.txt` 中取消注释其一）：`PyMySQL>=1.1` 或 `mysqlclient`。
`config/settings/base.py` 会在 `DB_BACKEND=mysql` 时自动 `pymysql.install_as_MySQLdb()`。
建库建议字符集 `utf8mb4`。

## 八、断网与离线快照

- 全站资源均为本地 `static/`，无任何外部 CDN / 字体 / 图标请求，断网可完整使用。
- `python scripts/make_offline_snapshot.py` 生成 `offline/index.html` + `offline/static/`，
  双击（`file://`）即可离线查看首页；打开后 160ms 会自动播放一次加载动画「小暖」。

## 九、自检结果

```
python manage.py check                              → System check identified no issues (0 silenced)
python manage.py makemigrations --check --dry-run   → No changes detected
python scripts/selfcheck.py                         → 共 63 项，通过 63 项，失败 0 项
模板、静态：36 个 HTML；CSS 3 个、JS 4 个
响应式：1440px 与 500px 公开页横向溢出均为 0（同源测量脚本 static/_qa.html）
```

自检覆盖：8 个公开页 GET、登录/退出、下单/取消/评价/投诉/公益申请、接单/到院/节点/小结、
用户确认履约、后台各页、JSON、CSV、资质审核通过、风险闭环、投诉闭环。

## 十、视觉与交互要点（对应界面规格）

- 唯一强调色暖橙 `#C65F38`（深 `#A94B29`），仅用于主按钮、选中态、关键数字、链接 hover、进度条。
- 状态药丸七色：待接单黄 / 已接单蓝 / 服务中橙 / 待确认紫 / 已完成绿 / 已取消灰 / 投诉中红。
- `.btn / .badge / .status-pill / .panel / .app-table-wrap` 等组件统一；`data-once` 防重复提交，按钮追加「· 稍等」。
- 断点：1080 侧栏 290；900 导航改汉堡、双栏单栏；640 容器 `calc(100% - 28px)`、表单单列、表格 `min-width:560` 由外层横向滚动。`.app-layout/.app-main/.app-aside/.app-panel/.app-table-wrap` 均 `min-width:0`。
- **加载动画「小暖」**：只在加载遮罩出现，DOM 由 `cozy.js` 注入；在线首屏不自动播放，`file://` 打开 160ms 播一次，`/?cozy=1` 常驻验收；`show()` 内 6.5s 兜底关闭。删除 `cozy.css` / `cozy.js` 后，站点仍是完整可用的干净应用。

## 十一、合规声明（三处一致）

平台仅提供生活服务类就医辅助（挂号协助、院内引导、排队陪同、单据交接、如实转述），不构成医疗服务；
不从事诊疗、护理、治疗，不做医疗判断、不解读检验结果、不给用药建议；
挂号费与检查费由用户自行向医院缴纳，平台不代收、不加价。文案统一使用「就诊人」「院区」「检查」，避开疾病名称与指标解读。

---

> 本仓库为演示工程，经营数值（佣金比例、公益沉淀比例等）均为可配置参考值，实际数值需试点后校准。