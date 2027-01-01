# 002 · RTX 4060 Laptop 8 GB — CUDA / T07-F, T15–T20

Windows 11 Pro · Core i7-14650HX · RAM 32 GB · NVIDIA 555.99 · CUDA runtime 12.4 · llama.cpp b13815 (68ce80193)

1台で1モデルずつ測定。CLIは CUDA0、自動配置、余裕目標 1,024 MiB、コンテキスト 16,384、seed 1234。各GPU層数は未確認。Windowsの表示上のCUDA 12.5と実行時の12.4は別の値です。

One model at a time. CLI settings: CUDA0, automatic fit, 1,024 MiB target margin, 16,384 context, seed 1234. Actual layer allocation was not logged. Driver-reported CUDA version: 12.5.

| Model (file label) | Size | Audit prompt t/s | Audit generation t/s |
|---|---:|---:|---:|
| GPT-OSS 20B MXFP4 | 11.27 GiB | 329.9 | 36.7 |
| Qwen4 35B A3B UD-IQ2_S | 23.78 GiB | 27.2 | 38.1 |

[同じ監査問題 / Same audit task](../tests/audit_test13.txt)。両者とも3つの欠陥を指摘。ただしGPTはS01の根拠が追加経路だけ、Qwenはメソッドの呼び先とUndo後の履歴件数を誤認。Qwenの35Bはファイル名に基づく表記。ベンチのparams欄は56.38 Bで差の原因は未確認。

Both detected three defects. GPT justified S01 using only the add path. Qwen used the wrong receiver in examples and miscounted undo history. The Qwen filename says 35B while the benchmark reports 56.38 B parameters. This discrepancy is unresolved.

## T16 · llama-bench

3回反復の表示平均。PPは入力処理、TGは指定深度での128トークン生成。別測定なので合算して実際の応答時間とはしません。

Reported means over three repeats, tokens/s. Prompt processing (PP) and 128-token generation (TG) at the given depth are separate tests. These are not end-to-end latencies.

| Tokens / depth | GPT PP | Qwen PP | GPT TG | Qwen TG |
|---:|---:|---:|---:|---:|
| 0 | — | — | 32.00 ± 8.91 | 38.68 ± 2.17 |
| 2048 | 921.77 | 512.02 | 39.20 | 40.13 |
| 4096 | 1053.88 | 695.04 | 39.14 | 39.35 |
| 8192 | 1024.70 | 807.13 | 38.96 | 38.91 |
| 12288 | 1041.20 | 825.51 | 36.79 | 39.03 |

PowerShell: CUDA版の展開先で、各モデルのGGUFパスを指定。For split files select the first shard.

```powershell
$model = Read-Host 'GGUF path'
.\llama-bench.exe -m $model -dev CUDA0 -fitt 1024 -p "2048,4096,8192,12288" -n 128 -r 3
.\llama-bench.exe -m $model -dev CUDA0 -fitt 1024 -p 0 -n 128 -d "0,2048,4096,8192,12288" -r 3
```

## T17–T20 · CADを模した限定課題 / Synthetic CAD tasks

各条件1回。秒数はモデルごとの実行時間の合計。実ソフトの品質や一般的な正解率を示すものではありません。

Single trial per condition. Times sum CLI runs per model. These fixtures do not measure production reliability.

| Task | GPT | Qwen | GPT s | Qwen s |
|---|---:|---:|---:|---:|
| T17 長文 / padded audit | 21/24 | 24/24 | 190.0 | 212.7 |
| T18 横断解析 / cross-module audit | 11/12 | 12/12 | 215.7 | 206.5 |
| T19 新規実装 / implementation | 24/24 | 24/24 | 89.7 | 119.5 |
| T20 修正 / maintenance | 36/36 | 36/36 | 85.1 | 146.3 |

- T17 同じ6問に未使用コードを追加。本文の実測トークン数はGPT 1912/3680/7268/10856、Qwen 2039/4002/7995/11979。GPTは8k以外でS5を見落としました。Same six checks at four depths, not 24 independent questions. GPT missed failed-move history at three depths.
- T18 6モジュールの2変種で戻り値、判定、原因関数を照合。GPTはキャンセル時の参照共有を1回見落としました。Two variants, six modules. GPT missed one cancellation alias.
- T19–20 生成コードはPython構文の限定解釈で採点。T20は不具合8件と既存正常28件、両モデルとも関数の引数と対象外の関数を維持。A restricted interpreter evaluated generated code. Both models passed eight failing cases and retained 28 working cases, preserving signatures and untouched functions.

静的な試験データと実行手順は[ベンチマークブランチ](https://github.com/kashiwagi700-dev/LocalLLM-Lab/tree/benchmarks/benchmarks)を参照。See the benchmark branch for reproduction notes.
