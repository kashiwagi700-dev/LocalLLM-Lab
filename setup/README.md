# Windows 11 · ローカルAPIの起動 / Local API smoke test

**実機検証前 / Untested draft** — 1モデル、1ジョブ、同じPCからのみ接続。CPUで応答を確認してからGPUを試します。

One model, one job, loopback only. Start with CPU inference to establish a baseline. The lab has verified CLI inference only, including an initial CUDA test.

## 1. 準備 / Prepare

[llama.cpp b13815](https://github.com/ggml-org/llama.cpp/releases/tag/b13815) の Windows x64 CPU版を専用フォルダに展開します。[GPT-OSS 20B MXFP4](https://huggingface.co/ggml-org/gpt-oss-20b-GGUF/blob/main/gpt-oss-20b-MXFP4.gguf) を別途用意します。以下のパスは例です。ほかの推論プロセスを終了してから始めます。

Extract the Windows x64 CPU build into its own folder. Download the linked GGUF separately. Adjust both paths below and close other inference processes.

## 2. PowerShell A

```powershell
Set-Location C:\LLM\Runtime\llama-cpu-b13815
$model = "C:\LLM\Models\GPT-OSS\gpt-oss-20b-MXFP4.gguf"
if ((Get-FileHash -LiteralPath $model -Algorithm SHA256 -ErrorAction Stop).Hash -ne '27cd6c432c7672cb812a92f611cf3ba7bbc35928262bb1e1253ff4ee6ae35901') {
    throw 'Check model version and SHA256'
}
.\llama-server.exe --version
.\llama-server.exe -m $model --device none -ngl 0 --fit off -c 16384 -np 1 --host 127.0.0.1 --port 8080
```

## 3. PowerShell B

読み込み完了後に実行します。起動確認と、実際の回答確認を分けます。

After loading, check readiness and then inspect a real response.

```powershell
$base = 'http://127.0.0.1:8080'
Invoke-RestMethod "$base/health" -ErrorAction Stop
$body = @{
    model = (Invoke-RestMethod "$base/v1/models").data[0].id
    messages = @(@{role='user'; content='日本語で一文だけ自己紹介してください。'})
    stream = $false
} | ConvertTo-Json -Depth 5
$r = Invoke-RestMethod "$base/v1/chat/completions" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))
$r.choices[0].message.content
```

日本語の一文が返るか確認し、Aで Ctrl+C を押して終了。外部接続は未検証です。

Check for one Japanese sentence and press Ctrl+C in A to stop. Remote access is outside this test.

[Server reference](https://github.com/ggml-org/llama.cpp/blob/b13815/tools/server/README.md)
