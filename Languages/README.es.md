<div align="center">

<img src="../Logos/OpenTirZ.png" alt="OpenTirZ" width="110" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="../Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="110" valign="middle"/>

# कVaच (KAVACH) — Analizador de Salud y Riesgo de Proyectos de Software con IA

### 🛡️ *Ve los riesgos. Fortalece el proyecto.* 🛡️

**Una plataforma integral de inteligencia de salud y riesgo de proyectos de software: se conecta a repositorios de GitHub, evalúa la salud de la entrega de ingeniería con motores de puntuación deterministas, genera perspectivas ejecutivas GenAI fundamentadas y exporta informes de auditoría PDF de varias páginas con marca propia.**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 Lee este README en tu idioma:**

[🌍 English](../README.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | [한국어](README.ko.md) | **Español** | [Français](README.fr.md) | [Deutsch](README.de.md) | [日本語](README.ja.md) | [Português](README.pt-BR.md)

---

</div>

## 🎯 ¿Qué es कVaच?

**कVaच (KAVACH)** es una plataforma integral de **inteligencia de salud y riesgo de proyectos de software** que se conecta a repositorios de GitHub, sincroniza la telemetría de ingeniería (commits, pull requests, issues, contribuidores e hitos), calcula un **índice compuesto de salud de 0–100** determinista y produce resúmenes ejecutivos GenAI fundamentados e informes de auditoría PDF con marca propia.

Los líderes de ingeniería suelen perder señales tempranas de alerta porque los datos están dispersos: pull requests envejeciendo en revisión, un bus factor concentrado en una sola persona, o issues estancados sin actividad. कVaच convierte esa telemetría dispersa en una única imagen de salud clara, explicable y accionable. Cada puntuación se calcula con fórmulas completamente deterministas — la IA generativa solo redacta resúmenes sobre esas métricas reales, nunca inventa datos.

## ✨ Características principales

- 🔐 **Verificación de correo y OTP** — mediante la Gmail REST API (OAuth2 sobre HTTPS 443); autenticación JWT y bloqueo ante fuerza bruta.
- 👥 **Control de acceso por roles (RBAC)** — roles `admin`, `project_manager` y `developer` con rutas protegidas.
- 🔄 **Sincronización de telemetría de GitHub** — commits, contribuidores, PRs, issues e hitos; webhooks en vivo e índices únicos compuestos en MongoDB para evitar duplicados.
- 🧮 **Motor de salud determinista** — puntuación compuesta de 0–100 con pesos transparentes y reponderación dinámica (`insufficient_data`) — sin penalizaciones injustas.
- 🤖 **Pipeline de informes LangGraph / LLM** — resúmenes ejecutivos basados en métricas reales y recomendaciones accionables.
- 📄 **Informes PDF de varias páginas con marca** — `xhtml2pdf` + Jinja2 con portada, marcas de agua y tablas de métricas; entrega por correo y Slack.
- 📊 **Panel interactivo en React** — indicador de salud, banderas de riesgo, mapa de calor de commits, informes, apelaciones y panel de administración.
- 🛡️ **Apelaciones y registros de auditoría** — los desarrolladores pueden apelar señales; los administradores disponen de una traza de auditoría inmutable.

## 📊 Modelo de puntuación de salud

कVaच calcula una **puntuación compuesta de salud de 0–100** sobre 4 indicadores:

| Indicador | Qué evalúa | Umbral por defecto |
| :--- | :--- | :--- |
| 🧵 Flujo de revisión (`bottlenecks`) | PRs envejecidos en revisión | antigüedad del PR `> 48 h` |
| ⚖️ Carga de trabajo (`workload`) | Distribución de contribuciones (bus factor) | configurable |
| 🗂 Frescura de issues (`stale_issues`) | Issues sin actividad reciente | inactividad `> 14 días` |
| 📅 Velocidad de cronograma (`schedule_risk`) | Finalización de hitos/sprints | según configuración |

**Bandas de puntuación:** 🟢 **Good** `≥ 75` · 🟡 **Caution** `50–74` · 🔴 **At Risk** `< 50`

> **Reponderación dinámica:** si una fuente opcional (p. ej., hitos) no está configurada, su peso se redistribuye automáticamente entre los indicadores disponibles — el proyecto nunca recibe una penalización injusta y las puntuaciones nunca se fabrican.

## 🚀 Inicio rápido

```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env   # rellena MONGO_URI, JWT_SECRET_KEY, GITHUB_TOKEN, OPENROUTER_API_KEY, etc.
```

**Docker Compose (recomendado):**
```bash
docker compose up --build
```
- 🖥 Aplicación frontend: http://localhost:3000
- 📘 Documentación API (Swagger): http://localhost:8000/docs
- ❤️ Health check: http://localhost:8000/api/health

**Sin Docker (local):**
```bash
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000   # backend
cd Frontend && npm install && npm run dev                      # frontend
```

## 🛠 Stack tecnológico

| Capa | Tecnologías |
| :--- | :--- |
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Recharts |
| Backend | Python 3.12+, FastAPI 0.135, Pydantic v2, Uvicorn, PyMongo |
| Base de datos | MongoDB Atlas (índices únicos compuestos) |
| IA e informes | LangGraph, OpenRouter LLM, Jinja2, xhtml2pdf |
| Auth y correo | JWT (`python-jose`), bcrypt, Gmail REST API |
| Pruebas y CI | pytest, mongomock, vitest, Playwright, GitHub Actions |
| Despliegue | Docker, Docker Compose, Nginx, Render Cloud |

## 👥 Equipo OpenTirZ

Desarrollado para el prácticum de ingeniería de software (IT314) por el **Equipo OpenTirZ**: **Shah Varshil** (líder de backend, DevOps), **Vandit** (líder de frontend), **Tirth Patel** (ingeniero de base de datos e IA), **Ramit** (auth y seguridad), **Shivani Chaudhary** (seguridad y QA), **Darpan Sherathiya** (analítica de Git), **Gaurav Rathod** (gestión de proyectos), **Prince Savaliya** (integración GitHub), **Yagnik N.** (líder RBAC y ágil), **Om Patel** (pipeline de datos).

## 🌐 Idiomas

| Idioma | Archivo |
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

> 💡 ¿Quieres añadir otro idioma? Copia este archivo como plantilla, tradúcelo, añade tu idioma a la fila de idiomas de cada README y abre un pull request.

## 📜 Licencia

Presentado para evaluación académica dentro del plan de estudios de ingeniería de software (IT314). Todos los derechos reservados al **Equipo OpenTirZ**.

<div align="center">

**कVaच — Ve los riesgos. Fortalece el proyecto.** 🛡️

</div>
