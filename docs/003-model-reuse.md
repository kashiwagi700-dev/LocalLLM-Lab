# 003 · 仕事が終わっても、モデルを15分残してみた
2027-01-02 · [実測記録一覧 / All runs](../README.md)

自宅のノートPCにコードの調査を頼んだら、答えが出たかどうかを知るために、私がGPUの使用率を眺めていました（笑）。そこで、仕事が終わったら元のチャットへ知らせる仕組みを組み、待ち時間も工程ごとに測ってみました。

## 2件目の準備は25.31秒から0.03秒に

Windows 11 Pro、RTX 4060 Laptop 8 GB、RAM 32 GB。llama.cpp の CUDA 版で Qwen4-35B-A3B（UD-IQ2_S）を使用。コンテキスト長は16,384、同時実行は1件です。

FreeCADの右クリックメニューを題材に「項目を削除するイベントとAPIは何か」と、同じソース抜粋で2回尋ねました。2件を一緒に登録し、順番に処理しました。各リクエストにはその依頼だけを渡しました。

| 工程 / Seconds | 初回 / Cold | 再利用 / Warm |
|---|---:|---:|
| 準備 / Preparation | 25.31 | 0.03 |
| 本推論 / Inference | 35.11 | 21.25 |
| 合計 / Sum | 60.42 | 21.28 |

初回の準備にはデバイス確認、サーバー起動と短い動作確認を含みます。2件目は動いているサーバーとモデルを確認して再利用しました。どちらの回答も、メニューの表示イベントで `removeAction()` を呼ぶという点で一致しました。

今回の差は合計39.14秒。そのうち25.28秒が準備の差です。**推論そのものが毎回速くなるとは、まだ言えません。** 同じ入力を連続して使った1組の測定で、プロンプトのキャッシュや出力量の影響を分離していません。

## 待っている間もメモリは使う

最後の推論から15分間、1モデルだけを保持します。別モデルの依頼が来たら、先に前のプロセスを終了します。待機中のある瞬間に、PC全体でGPU使用率0%、VRAM使用量6.2 / 8.0 GiBを観測しました。GPUが暇でも、ほかのアプリに渡せるメモリが増えるとは限りません。

## 11.7秒の推論に、なぜ51秒かかったか

別の短い依頼では、モデル準備0.05秒、推論11.7秒。それでも依頼登録からGitHubに完了通知が載るまで51秒かかりました。ローカルの監視画面では、依頼検出から参照元の照合完了まで約24秒。ここには取得やソース抽出も含まれ、個別の内訳は未測定です。

結果を保存して読み戻し、GitHubに完了を知らせると、ChatGPT側が結果を確認して元の会話へ返します。投稿完了、返信生成、端末への表示は別々に起きます。PCとスマホで表示に時間差が出たため、監視画面でも「投稿済み」と「受領確認」を分けました。

次は参照元の取得・抽出・照合を別々に計測します。自分の環境で比べるなら、初回と再利用を複数組、同じ入力と異なる入力の両方で測り、出力トークン数も残すと比較しやすくなります。

## English summary

I kept one llama.cpp server warm for 15 minutes after each request on an RTX 4060 Laptop with 8 GB of VRAM. Two consecutive requests used the same FreeCAD source excerpt and question, with no prior conversation supplied. Cold preparation included a device check, startup and a smoke test. Warm preparation checked the running server and model.

Preparation dropped from 25.31 to 0.03 seconds. The table covers preparation and inference only. One pair cannot establish a general inference speedup. Prompt caching and output length were not controlled. At one idle observation, total GPU utilization was 0% while 6.2 of 8.0 GiB of VRAM remained in use system-wide.

A separate short request took 11.7 seconds for inference and 51 seconds from submission to the GitHub completion post. The chat reply and device display came later. My next measurement will separate source retrieval, extraction and verification.
