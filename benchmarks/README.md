# GPT-OSS 20B · 比較手順 / Reproduction

[初回実測 / First runs](../docs/001-gpt-oss.md) · [共通問題 / Prompt](../tests/audit_test13.txt)

Windows PowerShellでリポジトリ直下から実行します。b13815の各配布物は別フォルダに展開し、パスとデバイス番号を実機に合わせます。公開問題は表示ログから復元したため原本とのバイト一致は未確認です。

Run from the repository root. Adjust paths and device IDs after extracting the two b13815 builds separately. The prompt was reconstructed from displayed text. Byte identity with the original is unverified.

```powershell
$vulkan = 'C:\LLM\Runtime\llama-vulkan-b13815\llama-cli.exe'
$cuda = 'C:\LLM\Runtime\llama-cuda-b13815\llama-cli.exe'
$model = 'C:\LLM\Models\GPT-OSS\gpt-oss-20b-MXFP4.gguf'
$prompt = (Resolve-Path .\tests\audit_test13.txt).Path
$common = @('-m',$model,'--fit','off','-c','16384','--seed','1234','--single-turn','-f',$prompt)
& $vulkan --list-devices
& $cuda --list-devices
Get-FileHash -Path $model,$prompt -Algorithm SHA256
```

1行ずつ、前の試験終了後に実行。Eは初回測定済み。Run one line at a time. E has one observation.

```powershell
# C: CPU
& $vulkan @common --device none -ngl 0
# B: Vulkan
& $vulkan @common --device Vulkan1 -ngl 4
# D: Vulkan, Flash Attention disabled
& $vulkan @common --device Vulkan1 -ngl 4 -fa off
# E: CUDA
& $cuda @common --device CUDA0 -ngl 4
```

今後は各条件を最低3回実行し、誤答も含めて記録します。速度は中央値と範囲で比較します。

For follow-up tests, run each configuration at least three times. Keep failures and compare median rates and ranges.

| Run / trial | Driver | Prompt t/s | Generation t/s | ID overwrite | Shared position | Invalid move | Notes |
|---|---|---|---|---|---|---|---|
| E / 1 | 555.99 | 7.6 | 17.2 | Collision only | Yes | Yes | S03 missed |
| F / 1 | 555.99 | 329.9 | 36.7 | Yes | Yes | Yes | S01 rationale incomplete |

## CUDA automatic fit / 自動配置

[測定結果 / Measurements](../docs/002-cuda.md)

```powershell
& $cuda -m $model --device CUDA0 --fit on --fit-target 1024 -c 16384 --seed 1234 --single-turn -f $prompt
```

## T17–20 再現メモ / Replication notes

Windows PowerShell・Python 3.12。各スクリプト冒頭のROOTとBINを確認。GPT-OSSのMXFP4とQwen4 IQ2_Sの2分割ファイルが必要です。1モデルずつ実行します。T17–18の正解、T19–20の非公開テストは採点器に含まれますが、モデルの入力には渡しません。答えを参照できるエージェントで測定しないでください。

Check ROOT and BIN in each script. Use the specific CUDA build, both GGUF models and both Qwen shards. Answer keys are in the harness, not in prompts. These are local experiments, not a blind leaderboard. Keep logs local.

```powershell
# Run from repository root on the benchmarks branch
foreach ($n in 17,18,19,20) {
    python ".\benchmarks\T$n.py" --self-test
    if ($LASTEXITCODE -ne 0) { throw "T$n failed" }
}
python .\benchmarks\T17.py --sizes 2000
python .\benchmarks\T17.py --sizes 4000 8000 12000
python .\benchmarks\T18.py
python .\benchmarks\T19.py
python .\benchmarks\T20.py
```

REVIEWは採点保留、SYNTAXは構文エラー、ERROR/TIMEOUTは実行失敗です。モデル出力は自動実行しません。生成物・ログは公開前に内容を確認してください。

REVIEW means manual review, SYNTAX is a syntax error, ERROR/TIMEOUT indicates a failed run. No generated file is executed. Inspect output before sharing it.
