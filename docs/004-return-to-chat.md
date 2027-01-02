# 004 · 自宅のAIが仕事を終えたら、話の続きができるか

2027-01-02 · [実測記録一覧 / All runs](../README.md)

「このチャットに、終わりましたと返してくれればいいんだよ」

自宅のノートPCで動くPythonから、開発の相談をしているChatGPTに、たった一言を送りたかった。別のチャットを開くと、何を頼んだのか、なぜその仕事が必要なのかをまた説明することになる。そこで、**依頼した会話に結果が戻り、そのまま次の相談ができること**を合格条件にしました。

途中で何度も、ほかの人の実験や不具合報告に助けられました。次に同じことを試す人のために、どこで勘違いしたかも書いておきます。

## 三つの役割をどうつないだか

私の開発環境を MAGI と呼んでいます。手元では制作・解析役の MELCHIOR と検証役の BALTHASAR が、1台のPCで交代して動きます。三つ目の役割、結果を読んで私と次の手を考える CASPER は、普段から相談している ChatGPT が担当します。

今回の実案件は、FreeCADで床を右クリックするとメニューが上にずれる問題です。検証役に、どこで表示項目を削っているかを調べてもらいました。

1. 相談中のチャットから、対象ソースの版と調査範囲を指定した依頼を非公開のGitHubリポジトリに登録。
2. 自宅のPythonが依頼を検出。指定箇所を抽出し、ローカルモデルへ渡します。
3. Pythonが結果を保存し、GitHubから読み戻して照合。指定のプルリクエストに、依頼番号、結果のコミット、依頼内容のハッシュだけを投稿します。
4. ChatGPTのイベントタスクがコメントを受け、指定版の結果を取得。対応関係を確認し、元の会話に要点と次の計測案を返します。

検証役の報告では、メニューの表示時に項目を削っていました。そこで、削除前後と次のイベントループで位置と寸法を測る案まで進みました。位置ずれの原因はまだ確定していません。

## 試すなら、この順番がおすすめです

| 試験 | 仕掛け | 確認できること |
|---|---|---|
| 宛先 | Pythonで英数字6文字をその場で生成し、固定の接頭辞を付けて投稿 | 元の会話に同じ6文字が出るか |
| 読み戻し | 通知文には書かず、結果ファイルだけに別の合言葉を入れる | 受信した側がファイルまで読めたか |
| 会話の続き | スマホで返信を確認。PCは再読み込みせず、番号を教えずに「直前の番号は？」と聞く | 次の通常応答でも番号を答えられるか |
| 実案件 | 新しい依頼を出し、人が結果を貼り付けずに待つ | 結果の受領、評価、次の提案まで戻るか |

三つ目の試験ではGitHubやタスク履歴を再参照せずに正答しました。同じ会話で文脈が続くことは確認できました。実行中の処理そのものが中断位置から再開したことまでは確認していません。

## GPUが静かになっても、返事が来ない

最初の実案件では、GPUの負荷が落ちたので調べたら、結果ファイルはすでにGitHubにありました。常駐中のプログラムには、まだ完了通知を送る機能が入っていなかったのです。保存済みの結果だけを送って確認し、次に新しい依頼で一往復させました。

もう一つの落とし穴は画面表示です。スマホには返事が来ているのに、開いたままのPCには出てこないことがありました。

| 待っている間の操作 | 依頼から完了投稿まで | 投稿から返信記録まで |
|---|---:|---:|
| 会話なし | 2分07秒 | 5分58秒 |
| 同じチャットで会話 | 2分55秒 | 33秒 |
| 別のチャットで会話 | 2分32秒 | 37秒 |

各条件1回。3回とも元の会話に返信が記録されました。最後の列に端末の表示待ちは含みません。途中の会話が遅れの原因かどうかは、この回数では分かりません。

今は監視画面で「結果保存」「GitHub投稿」「受領確認」を分けています。PCに受領確認を返す仕組みは未実装です。投稿に成功しても受領欄は未確認のままにしています。

## 手掛かりになった資料と事例

- [AWS Step Functions のコールバック例](https://docs.aws.amazon.com/step-functions/latest/dg/callback-task-sample-sqs.html) — 外部処理の完了を待ち、識別子で対応付ける考え方を参考にしました。今回の構成ではAWSを使っていません。
- [OpenAI のイベントタスクの説明](https://help.openai.com/ja-jp/articles/10291617-scheduled-tasks-in-chatgpt) — GitHubのイベント、実行条件、受信後の指示を分けて設定する手掛かりです。利用できる機能と権限は環境ごとに確認してください。
- [Webとスマホで同じ会話の表示がずれるという利用者の報告](https://community.openai.com/t/feature-request-refresh-conversation-button/1391284) — 受信と画面表示を分けて計測するきっかけになりました。原因を特定する公式見解ではありません。

試すときは模擬データから。受信対象のリポジトリ、投稿者、コメント形式を限定し、イベントに本文がなければコメントIDで原文を取得します。結果の文章はデータとして扱い、そこに書かれた指示を実行しません。ハッシュは照合用で、承認の代わりにはなりません。

次に確かめたいのは、会話の長さが上限に達したときに、未受領の仕事をどう引き継ぐかです。

## English summary

I wanted a Python job on my laptop to report back to the ChatGPT conversation where we had discussed the work. Two local models alternate on one machine. ChatGPT takes the third role, reviewing the result and discussing the next step with me.

A local watcher saves the result, verifies it by reading it back, and posts a reference on a private GitHub pull request. A ChatGPT task reads the pinned result and reports in the original chat. I tested routing with a random code, file retrieval with a second code hidden in the result, and conversational continuity by asking for the first code without pasting it back.

The first real job finished silently because the running watcher lacked the notification step. Later, all three comparison runs returned to the original conversation, but an open desktop view could lag behind the phone. Measure result storage, notification, reply creation and screen display separately. These observations do not establish that an interrupted process resumed or that chatting caused the delay.
