<div align="center">

<img src="../Logos/OpenTirZ.png" alt="OpenTirZ" width="110" valign="middle"/>&nbsp;&nbsp;<b>×</b>&nbsp;&nbsp;<img src="../Logos/kavach_logo.png" alt="कVaच (KAVACH)" width="110" valign="middle"/>

# कVaच (KAVACH) — AI ソフトウェアプロジェクト ヘルス＆リスクアナライザー

### 🛡️ *リスクを見抜き、プロジェクトを強く。* 🛡️

**GitHub リポジトリに接続し、決定論的なスコアリング エンジンでエンジニアリング デリバリーの健康度を評価、根拠に基づく GenAI エグゼクティブ インサイトを生成、ブランド付き複数ページの PDF 監査レポートを出力する、エンドツーエンドのソフトウェアプロジェクト ヘルス＆リスク インテリジェンス プラットフォーム。**

[![CI Pipeline](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

**🌐 言語を選択：**

[🌍 English](../README.md) | [हिन्दी](README.hi.md) | [简体中文](README.zh-CN.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | **日本語** | [Português](README.pt-BR.md)

---

</div>

## 🎯 कVaच とは？

**कVaच (KAVACH)** は、GitHub リポジトリに接続してコミット・プルリクエスト・イシュー・コントリビューター・マイルストーンのテレメトリを同期し、決定論的な **0–100 総合ヘルス インデックス**を算出、根拠に基づく GenAI サマリーとブランド付き PDF 監査レポートを生成する、エンドツーエンドの**ソフトウェアプロジェクト ヘルス＆リスク インテリジェンス プラットフォーム**です。

エンジニアリング リーダーは、データがあちこちに散在しているため、初期の警告サインを見逃しがちです。レビューで長く滞留するプルリクエスト、一人の開発者に偏るバス ファクター、活動のないまま放置されるイシュー。कVaच はこうした散在するテレメトリを、明確で説明可能・行動可能な一つの健康スナップショットに変換します。すべてのスコアは完全に決定論的な数式から計算され、生成 AI はそれらの実メトリクスに基づいて要約を書くだけで、決してデータを捏造しません。

## ✨ 主な機能

- 🔐 **メール認証 & OTP ログイン** — Gmail REST API（OAuth2 over HTTPS 443）経由。JWT 認証とブルートフォース ロックアウト保護。
- 👥 **ロールベース アクセス制御（RBAC）** — `admin`・`project_manager`・`developer` の 3 ロールと保護されたルート。
- 🔄 **GitHub テレメトリ同期** — コミット、コントリビューター、PR、イシュー、マイルストーン。リアルタイム Webhook 対応、MongoDB の複合ユニーク インデックスで重複防止。
- 🧮 **決定論的ヘルス エンジン** — 透明な重み付けによる 0–100 総合スコア。データ不足時は `insufficient_data` として重みを動的に再配分 — 不当な減点はありません。
- 🤖 **LangGraph / LLM レポート パイプライン** — 実メトリクスに根ざしたエグゼクティブ サマリーと実行可能な推奨事項。
- 📄 **ブランド付き複数ページ PDF レポート** — `xhtml2pdf` + Jinja2 による表紙・透かし・メトリクス表付き。メールと Slack で配信。
- 📊 **インタラクティブな React ダッシュボード** — ヘルス シールド ゲージ、リスク フラグ、コミット ヒートマップ、レポート、アピール、管理パネル。
- 🛡️ **アピール & 監査ログ** — 開発者はフラグにアピールでき、管理者は改変不能な監査ログを確認できます。

## 📊 ヘルス スコア モデル

कVaच は 4 つの指標から **0–100 の総合ヘルス スコア**を算出します：

| 指標 | 評価内容 | 既定のしきい値 |
| :--- | :--- | :--- |
| 🧵 レビュー フロー (`bottlenecks`) | レビュー滞留が長期化した PR | PR 経過 `> 48 時間` |
| ⚖️ ワークロード (`workload`) | 開発者の貢献分布（バス ファクター） | 設定可能 |
| 🗂 イシューの鮮度 (`stale_issues`) | 活動のない未解決イシュー | 非活動 `> 14 日` |
| 📅 スケジュール ベロシティ (`schedule_risk`) | マイルストーン／スプリントの達成率 | マイルストーン設定に依存 |

**スコア帯：** 🟢 **Good** `≥ 75` · 🟡 **Caution** `50–74` · 🔴 **At Risk** `< 50`

> **動的重み再配分：** マイルストーンなどの任意データソースが未設定の場合、その重みは残りの指標へ自動的に再配分されます — プロジェクトが不当にペナルティを受けることも、スコアが捏造されることもありません。

## 🚀 クイック スタート

```bash
git clone https://github.com/OpenTirZ/Ai-Software-Project-Health-and-Risk-Analyzer.git
cd Ai-Software-Project-Health-and-Risk-Analyzer
cp .env.example .env   # MONGO_URI、JWT_SECRET_KEY、GITHUB_TOKEN、OPENROUTER_API_KEY などを設定
```

**Docker Compose（推奨）：**
```bash
docker compose up --build
```
- 🖥 フロントエンド：http://localhost:3000
- 📘 API ドキュメント（Swagger）：http://localhost:8000/docs
- ❤️ ヘルス チェック：http://localhost:8000/api/health

**Docker なしでローカル実行：**
```bash
pip install -r requirements.txt
uvicorn Backend.main:app --reload --host 0.0.0.0 --port 8000   # バックエンド
cd Frontend && npm install && npm run dev                      # フロントエンド
```

## 🛠 技術スタック

| レイヤー | 技術 |
| :--- | :--- |
| フロントエンド | React 19、TypeScript、Vite 8、Tailwind CSS v4、React Router v7、Recharts |
| バックエンド | Python 3.12+、FastAPI 0.135、Pydantic v2、Uvicorn、PyMongo |
| データベース | MongoDB Atlas（複合ユニーク インデックス） |
| AI & レポーティング | LangGraph、OpenRouter LLM、Jinja2、xhtml2pdf |
| 認証 & メール | JWT (`python-jose`)、bcrypt、Gmail REST API |
| テスト & CI | pytest、mongomock、vitest、Playwright、GitHub Actions |
| デプロイ | Docker、Docker Compose、Nginx、Render Cloud |

## 👥 Team OpenTirZ

ソフトウェア工学演習（IT314）向けに **Team OpenTirZ** が開発しました：**Shah Varshil**（バックエンド リード・DevOps）、**Vandit**（フロントエンド リード）、**Tirth Patel**（データベース・AI エンジニア）、**Ramit**（認証・セキュリティ）、**Shivani Chaudhary**（セキュリティ・QA）、**Darpan Sherathiya**（Git アナリティクス）、**Gaurav Rathod**（プロジェクト マネジメント）、**Prince Savaliya**（GitHub 統合）、**Yagnik N.**（RBAC・アジャイル リード）、**Om Patel**（データ パイプライン）。

## 🌐 言語

| 言語 | ファイル |
| :--- | :--- |
| 🌍 English *(メイン)* | [`README.md`](../README.md) |
| हिन्दी | [`README.hi.md`](README.hi.md) |
| 简体中文 | [`README.zh-CN.md`](README.zh-CN.md) |
| 한국어 | [`README.ko.md`](README.ko.md) |
| Español | [`README.es.md`](README.es.md) |
| Français | [`README.fr.md`](README.fr.md) |
| Deutsch | [`README.de.md`](README.de.md) |
| 日本語 | [`README.ja.md`](README.ja.md) |
| Português | [`README.pt-BR.md`](README.pt-BR.md) |

> 💡 別の言語を追加したいですか？このファイルをテンプレートとしてコピーして翻訳し、各 README の言語行に追加して、pull request を出してください。

## 📜 ライセンス

ソフトウェア工学カリキュラム（IT314）の学術評価のために提出されています。全著作権は **Team OpenTirZ** に帰属します。

<div align="center">

**कVaच — リスクを見抜き、プロジェクトを強く。** 🛡️

</div>
