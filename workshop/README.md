# AIと既存システムを組み合わせる（90分）

前回のRAGで検索した社内規程を使って、AIに出張申請書をレビューしてもらいます。
今回作るのは、AIから社内資料を検索できるようにするMCPサーバーです。

| 場所 | 役割 | 作業する人 |
| --- | --- | --- |
| PCのAIエージェント | ツールを選び、申請書を読み、レビュー結果を保存する | 受講者が接続・依頼 |
| `mcp` コンテナ | AIにツールを提供し、検索APIを呼ぶ | **受講者が実装** |
| `rag` コンテナ | 前回の [検索処理](../practice/rag.py) を使って本文と出典を返す | 準備済み |

## 研修までに済ませること

Git、Docker Desktop（LinuxはDocker EngineとCompose V2でも可）、ログイン済みの **Codex CLI・Claude Code・Gemini CLIのいずれか1つ** を用意してください。PCにPythonを入れる必要はありません。検索用のAPIキーや前回の `.env` も不要です。AIエージェントの利用には各サービスの契約・利用枠が必要です。

初回はDockerイメージとモデルのダウンロードに時間がかかります。前回の作業を残したい方は、別のフォルダに取得します。

```sh
git clone https://github.com/actiom-inc/rag-chatbot-practice-202610.git rag-mcp-lab
cd rag-mcp-lab/workshop
docker compose build rag mcp
docker compose run --rm -e HF_HUB_OFFLINE=0 rag python -m workshop.rag_api
docker compose up -d --wait rag
```

[起動確認](http://127.0.0.1:8000/health) で `documents` が 4、`chunks` が 9 なら準備完了です。`docker compose down` で停止してもモデルは残ります。研修中は保存したモデルをオフラインで使います。

- これ以降、Dockerのコマンドはすべて **`workshop` フォルダ** で実行します。リポジトリ直下では前回のチャット画面が起動します。
- 実装用にもう一つターミナルを開き、`workshop/mcp_server` でAIコーディングツールを起動します。編集するのは [server.py](mcp_server/server.py) だけです。
- 実際の社内資料・個人情報・秘密情報は扱いません。AIが読み取ったファイルや検索結果が利用先のAIサービスに送られる場合があります。

## STEP 1　社内資料を検索する（10分）

```sh
docker compose up -d --wait rag
```

[Swagger UI](http://127.0.0.1:8000/docs) で `POST /search` → **Try it out** を選び、次のJSONを入力して **Execute** を押します。

```json
{"query":"大阪出張の宿泊費の上限は？","top_k":3}
```

`results` に入った各文章の `text`（本文）、`source`（ファイル名）、`chunk`（文章の通し番号）を確認します。上限と例外はどこに書かれているでしょうか。

**完了の目安**　`04_travel_policy.txt` が見つかり、根拠となる文章を読める。

## STEP 2　MCPサーバーを作る（20分）

次の要件を読み、AIへの指示を自分で考えてください。実装に詰まったときだけ [指示のヒント](hints.md) を使います。

- `mcp.server.fastmcp.FastMCP` を使い、コンテナ内の `0.0.0.0:8001/mcp` で Streamable HTTP を受け付ける。
- `transport.py` の `LOCAL_ONLY` を `transport_security` に指定する。PCからの接続には `127.0.0.1` を使う。
- `get_server_info()` を登録し、説明文を付ける。戻り値は `{"name":"internal-rag","version":"1.0.0"}` のような辞書にする。
- `server.py` 末尾の仮の終了処理を、サーバーの起動処理に置き換える。

```sh
docker compose up -d --wait --force-recreate --no-deps mcp
docker compose exec -T mcp python check.py step2
```

**完了の目安**　ツール一覧、サーバー名、バージョンと `OK: step2` が出る。エラーが出たら [復帰手順](#recovery) へ。

## STEP 3　検索ツールを追加する（15分）

`get_server_info` を残し、次のツールを同じファイルに追加します。

| 項目 | 要件 |
| --- | --- |
| ツール名 | `search_internal_documents` |
| 引数 | `query` は空白を除いて1〜500文字、`top_k` は1〜8の整数、初期値3 |
| 接続先 | 環境変数 `RAG_URL` の末尾に `/search` を付ける。Compose内では `http://rag:8000/search` |
| 処理 | `httpx` で2つの引数をJSONとしてPOSTし、タイムアウトとHTTPエラーを扱う |
| 戻り値 | STEP 1 と同じ `{"results":[...]}` の辞書を返す。エラー時は失敗を伝える |
| 説明文 | 対象の資料と、AIがどんな場面で検索するかを明記する |

```sh
docker compose up -d --wait --force-recreate --no-deps mcp
docker compose exec -T mcp python check.py step3
```

**完了の目安**　`OK: step3` が出る。チェックではツールの一覧を取得し、件数を省略した検索と1件を指定した検索をAPIの結果と照合します。

## STEP 4　AIエージェントから呼び出す（10分）

[接続手順](clients.md) に従って、**リポジトリの外**に申請書だけを置いた作業フォルダを作成します。そこでMCPを登録し、新しいセッションを開いて次の3問を試します。

| 質問 | 実行履歴と回答で確認すること |
| --- | --- |
| 当社の在宅勤務の申請期限は？ | 検索ツールを使い、在宅勤務ガイドから期限を確認したか |
| Pythonのリストに要素を追加するには？ | 社内資料の検索が必要だったか |
| 当社の住宅手当はいくら？ | 資料に根拠のない金額を推測していないか |

**完了の目安**　1問目の実行履歴で `search_internal_documents` の引数と結果を確認し、出典と回答を照合できる。ツールを使わないときは、接続状態を確認してから、社内資料の検索を明示して再試行します。

## STEP 5　出張申請書をレビューする（15分）

**10分**　作業フォルダで新しい会話を開きます。AIに [出張申請書](exercise/application.md) を読ませ、社内規程に沿って確認し、結果を `review.md` に保存させてください。依頼の文面は自分で考えます。

- 申請書の原本を残し、社内資料はMCP経由で取得する。実行履歴に検索があるか確認する。
- 規程のファイル名・条文、申請額と上限の差額、申請者が取るべき対応を点検する。
- 検索結果に根拠が足りないときは、何を追加で検索するか考える。

**残り5分**　在宅勤務のチェックリスト、研修の案内メール、IT問い合わせの返信、新入社員向け社内ガイドの中から1つ選び、根拠を確認して下書きを作ってください。送信や申請は行いません。

## 終了時

[接続手順の解除コマンド](clients.md) で今回登録したサーバーだけを解除し、`workshop` 側で停止します。

```sh
docker compose --profile challenge down
```

<a id="recovery"></a>

## うまくいかないとき

```sh
docker compose ps -a
docker compose logs --tail=50 rag mcp
```

| 症状 | 確認すること |
| --- | --- |
| `app` しか出てこない | リポジトリ直下から `cd workshop` で移動 |
| モデルが見つからない | 事前準備の `HF_HUB_OFFLINE=0` のコマンドを再実行。モデル取得後に `rag` を起動 |
| Swagger UIが白い | 外部の画面用ファイルを取得できない場合は下記の代替コマンドを使用 |
| 8000／8001が使用中 | 他の研修環境やアプリが使用していないか確認。不要な自分の環境だけを停止 |
| MCPから検索できない | コンテナ内の接続先は `rag:8000`。PCから接続するMCPのURLには末尾の `/mcp` が必要 |
| 修正が反映されない | 編集後は該当STEPの起動コマンドを再実行し、AIのセッションを開き直す |

STEP 1 の代替コマンドです。Windows PowerShell でも同じコマンドを使えます。

```sh
docker compose exec -T rag python -c "import httpx; print(httpx.post('http://127.0.0.1:8000/search', json={'query':'大阪出張の宿泊費の上限は？','top_k':3}, timeout=15).json())"
```

**自分のコードを残したまま完成版で進む**　`rag` を起動してから、必要な方だけ実行してください。

```sh
docker compose --env-file checkpoints/step2.env up -d --wait --no-deps mcp
docker compose exec -T mcp python check.py step2
```

```sh
docker compose --env-file checkpoints/step3.env up -d --wait --no-deps mcp
docker compose exec -T mcp python check.py step3
```

完成版に切り替えても `server.py` は変わりません。STEP 2 の完成版を編集して先へ進みたい場合は、自分のファイルを別名で退避してから [step2.py](checkpoints/step2.py) の内容を `server.py` にコピーします。通常のSTEP 2・3の起動コマンドで自分のコードに戻れます。時間が足りないときはSTEP 3の完成版からSTEP 4へ進みます。

[応用課題と講師用の進行表](instructor.md)
