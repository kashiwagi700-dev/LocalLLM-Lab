# LocalLLM-Lab

**GPUは増やせない。じゃあ、手元のノートPCでどこまでできる？**

昔はCOBOLで仕事をしていました。今は趣味でFreeCADのプラント設計支援ツールを作っています。AIにコードの監査を頼んでみたら、今度は監査役のAIをどう検査するかが気になってきました（笑）。

同じ問題をCPUとGPUに解かせ、答えが違えばPythonで確かめる。昔のジョブ管理の経験まで引っ張り出して、自宅のノートPCを開発用AIサーバーに育てているところです。誰かの不具合報告に助けられたので、ここには失敗した条件も残します。

**How far can one laptop go with 8 GB of VRAM?**

I used to work with COBOL. Now I build plant design tools for FreeCAD as a hobby. I asked an AI to audit my code, then found myself auditing the auditor. This lab follows my attempt to turn a laptop into a local development server. Other people's bug reports helped me, so I share failed experiments too.

## 目的別の入口 / Start here

| 目的 / Goal | 内容 / Status |
|---|---|
| [サーバーを組む / Server setup](https://github.com/kashiwagi700-dev/LocalLLM-Lab/blob/server-setup/setup/README.md) | Windows・ローカルAPIの試験手順。実機検証前 / Draft, not yet tested |
| [異常な回答を調べる / Troubleshooting](https://github.com/kashiwagi700-dev/LocalLLM-Lab/blob/troubleshooting/issues/001.md) | GPT-OSSが存在しない構文エラーを報告。原因未確定 / Invented syntax errors, open |
| [自分のPCで比べる / Benchmarks](https://github.com/kashiwagi700-dev/LocalLLM-Lab/blob/benchmarks/benchmarks/README.md) | 比較コマンドと記録方法 / Commands and run log |

## 実測記録 / Recorded runs

- [004 · 自宅のAIが仕事を終えたら、話の続きができるか / Returning to the original chat](docs/004-return-to-chat.md)

- [003 · モデルを15分残したら、2件目の準備は0.03秒 / Keeping one model warm](docs/003-model-reuse.md)

- [002 · CUDA自動配置と監査・制作・修正試験 / CUDA and CAD tasks](docs/002-cuda.md)

- [001 · GPT-OSS 20B MXFP4 — CPU vs Vulkan vs CUDA](docs/001-gpt-oss.md)
- [共通監査問題 / Japanese audit prompt](tests/audit_test13.txt)

Windows 11 Pro · RTX 4060 Laptop 8 GB · RAM 32 GB · llama.cpp

各作業ブランチで試し、確認した結果をここに集約します。開発元への不具合報告とは区別しています。

Each topic has a working branch. This page collects observed results. An observation here does not establish an upstream bug.
