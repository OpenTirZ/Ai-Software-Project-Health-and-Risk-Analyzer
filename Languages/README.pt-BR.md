<div align="center">

<img src="../Logos/OpenTirZ.png" alt="OpenTirZ" width="110" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="../Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="110" valign="middle"/>

# कVaच (KAVACH) — Analisador de Saúde e Risco de Projetos de Software com IA

### 🛡️ *Veja os riscos. Fortaleça o projeto.* 🛡️

**Uma plataforma ponta a ponta de inteligência de saúde e risco de projetos de software: conecta-se a repositórios do GitHub, avalia a saúde da entrega de engenharia com motores de pontuação determinísticos, gera insights executivos GenAI fundamentados e exporta relatórios de auditoria em PDF de várias páginas com marca própria.**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 Leia este README no seu idioma:**

[🌍 English](../README.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [日本語](README.ja.md) | **Português**

---

</div>

## 🎯 O que é o कVaच?

**कVaच (KAVACH)** é uma plataforma ponta a ponta de **inteligência de saúde e risco de projetos de software** que se conecta a repositórios do GitHub, sincroniza a telemetria de engenharia (commits, pull requests, issues, contribuidores e marcos), calcula um **índice de saúde composto determinístico de 0–100** e produz resumos executivos GenAI fundamentados e relatórios de auditoria em PDF com marca própria.

Líderes de engenharia costumam perder sinais de alerta precoces porque os dados ficam espalhados: pull requests envelhecendo na revisão, um bus factor concentrado em uma única pessoa, ou issues paradas sem atividade. O कVaच transforma essa telemetria dispersa em um retrato de saúde único, claro, explicável e acionável. Cada pontuação é calculada por fórmulas totalmente determinísticas — a IA generativa apenas redige resumos com base nessas métricas reais, nunca inventa dados.

## ✨ Recursos principais

- 🔐 **Verificação de e-mail e OTP** — via Gmail REST API (OAuth2 sobre HTTPS 443); autenticação JWT e bloqueio contra força bruta.
- 👥 **Controle de acesso por papéis (RBAC)** — papéis `admin`, `project_manager` e `developer` com rotas protegidas.
- 🔄 **Sincronização de telemetria do GitHub** — commits, contribuidores, PRs, issues e marcos; webhooks em tempo real e índices únicos compostos no MongoDB contra duplicatas.
- 🧮 **Motor de saúde determinístico** — pontuação composta de 0–100 com pesos transparentes e reponderação dinâmica (`insufficient_data`) — sem punições injustas.
- 🤖 **Pipeline de relatórios LangGraph / LLM** — resumos executivos baseados em métricas reais e recomendações acionáveis.
- 📄 **Relatórios PDF de várias páginas com marca** — `xhtml2pdf` + Jinja2 com capa, marca d'água e tabelas de métricas; entrega por e-mail e Slack.
- 📊 **Dashboard interativo em React** — medidor de saúde, bandeiras de risco, mapa de calor de commits, relatórios, apelações e painel administrativo.
- 🛡️ **Apelações e trilhas de auditoria** — desenvolvedores podem recorrer de sinalizações; administradores têm trilhas de auditoria imutáveis.

## 📊 Modelo de pontuação de saúde

O कVaच calcula uma **pontuação composta de saúde de 0–100** sobre 4 indicadores:

| Indicador | O que avalia | Limite padrão |
| :--- | :--- | :--- |
| 🧵 Fluxo de revisão (`bottlenecks`) | PRs envelhecidos em revisão | idade do PR `> 48 h` |
| ⚖️ Carga de trabalho (`workload`) | Distribuição de contribuições (bus factor) | configurável |
| 🗂 Frescor das issues (`stale_issues`) | Issues sem atividade recente | inatividade `> 14 dias` |
| 📅 Velocidade de cronograma (`schedule_risk`) | Conclusão de marcos/sprints | por configuração de marco |

**Faixas de pontuação:** 🟢 **Good** `≥ 75` · 🟡 **Caution** `50–74` · 🔴 **At Risk** `< 50`

> **Reponderação dinâmica:** se uma fonte opcional (ex.: marcos) não estiver configurada, seu peso é redistribuído automaticamente entre os indicadores disponíveis — o projeto nunca é punido injustamente e as pontuações nunca são inventadas.

## 🚀 Início rápido

```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env   # preencha MONGO_URI, JWT_SECRET_KEY, GITHUB_TOKEN, OPENROUTER_API_KEY etc.
```

**Docker Compose (recomendado):**
```bash
docker compose up --build
```
- 🖥 Aplicação frontend: http://localhost:3000
- 📘 Documentação da API (Swagger): http://localhost:8000/docs
- ❤️ Health check: http://localhost:8000/api/health

**Sem Docker (local):**
```bash
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000   # backend
cd Frontend && npm install && npm run dev                      # frontend
```

## 🛠 Stack tecnológica

| Camada | Tecnologias |
| :--- | :--- |
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Recharts |
| Backend | Python 3.12+, FastAPI 0.135, Pydantic v2, Uvicorn, PyMongo |
| Banco de dados | MongoDB Atlas (índices únicos compostos) |
| IA e relatórios | LangGraph, OpenRouter LLM, Jinja2, xhtml2pdf |
| Auth e e-mail | JWT (`python-jose`), bcrypt, Gmail REST API |
| Testes e CI | pytest, mongomock, vitest, Playwright, GitHub Actions |
| Implantação | Docker, Docker Compose, Nginx, Render Cloud |

## 👥 Equipe OpenTirZ

Desenvolvido para o practicum de engenharia de software (IT314) pela **Equipe OpenTirZ**: **Shah Varshil** (líder de backend, DevOps), **Vandit** (líder de frontend), **Tirth Patel** (engenheiro de banco de dados e IA), **Ramit** (auth e segurança), **Shivani Chaudhary** (segurança e QA), **Darpan Sherathiya** (analítica de Git), **Gaurav Rathod** (gestão de projetos), **Prince Savaliya** (integração GitHub), **Yagnik N.** (líder de RBAC e ágil), **Om Patel** (pipeline de dados).

## 🌐 Idiomas

| Idioma | Arquivo |
| :--- | :--- |
| 🌍 English *(principal)* | [`README.md`](../README.md) |
| हिन्दी | [`README.hi.md`](README.hi.md) |
| 简体中文 | [`README.zh-CN.md`](README.zh-CN.md) |
| 한국어 | [`README.ko.md`](README.ko.md) |
| Español | [`README.es.md`](README.es.md) |
| Français | [`README.fr.md`](README.fr.md) |
| Deutsch | [`README.de.md`](README.de.md) |
| 日本語 | [`README.ja.md`](README.ja.md) |
| Português | [`README.pt-BR.md`](README.pt-BR.md) |

> 💡 Quer adicionar outro idioma? Copie este arquivo como modelo, traduza-o, adicione seu idioma à linha de idiomas de cada README e abra um pull request.

## 📜 Licença

Submetido para avaliação acadêmica no currículo de engenharia de software (IT314). Todos os direitos reservados à **Equipe OpenTirZ**.

<div align="center">

**कVaच — Veja os riscos. Fortaleça o projeto.** 🛡️

</div>
