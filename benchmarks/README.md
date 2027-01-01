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
