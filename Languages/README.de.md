<div align="center">

<img src="../Logos/OpenTirZ.png" alt="OpenTirZ" width="110" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="../Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="110" valign="middle"/>

# कVaच (KAVACH) — KI-gestützter Software-Projekt-Health- und Risiko-Analysator

### 🛡️ *Sieh die Risiken. Stärke das Projekt.* 🛡️

**Eine End-to-End-Plattform für Software-Projekt-Health- und Risikointelligenz: verbindet sich mit GitHub-Repositories, bewertet die Engineering-Delivery-Health mit deterministischen Scoring-Engines, erzeugt fundierte GenAI-Executive-Insights und exportiert mehrseitige PDF-Auditberichte mit eigenem Branding.**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 Lies dieses README in deiner Sprache:**

[🌍 English](../README.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | **Deutsch** | [日本語](README.ja.md) | [Português](README.pt-BR.md)

---

</div>

## 🎯 Was ist कVaच?

**कVaच (KAVACH)** ist eine End-to-End-**Plattform für Software-Projekt-Health- und Risikointelligenz**, die sich mit GitHub-Repositories verbindet, Engineering-Telemetrie (Commits, Pull Requests, Issues, Contributor und Meilensteine) synchronisiert, einen deterministischen **kombinierten Health-Index von 0–100** berechnet und fundierte GenAI-Zusammenfassungen sowie gebrandete PDF-Auditberichte erzeugt.

Engineering-Leads verpassen oft frühe Warnsignale, weil die Daten verstreut sind: Pull Requests, die in der Review altern, ein Bus-Faktor, der auf einer einzigen Person lastet, oder Issues ohne jegliche Aktivität. कVaच verwandelt diese verstreute Telemetrie in ein einzelnes, klares, erklärenbares und umsetzbares Gesundheitsbild. Jeder Score wird durch vollständig deterministische Formeln berechnet — die generative KI verfasst Zusammenfassungen nur auf Basis dieser realen Metriken und erfindet niemals Daten.

## ✨ Kernfunktionen

- 🔐 **E-Mail-Verifizierung & OTP-Login** — über die Gmail REST API (OAuth2 über HTTPS 443); JWT-Authentifizierung und Brute-Force-Schutz.
- 👥 **Rollenbasierte Zugriffskontrolle (RBAC)** — Rollen `admin`, `project_manager` und `developer` mit geschützten Routen.
- 🔄 **GitHub-Telemetrie-Sync** — Commits, Contributor, PRs, Issues und Meilensteine; Live-Webhooks und zusammengesetzte Unique-Indexes in MongoDB gegen Duplikate.
- 🧮 **Deterministische Health-Engine** — 0–100 Gesamtscore mit transparenten Gewichten und dynamischer Neugewichtung (`insufficient_data`) — niemals eine unfaire Abwertung.
- 🤖 **LangGraph/LLM-Berichtspipeline** — auf echten Metriken basierte Executive Summaries und umsetzbare Empfehlungen.
- 📄 **Gebrandete mehrseitige PDF-Berichte** — `xhtml2pdf` + Jinja2 mit Deckblatt, Wasserzeichen und Metriktabellen; Zustellung per E-Mail und Slack.
- 📊 **Interaktives React-Dashboard** — Health-Gauge, Risiko-Flags, Commit-Heatmap, Berichte, Einsprüche und Admin-Panel.
- 🛡️ **Einsprüche & Audit-Logs** — Entwickler können Flags anfechten; Admins erhalten unveränderliche Audit-Trails.

## 📊 Health-Score-Modell

कVaच berechnet einen **kombinierten Health-Score von 0–100** aus 4 Indikatoren:

| Indikator | Was er bewertet | Standard-Schwellwert |
| :--- | :--- | :--- |
| 🧵 Review-Flow (`bottlenecks`) | PRs, die in der Review altern | PR-Alter `> 48 h` |
| ⚖️ Workload (`workload`) | Verteilung der Beiträge (Bus-Faktor) | konfigurierbar |
| 🗂 Issue-Frische (`stale_issues`) | Issues ohne aktuelle Aktivität | Inaktivität `> 14 Tage` |
| 📅 Termin-Velocity (`schedule_risk`) | Abschluss von Meilensteinen/Sprints | je Meilenstein konfiguriert |

**Score-Bänder:** 🟢 **Good** `≥ 75` · 🟡 **Caution** `50–74` · 🔴 **At Risk** `< 50`

> **Dynamische Neugewichtung:** Ist eine optionale Quelle (z. B. Meilensteine) nicht konfiguriert, wird ihr Gewicht automatisch auf die verfügbaren Indikatoren verteilt — kein Projekt wird unfair bestraft und keine Scores erfunden.

## 🚀 Schnellstart

```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env   # MONGO_URI, JWT_SECRET_KEY, GITHUB_TOKEN, OPENROUTER_API_KEY usw. ausfüllen
```

**Docker Compose (empfohlen):**
```bash
docker compose up --build
```
- 🖥 Frontend-App: http://localhost:3000
- 📘 API-Dokumentation (Swagger): http://localhost:8000/docs
- ❤️ Health-Check: http://localhost:8000/api/health

**Ohne Docker (lokal):**
```bash
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000   # Backend
cd Frontend && npm install && npm run dev                      # Frontend
```

## 🛠 Tech-Stack

| Schicht | Technologien |
| :--- | :--- |
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Recharts |
| Backend | Python 3.12+, FastAPI 0.135, Pydantic v2, Uvicorn, PyMongo |
| Datenbank | MongoDB Atlas (zusammengesetzte Unique-Indexes) |
| KI & Reporting | LangGraph, OpenRouter LLM, Jinja2, xhtml2pdf |
| Auth & E-Mail | JWT (`python-jose`), bcrypt, Gmail REST API |
| Tests & CI | pytest, mongomock, vitest, Playwright, GitHub Actions |
| Deployment | Docker, Docker Compose, Nginx, Render Cloud |

## 👥 Team OpenTirZ

Entwickelt für das Software-Engineering-Praktikum (IT314) vom **Team OpenTirZ**: **Shah Varshil** (Backend-Lead, DevOps), **Vandit** (Frontend-Lead), **Tirth Patel** (Datenbank- & KI-Ingenieur), **Ramit** (Auth & Sicherheit), **Shivani Chaudhary** (Sicherheit & QA), **Darpan Sherathiya** (Git-Analytics), **Gaurav Rathod** (Projektmanagement), **Prince Savaliya** (GitHub-Integration), **Yagnik N.** (RBAC- & Agile-Lead), **Om Patel** (Daten-Pipeline).

## 🌐 Sprachen

| Sprache | Datei |
| :--- | :--- |
| 🌍 English *(primär)* | [`README.md`](../README.md) |
| हिन्दी | [`README.hi.md`](README.hi.md) |
| 简体中文 | [`README.zh-CN.md`](README.zh-CN.md) |
| 한국어 | [`README.ko.md`](README.ko.md) |
| Español | [`README.es.md`](README.es.md) |
| Français | [`README.fr.md`](README.fr.md) |
| Deutsch | [`README.de.md`](README.de.md) |
| 日本語 | [`README.ja.md`](README.ja.md) |
| Português | [`README.pt-BR.md`](README.pt-BR.md) |

> 💡 Du möchtest eine weitere Sprache hinzufügen? Kopiere diese Datei als Vorlage, übersetze sie, füge deine Sprache zur Sprachzeile in jedem README hinzu und öffne einen Pull Request.

## 📜 Lizenz

Eingereicht zur akademischen Bewertung im Software-Engineering-Curriculum (IT314). Alle Rechte vorbehalten beim **Team OpenTirZ**.

<div align="center">

**कVaच — Sieh die Risiken. Stärke das Projekt.** 🛡️

</div>
