<div align="center">

<img src="../Logos/OpenTirZ.png" alt="OpenTirZ" width="110" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="../Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="110" valign="middle"/>

# कVaच (KAVACH) — Analyseur de Santé et de Risque des Projets Logiciels par IA

### 🛡️ *Voyez les risques. Renforcez le projet.* 🛡️

**Une plateforme intégrée d'intelligence de santé et de risque des projets logiciels : elle se connecte aux dépôts GitHub, évalue la santé des livraisons d'ingénierie grâce à des moteurs de scoring déterministes, génère des insights exécutifs GenAI sourcés et exporte des rapports d'audit PDF multi-pages personnalisés.**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 Lisez ce README dans votre langue :**

[🌍 English](../README.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | [한국어](README.ko.md) | [Español](README.es.md) | **Français** | [Deutsch](README.de.md) | [日本語](README.ja.md) | [Português](README.pt-BR.md)

---

</div>

## 🎯 Qu'est-ce que कVaच ?

**कVaच (KAVACH)** est une plateforme intégrée d'**intelligence de santé et de risque des projets logiciels** qui se connecte aux dépôts GitHub, synchronise la télémétrie d'ingénierie (commits, pull requests, issues, contributeurs et jalons), calcule un **indice de santé composite de 0–100** déterministe et produit des synthèses exécutives GenAI sourcées ainsi que des rapports d'audit PDF personnalisés.

Les responsables d'ingénierie manquent souvent les signaux d'alerte précoces, car les données sont éparpillées : pull requests qui vieillissent dans la revue, bus factor concentré sur une seule personne, ou issues stagnantes sans activité. कVaच transforme cette télémétrie dispersée en une image de santé unique, claire, explicable et exploitable. Chaque score est calculé par des formules entièrement déterministes — l'IA générative ne fait que rédiger des synthèses à partir de ces métriques réelles, sans jamais rien inventer.

## ✨ Fonctionnalités principales

- 🔐 **Vérification e-mail & OTP** — via l'API REST Gmail (OAuth2 sur HTTPS 443) ; authentification JWT et verrouillage anti-force brute.
- 👥 **Contrôle d'accès par rôles (RBAC)** — rôles `admin`, `project_manager` et `developer` avec routes protégées.
- 🔄 **Synchronisation de la télémétrie GitHub** — commits, contributeurs, PRs, issues et jalons ; webhooks en direct et index uniques composés dans MongoDB contre les doublons.
- 🧮 **Moteur de santé déterministe** — score composite 0–100 à pondérations transparentes et repondération dynamique (`insufficient_data`) — jamais de pénalité injuste.
- 🤖 **Pipeline de rapports LangGraph / LLM** — synthèses exécutives ancrées dans des métriques réelles et recommandations actionnables.
- 📄 **Rapports PDF multi-pages personnalisés** — `xhtml2pdf` + Jinja2 avec couverture, filigranes et tableaux de métriques ; diffusion par e-mail et Slack.
- 📊 **Tableau de bord React interactif** — jauge de santé, drapeaux de risque, carte de chaleur des commits, rapports, appels et panneau d'administration.
- 🛡️ **Appels & journaux d'audit** — les développeurs peuvent contester un signalement ; les administrateurs disposent d'une piste d'audit immuable.

## 📊 Modèle de score de santé

कVaच calcule un **score de santé composite de 0–100** sur 4 indicateurs :

| Indicateur | Ce qu'il évalue | Seuil par défaut |
| :--- | :--- | :--- |
| 🧵 Flux de revue (`bottlenecks`) | PRs en attente de revue depuis trop longtemps | âge du PR `> 48 h` |
| ⚖️ Charge de travail (`workload`) | Répartition des contributions (bus factor) | configurable |
| 🗂 Fraîcheur des issues (`stale_issues`) | Issues sans activité récente | inactivité `> 14 jours` |
| 📅 Vélocité du planning (`schedule_risk`) | Achèvement des jalons/sprints | selon configuration |

**Bandes de score :** 🟢 **Good** `≥ 75` · 🟡 **Caution** `50–74` · 🔴 **At Risk** `< 50`

> **Repondération dynamique :** si une source optionnelle (ex. jalons) n'est pas configurée, son poids est automatiquement redistribué entre les indicateurs disponibles — aucun projet n'est pénalisé injustement et aucun score n'est fabriqué.

## 🚀 Démarrage rapide

```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env   # renseignez MONGO_URI, JWT_SECRET_KEY, GITHUB_TOKEN, OPENROUTER_API_KEY, etc.
```

**Docker Compose (recommandé) :**
```bash
docker compose up --build
```
- 🖥 Application frontend : http://localhost:3000
- 📘 Documentation API (Swagger) : http://localhost:8000/docs
- ❤️ Health check : http://localhost:8000/api/health

**Sans Docker (local) :**
```bash
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000   # backend
cd Frontend && npm install && npm run dev                      # frontend
```

## 🛠 Stack technique

| Couche | Technologies |
| :--- | :--- |
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Recharts |
| Backend | Python 3.12+, FastAPI 0.135, Pydantic v2, Uvicorn, PyMongo |
| Base de données | MongoDB Atlas (index uniques composés) |
| IA & reporting | LangGraph, OpenRouter LLM, Jinja2, xhtml2pdf |
| Auth & e-mail | JWT (`python-jose`), bcrypt, API REST Gmail |
| Tests & CI | pytest, mongomock, vitest, Playwright, GitHub Actions |
| Déploiement | Docker, Docker Compose, Nginx, Render Cloud |

## 👥 Équipe OpenTirZ

Développé pour le praticum d'ingénierie logicielle (IT314) par **l'équipe OpenTirZ** : **Shah Varshil** (lead backend, DevOps), **Vandit** (lead frontend), **Tirth Patel** (ingénieur base de données & IA), **Ramit** (auth & sécurité), **Shivani Chaudhary** (sécurité & QA), **Darpan Sherathiya** (analytique Git), **Gaurav Rathod** (gestion de projet), **Prince Savaliya** (intégration GitHub), **Yagnik N.** (lead RBAC & agile), **Om Patel** (pipeline de données).

## 🌐 Langues

| Langue | Fichier |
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

> 💡 Vous voulez ajouter une autre langue ? Copiez ce fichier comme modèle, traduisez-le, ajoutez votre langue à la ligne des langues de chaque README et ouvrez une pull request.

## 📜 Licence

Soumis à évaluation académique dans le cadre du cursus d'ingénierie logicielle (IT314). Tous droits réservés à **l'équipe OpenTirZ**.

<div align="center">

**कVaच — Voyez les risques. Renforcez le projet.** 🛡️

</div>
