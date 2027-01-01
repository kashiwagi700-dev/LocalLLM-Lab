# 001 · GPT-OSS 20B MXFP4 — CPU / Vulkan / CUDA

2027-01-01 · Windows 11 Pro · Core i7-14650HX · 32 GB RAM · RTX 4060 Laptop 8 GB · NVIDIA 555.99 · llama.cpp b13815 (68ce80193)

[GGUF source](https://huggingface.co/ggml-org/gpt-oss-20b-GGUF) · [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases/tag/b13815)

## 観測 / Observations

同一の日本語コード監査問題。数値は各1回のCLI表示値です。FAはFlash Attentionの指定で、自動時に実際に選択された経路は未確認です。

Same Japanese audit task, one CLI run per row. Rates are tokens/s. Auto denotes the requested default, not a verified kernel.

| Run | Device / layers | FA | Seed | Prompt | Generation | Main defects identified |
|---|---|---|---|---:|---:|---|
| A | CPU / 0 | auto | default | 63.1 | 19.4 | 3/3 |
| B | Vulkan / 4 | auto | 1234 | 89.9 | 16.7 | Invented syntax errors |
| C | CPU / 0 | auto | 1234 | 63.5 | 20.3 | 3/3 |
| D | Vulkan / 4 | off | 1234 | 77.3 | 5.5 | 2/3 |
| E | CUDA / 4 | auto | 1234 | 7.6 | 17.2 | 3/3 |

## 判定根拠 / Checks

1. 複製先に既存IDを渡すと辞書の登録が上書きされる。Existing ID silently replaces a dictionary entry.
2. 複製元と複製先の座標が連動する。The copy shares the original coordinate list.
3. 無効な軸で移動に失敗しても履歴が増える。A failed move adds an undo entry.

Cは3件を指摘したものの、既存IDで例外が出ると誤記。Dは上書きを見落としました。Cの3/3は検出数のみです。

C found all three issues but wrongly predicted an exception on overwrite. D missed the overwrite. The counts measure detection only.

## 解釈 / Limits

この結果だけでVulkan、FA、ドライバーのいずれが原因かは判定できません。次は同一ビルドのCUDA 4層で比較します。

The cause remains open. A fixed seed does not guarantee identical output across backends. Run E used the CUDA 12.4 test procedure. Actual layer placement was not independently verified.

## E · 初回結果 / First run

3件の再現例をPythonで確認。元の座標は [10, 0, 0]、無効軸操作後の履歴は1件、ID 5は例外なくDからCに置換。回答はID衝突を検出しましたが、上書きまでは説明せず、S03を合格としました。入力速度低下の原因は未確認です。

Python confirmed the three examples. The answer caught the ID collision but missed the overwrite consequence and passed S03. The low prompt rate needs a repeat run.
