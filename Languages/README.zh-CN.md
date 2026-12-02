<div align="center">

<img src="../Logos/OpenTirZ.png" alt="OpenTirZ" width="110" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="../Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="110" valign="middle"/>

# कVaच (KAVACH) — AI 软件项目健康与风险分析器

### 🛡️ *洞察风险，强化项目。* 🛡️

**一个端到端的软件项目健康与风险智能平台：连接 GitHub 仓库，使用确定性评分引擎评估工程交付健康度，生成有据可依的 GenAI 高管洞察，并导出品牌化多页 PDF 审计报告。**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 选择你的语言：**

[🌍 English](../README.md) | [हिन्दी](README.hi.md) | **简体中文** | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [日本語](README.ja.md) | [Português](README.pt-BR.md)

---

</div>

## 🎯 कVaच 是什么？

**कVaच (KAVACH)** 是一个端到端的**软件项目健康与风险智能平台**：连接 GitHub 仓库，同步提交、拉取请求、议题、贡献者与里程碑等工程遥测数据，计算确定性的 **0–100 综合健康指数**，并生成有据可依的 GenAI 摘要与品牌化 PDF 审计报告。

工程负责人常常错过早期预警信号，因为数据散落在各个角落：评审中长期搁置的拉取请求、压在单个开发者身上的"巴士系数"风险、或是长期没有活动的议题。कVaच 将这些零散数据汇聚成一张清晰、可解释、可行动的健康全景图。每个评分都完全由确定性公式计算得出——GenAI 只负责基于这些真实指标撰写摘要，绝不凭空捏造。

## ✨ 核心特性

- 🔐 **邮箱验证与 OTP 登录** — 通过 Gmail REST API（OAuth2 over HTTPS 443）；JWT 认证与暴力破解锁定保护。
- 👥 **基于角色的访问控制（RBAC）** — `admin`、`project_manager`、`developer` 三种角色与受保护路由。
- 🔄 **GitHub 遥测同步** — 提交、贡献者、拉取请求、议题与里程碑；支持实时 Webhook，并通过 MongoDB 复合唯一索引防止重复。
- 🧮 **确定性健康引擎** — 权重透明的 0–100 综合评分；数据缺失时按 `insufficient_data` 动态重新分配权重，绝不不公平地惩罚项目。
- 🤖 **LangGraph / LLM 报告流水线** — 基于真实指标的高管摘要与可执行建议。
- 📄 **品牌化多页 PDF 报告** — `xhtml2pdf` + Jinja2 生成封面、水印与指标表格；支持邮件与 Slack 投递。
- 📊 **交互式 React 仪表盘** — 健康护盾仪表盘、风险标记、提交热力图、报告、申诉与管理面板。
- 🛡️ **申诉与审计日志** — 开发者可对风险标记提出申诉；管理员拥有不可篡改的审计追踪。

## 📊 健康评分模型

कVaच 基于 4 个指标计算 **0–100 综合健康评分**：

| 指标 | 评估内容 | 默认阈值 |
| :--- | :--- | :--- |
| 🧵 评审流 (`bottlenecks`) | 停留在评审中的老化拉取请求 | PR 老化 `> 48 小时` |
| ⚖️ 负载 (`workload`) | 开发者贡献分布（巴士系数） | 可配置 |
| 🗂 议题新鲜度 (`stale_issues`) | 无近期活动的未解决议题 | 闲置 `> 14 天` |
| 📅 进度速度 (`schedule_risk`) | 里程碑/冲刺完成率 | 按里程碑配置 |

**评分区间：** 🟢 **Good** `≥ 75` · 🟡 **Caution** `50–74` · 🔴 **At Risk** `< 50`

> **动态权重再分配：** 若某可选数据源（如里程碑）未配置，其权重将自动重新分配到其余指标——项目绝不会因此受到不公平的惩罚，评分也绝不会凭空捏造。

## 🚀 快速开始

```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env   # 填写 MONGO_URI、JWT_SECRET_KEY、GITHUB_TOKEN、OPENROUTER_API_KEY 等
```

**Docker Compose（推荐）：**
```bash
docker compose up --build
```
- 🖥 前端应用：http://localhost:3000
- 📘 API 文档（Swagger）：http://localhost:8000/docs
- ❤️ 健康检查：http://localhost:8000/api/health

**不使用 Docker（本地运行）：**
```bash
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000   # 后端
cd Frontend && npm install && npm run dev                      # 前端
```

## 🛠 技术栈

| 层级 | 技术 |
| :--- | :--- |
| 前端 | React 19、TypeScript、Vite 8、Tailwind CSS v4、React Router v7、Recharts |
| 后端 | Python 3.12+、FastAPI 0.135、Pydantic v2、Uvicorn、PyMongo |
| 数据库 | MongoDB Atlas（复合唯一索引） |
| AI 与报告 | LangGraph、OpenRouter LLM、Jinja2、xhtml2pdf |
| 认证与邮件 | JWT (`python-jose`)、bcrypt、Gmail REST API |
| 测试与 CI | pytest、mongomock、vitest、Playwright、GitHub Actions |
| 部署 | Docker、Docker Compose、Nginx、Render Cloud |

## 👥 Team OpenTirZ 团队

本项目由 **Team OpenTirZ** 团队为软件工程实践课程（IT314）开发：**Shah Varshil**（后端负责人、DevOps）、**Vandit**（前端负责人）、**Tirth Patel**（数据库与 AI 工程师）、**Ramit**（认证与安全）、**Shivani Chaudhary**（安全与 QA）、**Darpan Sherathiya**（Git 分析）、**Gaurav Rathod**（项目管理）、**Prince Savaliya**（GitHub 集成）、**Yagnik N.**（RBAC 与敏捷负责人）、**Om Patel**（数据流水线）。

## 🌐 语言版本

| 语言 | 文件 |
| :--- | :--- |
| 🌍 English *(主版本)* | [`README.md`](../README.md) |
| हिन्दी | [`README.hi.md`](README.hi.md) |
| 简体中文 | [`README.zh-CN.md`](README.zh-CN.md) |
| 한국어 | [`README.ko.md`](README.ko.md) |
| Español | [`README.es.md`](README.es.md) |
| Français | [`README.fr.md`](README.fr.md) |
| Deutsch | [`README.de.md`](README.de.md) |
| 日本語 | [`README.ja.md`](README.ja.md) |
| Português | [`README.pt-BR.md`](README.pt-BR.md) |

> 💡 想添加新语言？复制本文件作为模板进行翻译，把你的语言加入每个 README 的语言切换行，然后提交 pull request。

## 📜 许可证

本项目为软件工程课程（IT314）的学术评审而提交。版权归 **Team OpenTirZ** 所有。

<div align="center">

**कVaच — 洞察风险，强化项目。** 🛡️

</div>
