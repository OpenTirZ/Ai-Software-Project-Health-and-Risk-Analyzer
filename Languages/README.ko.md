<div align="center">

<img src="../Logos/OpenTirZ.png" alt="OpenTirZ" width="110" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="../Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="110" valign="middle"/>

# कVaच (KAVACH) — AI 소프트웨어 프로젝트 헬스 & 리스크 분석기

### 🛡️ *위험을 보고, 프로젝트를 강하게.* 🛡️

**GitHub 저장소에 연결하여 결정론적(deterministic) 스코어링 엔진으로 엔지니어링 전달 건강도를 평가하고, 근거 기반 GenAI 인사이트를 생성하며, 브랜디드 다중 페이지 PDF 감사 보고서를 내보내는 엔드투엔드 소프트웨어 프로젝트 헬스 & 리스크 인텔리전스 플랫폼.**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 언어 선택:**

[🌍 English](../README.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | **한국어** | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [日本語](README.ja.md) | [Português](README.pt-BR.md)

---

</div>

## 🎯 कVaच란?

**कVaच (KAVACH)**는 GitHub 저장소에 연결해 커밋, 풀 리퀘스트, 이슈, 기여자, 마일스톤 텔레메트리를 동기화하고, 결정론적 **0–100 종합 헬스 인덱스**를 계산하며, 근거 기반 GenAI 요약과 브랜디드 PDF 감사 보고서를 제공하는 엔드투엔드 **소프트웨어 프로젝트 헬스 & 리스크 인텔리전스 플랫폼**입니다.

엔지니어링 리더는 데이터가 여러 곳에 흩어져 있어 초기 경고 신호를 놓치기 쉽습니다. 리뷰에서 오래 대기 중인 풀 리퀘스트, 한 명의 개발자에게 집중된 버스 팩터, 활동이 없는 오래된 이슈 같은 신호 말입니다. कVaच는 이런 흩어진 데이터를 명확하고 설명 가능하며 실행 가능한 건강도 그림으로 바꿔줍니다. 모든 점수는 결정론적 공식으로 계산되며, GenAI는 그 실제 지표를 바탕으로 요약할 뿐 절대 사실을 지어내지 않습니다.

## ✨ 주요 기능

- 🔐 **이메일 인증 & OTP 로그인** — Gmail REST API (OAuth2 over HTTPS 443) 기반; JWT 인증 및 무차별 대입 공격 잠금 보호.
- 👥 **역할 기반 접근 제어(RBAC)** — `admin`, `project_manager`, `developer` 역할과 보호된 라우트.
- 🔄 **GitHub 텔레메트리 동기화** — 커밋, 기여자, PR, 이슈, 마일스톤; 실시간 웹훅 지원, MongoDB 복합 유니크 인덱스로 중복 방지.
- 🧮 **결정론적 헬스 엔진** — 투명한 가중치의 0–100 종합 점수; 데이터 부족 시 `insufficient_data`로 동적 재가중 — 불공정한 감점 없음.
- 🤖 **LangGraph / LLM 리포트 파이프라인** — 실제 지표에 근거한 요약과 실행 가능한 추천.
- 📄 **브랜디드 다중 페이지 PDF 리포트** — `xhtml2pdf` + Jinja2로 표지, 워터마크, 지표 표 생성; 이메일 및 Slack 전송.
- 📊 **인터랙티브 React 대시보드** — 헬스 실드 게이지, 리스크 플래그, 커밋 히트맵, 리포트, 이의제기, 관리자 패널.
- 🛡️ **이의제기 & 감사 로그** — 개발자는 플래그에 대해 이의를 제기할 수 있고, 관리자는 불변 감사 로그를 확인할 수 있습니다.

## 📊 헬스 스코어 모델

कVaच는 4개 지표를 기반으로 **0–100 종합 헬스 스코어**를 계산합니다:

| 지표 | 평가 내용 | 기본 임계값 |
| :--- | :--- | :--- |
| 🧵 리뷰 흐름 (`bottlenecks`) | 리뷰 대기가 길어진 풀 리퀘스트 | PR 경과 `> 48시간` |
| ⚖️ 워크로드 (`workload`) | 개발자 기여 분산 (버스 팩터) | 설정 가능 |
| 🗂 이슈 신선도 (`stale_issues`) | 활동이 없는 미해결 이슈 | 비활성 `> 14일` |
| 📅 일정 속도 (`schedule_risk`) | 마일스톤/스프린트 완료율 | 마일스톤 설정 기준 |

**점수 구간:** 🟢 **Good** `≥ 75` · 🟡 **Caution** `50–74` · 🔴 **At Risk** `< 50`

> **동적 재가중:** 마일스톤 같은 선택적 데이터 소스가 구성되어 있지 않으면, 해당 가중치는 나머지 지표에 자동으로 재분배됩니다 — 프로젝트가 불공정하게 감점되는 일이 없고, 점수가 조작되는 일도 없습니다.

## 🚀 빠른 시작

```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env   # MONGO_URI, JWT_SECRET_KEY, GITHUB_TOKEN, OPENROUTER_API_KEY 등을 채우세요
```

**Docker Compose (권장):**
```bash
docker compose up --build
```
- 🖥 프론트엔드: http://localhost:3000
- 📘 API 문서 (Swagger): http://localhost:8000/docs
- ❤️ 헬스 체크: http://localhost:8000/api/health

**Docker 없이 로컬 실행:**
```bash
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000   # 백엔드
cd Frontend && npm install && npm run dev                      # 프론트엔드
```

## 🛠 기술 스택

| 레이어 | 기술 |
| :--- | :--- |
| 프론트엔드 | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Recharts |
| 백엔드 | Python 3.12+, FastAPI 0.135, Pydantic v2, Uvicorn, PyMongo |
| 데이터베이스 | MongoDB Atlas (복합 유니크 인덱스) |
| AI & 리포팅 | LangGraph, OpenRouter LLM, Jinja2, xhtml2pdf |
| 인증 & 이메일 | JWT (`python-jose`), bcrypt, Gmail REST API |
| 테스트 & CI | pytest, mongomock, vitest, Playwright, GitHub Actions |
| 배포 | Docker, Docker Compose, Nginx, Render Cloud |

## 👥 Team OpenTirZ

소프트웨어 공학 실습(IT314)을 위해 **Team OpenTirZ**가 개발했습니다: **Shah Varshil**(백엔드 리드, DevOps), **Vandit**(프론트엔드 리드), **Tirth Patel**(데이터베이스 & AI 엔지니어), **Ramit**(인증 & 보안), **Shivani Chaudhary**(보안 & QA), **Darpan Sherathiya**(Git 분석), **Gaurav Rathod**(프로젝트 관리), **Prince Savaliya**(GitHub 통합), **Yagnik N.**(RBAC & 애자일 리드), **Om Patel**(데이터 파이프라인).

## 🌐 언어

| 언어 | 파일 |
| :--- | :--- |
| 🌍 English *(기본)* | [`README.md`](../README.md) |
| हिन्दी | [`README.hi.md`](README.hi.md) |
| 简体中文 | [`README.zh-CN.md`](README.zh-CN.md) |
| 한국어 | [`README.ko.md`](README.ko.md) |
| Español | [`README.es.md`](README.es.md) |
| Français | [`README.fr.md`](README.fr.md) |
| Deutsch | [`README.de.md`](README.de.md) |
| 日本語 | [`README.ja.md`](README.ja.md) |
| Português | [`README.pt-BR.md`](README.pt-BR.md) |

> 💡 새 언어를 추가하고 싶으신가요? 이 파일을 템플릿으로 복사해 번역한 뒤, 모든 README의 언어 행에 추가하고 pull request를 열어주세요.

## 📜 라이선스

소프트웨어 공학 커리큘럼(IT314)의 학술 평가용으로 제출되었습니다. 모든 권리는 **Team OpenTirZ**에 있습니다.

<div align="center">

**कVaच — 위험을 보고, 프로젝트를 강하게.** 🛡️

</div>
