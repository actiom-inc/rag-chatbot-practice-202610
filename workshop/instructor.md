# 講師用　AIと既存システムを組み合わせる

参加者には [受講者手順](README.md) を案内します。前回のチャット画面は立ち上げません。今回は、検索結果を受け取ったAIエージェントが回答とファイルを作成します。

## 研修前のリハーサル

受講者手順に沿って `workshop` でビルドとモデル準備を済ませます。以下はAPIキーや外部の生成AIを使いません。完成版でのリハーサル中も `mcp_server/server.py` は編集されません。

```sh
docker compose run --rm rag python -m unittest discover -s workshop/tests -v
docker compose up -d --wait rag
docker compose --env-file checkpoints/step2.env up -d --wait --no-deps mcp
docker compose exec -T mcp python check.py step2
docker compose --env-file checkpoints/step3.env up -d --wait --no-deps mcp
docker compose exec -T mcp python check.py step3
```

[接続手順](clients.md) でCLIを1つ登録します。冒頭のデモでは「当社の在宅勤務ガイドを参照して、新入社員向けのチェックリストをファイルにまとめてください」と依頼します。実行履歴の検索語と、取得した本文が成果物にどう反映されたかを見せます。実装に切り替えるときは `docker compose stop mcp` でデモを止めます。

## 当日の進行

| 経過 | 実施内容 | 到達点・判断 |
| --- | --- | --- |
| 0〜10分 | 前回の振り返り、完成デモ | どこで検索し、どこでファイルを書いたか質問する |
| 10〜20分 | STEP 1　検索API | 第8条と第9条が別のチャンクにまたがる箇所を確認 |
| 20〜40分 | STEP 2　起動・接続確認 | 40分で未完の人はSTEP 2完成版を手元にコピーして次へ |
| 40〜55分 | STEP 3　検索ツール | 55分で未完の人はSTEP 3完成版で起動。自作コードは残せる |
| 55〜65分 | STEP 4　CLI登録と3問 | AIが検索を実行したか、検索結果に根拠があったかを分けて確認 |
| 65〜80分 | STEP 5　出張申請10分、自由課題5分 | 全員で申請書レビューまで進む。遅れたら自由課題を省略 |
| 80〜90分 | 振り返り・質問・解除 | 利用権限、送信データ、更新操作の承認と実行記録を確認 |

## 答え合わせ

- 在宅勤務は原則、前営業日18時までに申請。当日の急な変更は上長に事前相談。住宅手当の金額は資料にない。在宅勤務の通信費補助との混同に注意。
- [出張旅費規程](../samples/04_travel_policy.txt) 第1条の適用対象は一般社員の国内出張。第8条の上限は税込12,000円／泊。15,000円 × 2泊の申請に対して上限合計24,000円、超過額は6,000円。
- 第9条の例外に触れ、超過理由を記録し、出張前に部門長の承認を得る。事後承認は原則不可。上限内の宿泊先に変える選択肢もある。「必ず自己負担」など規程にない扱いは断定できない。
- 回答と併せて `review.md` の保存先、原本の保持、ツール履歴、ファイル名と条文を確認する。正解でも、資料を直接読んだ場合はMCPを使って再試行する。

## 応用チャレンジ（任意）

STEP 3 完成後、早く終わった人は次から選びます。

| 課題 | 内容 | 確認 |
| --- | --- | --- |
| A | `GET /documents` を呼ぶ `list_documents()` を追加 | `sources` に4つのファイル名が入る |
| B | 検索ツールの説明文を短い版と具体的な版に変えて比較 | 同じ質問を新しい会話で試し、呼び出しの有無と引数を記録 |
| C | 社員情報APIを呼ぶ `get_employee(employee_id)` を追加 | 社員番号E001から部門長を調べ、規程が求める事前承認の依頼先を明記 |

Cでは `docker compose up -d --wait employees` で架空の社員情報APIを起動します。コンテナ内の `EMPLOYEE_URL` に `/employees/E001` をつないでGETします。社員番号は E と数字3桁に限定します。本人は営業部の山田太郎、部門長は佐藤花子です。ほかの社員番号は404を返します。

自作コードの変更後はSTEP 3の起動手順を再実行します。講師がA・Cの完成版を実演するときは以下を使い、ツールの追加後にAIのセッションを開き直してください。

```sh
docker compose --env-file checkpoints/challenge.env --profile challenge up -d --wait
docker compose exec -T mcp python check.py challenge
```

## 片付け

CLI登録を解除してから `docker compose --profile challenge down` を実行します。モデルキャッシュは次回も利用できます。DBは起動時に指定した4資料から再作成されます。前回のDB、追加サンプル、改訂版、ユーザーのアップロード資料は参照しません。
