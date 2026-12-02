<div align="center">

<img src="../Logos/OpenTirZ.png" alt="OpenTirZ" width="110" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="../Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="110" valign="middle"/>

# कVaच (KAVACH) — AI सॉफ़्टवेयर प्रोजेक्ट हेल्थ एवं रिस्क एनालाइज़र

### 🛡️ *जोखिमों को पहचानें। प्रोजेक्ट को मज़बूत बनाएँ।* 🛡️

**GitHub रिपॉज़िटरी से जुड़ने वाला, इंजीनियरिंग डिलीवरी की सेहत को निर्धारक (deterministic) स्कोरिंग इंजनों से आँकने वाला, grounded GenAI एग्ज़ीक्यूटिव इनसाइट तैयार करने वाला और ब्रांडेड मल्टी-पेज PDF ऑडिट रिपोर्ट एक्सपोर्ट करने वाला एक एंड-टू-एंड सॉफ़्टवेयर प्रोजेक्ट हेल्थ एवं रिस्क इंटेलिजेंस प्लेटफ़ॉर्म।**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 अपनी भाषा चुनें:**

[🌍 English](../README.md) | **हिन्दी** | [简体中文](README.zh-CN.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [日本語](README.ja.md) | [Português](README.pt-BR.md)

---

</div>

## 🎯 कVaच क्या है?

**कVaच (KAVACH)** एक एंड-टू-एंड **सॉफ़्टवेयर प्रोजेक्ट हेल्थ एवं रिस्क इंटेलिजेंस प्लेटफ़ॉर्म** है, जो GitHub रिपॉज़िटरी से जुड़ता है, कमिट्स, पुल रिक्वेस्ट्स, इश्यूज़, कंट्रिब्यूटर्स और माइलस्टोन्स का टेलीमेट्री सिंक करता है, और निर्धारक (deterministic) **0–100 कंपोज़िट हेल्थ इंडेक्स** गणना करता है — साथ ही आधारभूत (grounded) GenAI सारांश और ब्रांडेड PDF ऑडिट रिपोर्ट तैयार करता है।

प्रोजेक्ट लीड अक्सर शुरुआती चेतावनी संकेत खो देते हैं, क्योंकि डेटा कई जगहों पर बिखरा होता है: रिव्यू में अटकी हुई पुल रिक्वेस्ट, एक ही डेवलपर पर केंद्रित बस फैक्टर, या बिना गतिविधि वाले पुराने इश्यूज़। कVaच इन सबको एक स्पष्ट, समझाया गया और कार्रवाई योग्य हेल्थ चित्र में बदल देता है। हर स्कोर पूरी तरह निर्धारक फ़ॉर्मूलों से निकलता है — GenAI केवल उन्हीं वास्तविक आँकड़ों पर सारांश बनाता है, कभी भी "कल्पना" नहीं करता।

## ✨ मुख्य विशेषताएँ

- 🔐 **ईमेल वेरिफिकेशन एवं OTP लॉगिन** — Gmail REST API (OAuth2, HTTPS 443) के माध्यम से; JWT ऑथेंटिकेशन एवं ब्रूट-फ़ोर्स लॉकआउट सुरक्षा।
- 👥 **रोल-आधारित पहुँच नियंत्रण (RBAC)** — `admin`, `project_manager`, `developer` भूमिकाएँ सुरक्षित रूट्स के साथ।
- 🔄 **GitHub टेलीमेट्री सिंक** — कमिट्स, कंट्रिब्यूटर्स, PRs, इश्यूज़ एवं माइलस्टोन्स; लाइव वेबहुक एवं MongoDB कंपाउंड यूनिक इंडेक्स से डुप्लिकेशन रोकथाम।
- 🧮 **निर्धारक हेल्थ इंजन** — पारदर्शी वेटिंग वाला 0–100 स्कोर; डेटा उपलब्ध न होने पर `insufficient_data` के साथ डायनामिक री-वेटिंग — कभी अनुचित पेनल्टी नहीं।
- 🤖 **LangGraph / LLM रिपोर्ट पाइपलाइन** — वास्तविक मीट्रिक्स पर आधारित एग्ज़ीक्यूटिव सारांश एवं कार्रवाई योग्य सिफ़ारिशें।
- 📄 **ब्रांडेड मल्टी-पेज PDF रिपोर्ट** — `xhtml2pdf` + Jinja2 से कवर पेज, वॉटरमार्क एवं मीट्रिक टेबल; ईमेल एवं Slack डिलीवरी।
- 📊 **इंटरैक्टिव React डैशबोर्ड** — हेल्थ शील्ड गेज, रिस्क फ़्लैग, कमिट हीटमैप, रिपोर्ट्स, अपील एवं एडमिन पैनल।
- 🛡️ **अपील एवं ऑडिट लॉग** — डेवलपर फ़्लैग पर अपील कर सकते हैं; एडमिन के पास अपरिवर्तनीय ऑडिट ट्रेल।

## 📊 हेल्थ स्कोर मॉडल

कVaच 4 संकेतकों पर **0–100 कंपोज़िट हेल्थ स्कोर** गणना करता है:

| संकेतक | क्या मापता है | डिफ़ॉल्ट सीमा |
| :--- | :--- | :--- |
| 🧵 रिव्यू फ़्लो (`bottlenecks`) | रिव्यू में लंबे समय से पड़े PRs | PR उम्र `> 48 घंटे` |
| ⚖️ वर्कलोड (`workload`) | डेवलपर कार्य-वितरण (बस फैक्टर) | कॉन्फ़िगर योग्य |
| 🗂 इश्यू फ़्रेशनेस (`stale_issues`) | बिना गतिविधि वाले इश्यूज़ | निष्क्रियता `> 14 दिन` |
| 📅 शेड्यूल वेलोसिटी (`schedule_risk`) | माइलस्टोन/स्प्रिंट पूर्ति दर | माइलस्टोन कॉन्फ़िग |

**स्कोर बैंड:** 🟢 **Good** `≥ 75` · 🟡 **Caution** `50–74` · 🔴 **At Risk** `< 50`

> **डायनामिक री-वेटिंग:** कोई वैकल्पिक स्रोत (जैसे माइलस्टोन्स) कॉन्फ़िगर न हो, तो उसका भार शेष संकेतकों में स्वतः बाँट दिया जाता है — प्रोजेक्ट को कभी अनुचित पेनल्टी नहीं मिलती, और स्कोर कभी गढ़े नहीं जाते।

## 🚀 क्विक स्टार्ट

```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env   # MONGO_URI, JWT_SECRET_KEY, GITHUB_TOKEN, OPENROUTER_API_KEY आदि भरें
```

**Docker Compose (सुझाया गया):**
```bash
docker compose up --build
```
- 🖥 फ़्रंटएंड ऐप: http://localhost:3000
- 📘 API डॉक्स (Swagger): http://localhost:8000/docs
- ❤️ हेल्थ चेक: http://localhost:8000/api/health

**बिना Docker के (स्थानीय):**
```bash
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000   # बैकएंड
cd Frontend && npm install && npm run dev                      # फ़्रंटएंड
```

## 🛠 टेक स्टैक

| लेयर | तकनीकें |
| :--- | :--- |
| फ़्रंटएंड | React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router v7, Recharts |
| बैकएंड | Python 3.12+, FastAPI 0.135, Pydantic v2, Uvicorn, PyMongo |
| डेटाबेस | MongoDB Atlas (कंपाउंड यूनिक इंडेक्स) |
| AI एवं रिपोर्टिंग | LangGraph, OpenRouter LLMs, Jinja2, xhtml2pdf |
| ऑथ एवं ईमेल | JWT (`python-jose`), bcrypt, Gmail REST API |
| परीक्षण एवं CI | pytest, mongomock, vitest, Playwright, GitHub Actions |
| डिप्लॉयमेंट | Docker, Docker Compose, Nginx, Render Cloud |

## 👥 टीम OpenTirZ

यह प्रोजेक्ट सॉफ़्टवेयर इंजीनियरिंग प्रैक्टिकम (IT314) के लिए **टीम OpenTirZ** द्वारा बनाया गया है: **Shah Varshil** (बैकएंड लीड, DevOps), **Vandit** (फ़्रंटएंड लीड), **Tirth Patel** (डेटाबेस एवं AI इंजीनियर), **Ramit** (ऑथ एवं सुरक्षा), **Shivani Chaudhary** (सुरक्षा एवं QA), **Darpan Sherathiya** (Git एनालिटिक्स), **Gaurav Rathod** (प्रोजेक्ट मैनेजमेंट), **Prince Savaliya** (GitHub इंटीग्रेशन), **Yagnik N.** (RBAC एवं एजाइल लीड), **Om Patel** (डेटा पाइपलाइन)।

## 🌐 भाषाएँ

| भाषा | फ़ाइल |
| :--- | :--- |
| 🌍 English *(मुख्य)* | [`README.md`](../README.md) |
| हिन्दी | [`README.hi.md`](README.hi.md) |
| 简体中文 | [`README.zh-CN.md`](README.zh-CN.md) |
| 한국어 | [`README.ko.md`](README.ko.md) |
| Español | [`README.es.md`](README.es.md) |
| Français | [`README.fr.md`](README.fr.md) |
| Deutsch | [`README.de.md`](README.de.md) |
| 日本語 | [`README.ja.md`](README.ja.md) |
| Português | [`README.pt-BR.md`](README.pt-BR.md) |

> 💡 नई भाषा जोड़ना चाहते हैं? इसी फ़ाइल को टेम्पलेट की तरह कॉपी करें, अनुवाद करें, हर README की भाषा-पंक्ति में अपनी भाषा जोड़ें और pull request खोलें।

## 📜 लाइसेंस

सॉफ़्टवेयर इंजीनियरिंग पाठ्यक्रम (IT314) के शैक्षणिक मूल्यांकन के लिए प्रस्तुत। सर्वाधिकार **टीम OpenTirZ** के पास सुरक्षित।

<div align="center">

**कVaच — जोखिमों को पहचानें। प्रोजेक्ट को मज़बूत बनाएँ।** 🛡️

</div>
