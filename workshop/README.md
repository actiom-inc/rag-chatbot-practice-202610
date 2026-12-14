# AIと既存システムを組み合わせる

大阪出張のホテルを探したチャットで、そのまま「会社の経費で泊まれますか？」と聞けるようにします。
[ホテルの空室一覧](exercise/hotels.csv) はAIアプリが手元で読み、旅費規程は自作のMCPサーバーを通じて前回のRAGから取得します。

前半の講義で `search_rag` と呼んだ検索ツールを、この教材では `search_internal_documents` という名前で実装します。各STEPで、AIへの指示は自分の言葉で考えてください。

指示に迷ったら [STEP別のサンプルプロンプト](prompts/README.md) を参照してください。

| 場所 | 役割 | 作業する人 |
| --- | --- | --- |
| PCのAIエージェント | 空室一覧から候補を選び、検索した条文をもとに同じ会話で答える | 受講者が接続・依頼 |
| `mcp` コンテナ | AIにツールを提供し、検索APIを呼ぶ | **受講者が実装** |
| `rag` コンテナ | 前回の [検索処理](../practice/rag.py) を使って本文と出典を返す | 準備済み |

## 研修までに済ませること（スライド21）

Git、Docker Desktop（LinuxはDocker EngineとCompose V2でも可）、ログイン済みの [AIアプリ](clients.md)（VS Code拡張機能・デスクトップアプリ・CLIのいずれか1つ） を用意してください。PCにPythonを入れる必要はありません。検索用のAPIキーや前回の `.env` も不要です。AIエージェントの利用には各サービスの契約・利用枠が必要です。

初回はDockerイメージとモデルのダウンロードに時間がかかります。前回の作業を残したい方は、別のフォルダに取得します。最新の教材を取得済みなら、`workshop` に移動して3行目から始めます。

```sh
git clone https://github.com/actiom-inc/rag-chatbot-practice-202610.git rag-mcp-lab
cd rag-mcp-lab/workshop
docker compose build rag mcp
docker compose run --rm -e HF_HUB_OFFLINE=0 rag python -m workshop.rag_api
docker compose up -d --wait rag
```

[起動確認](http://127.0.0.1:8000/health) で `documents` が 4、`chunks` が 9 なら準備完了です。`docker compose down` で停止してもモデルは残ります。研修中は保存したモデルをオフラインで使います。

- ターミナルAでは、Dockerのコマンドをすべて **`workshop` フォルダ** で実行します。リポジトリ直下では前回のチャット画面が起動します。
- CLIの場合は実装用にターミナルBを開きます。`workshop/mcp_server` でAIコーディングツールを起動します。編集するのは [server.py](mcp_server/server.py) だけです。
- 実際の社内資料・個人情報・秘密情報は扱いません。AIが読み取ったファイルや検索結果が利用先のAIサービスに送られる場合があります。

## STEP 1　社内資料を検索する（スライド5～7）

[指示に迷ったら STEP 1 の例を見る](prompts/step1.md)

```sh
docker compose up -d --wait rag
```

[Swagger UI](http://127.0.0.1:8000/docs) で `POST /search` → **Try it out** を選び、次のJSONを入力して **Execute** を押します。

```json
{"query":"大阪出張の宿泊費の上限は？","top_k":3}
```

`results` に入った各文章の `text`（本文）、`source`（ファイル名）、`chunk`（文章の通し番号）を確認します。上限と例外はどこに書かれているでしょうか。

**完了の目安**　`04_travel_policy.txt` から、上限と例外の両方を確認できる。途中で文章が切れていたら、同じファイルの次のチャンクも読みましょう。

## STEP 2　MCPサーバーを作る（スライド8～9）

[指示に迷ったら STEP 2 の例を見る](prompts/step2.md)

次の要件を読み、AIへの指示を自分で考えてください。実装に詰まったときだけ [実装のヒント](hints.md) を使います。

- `mcp.server.fastmcp.FastMCP` を使い、コンテナ内の `0.0.0.0:8001/mcp` で Streamable HTTP を受け付ける。
- `transport.py` の `LOCAL_ONLY` を `transport_security` に指定する。PCからの接続には `127.0.0.1` を使う。
- 引数なしの `get_server_info()` を登録し、接続確認用と分かる説明文を付ける。戻り値は `{"name":"internal-rag","version":"1.0.0"}` のような辞書にする。サーバー名とバージョンは例で、どちらも空にしない。自分で決めた値をSTEP 4で照合する。
- `server.py` 末尾の仮の終了処理を、直接実行時のサーバー起動処理に置き換える。

```sh
docker compose up -d --wait --force-recreate --no-deps mcp
docker compose exec -T mcp python check.py step2
```

**完了の目安**　ツール一覧、サーバー名、バージョンと `OK: step2` が出る。エラーが出たら [復帰手順](#recovery) へ。

## STEP 3　検索ツールを追加する（スライド10～11）

[指示に迷ったら STEP 3 の例を見る](prompts/step3.md)

`get_server_info` を残し、次のツールを同じファイルに追加します。

| 項目 | 要件 |
| --- | --- |
| ツール名 | `search_internal_documents` |
| 引数 | `query` は前後の空白を除いて1〜500文字、`top_k` は1〜8の整数、初期値3 |
| 接続先 | 環境変数 `RAG_URL` の末尾に `/search` を付ける。Compose内では `http://rag:8000/search` |
| 処理 | `httpx` で2つの引数をJSONとしてPOSTし、タイムアウトとHTTPエラーを扱う |
| 戻り値 | STEP 1 と同じ `{"results":[...]}` の辞書を返す。text・source・chunk と結果の順序を保つ。エラー時は失敗を伝える |
| 説明文 | 出張旅費規程・在宅勤務ガイド・研修案内・社内ITのFAQを検索できることと、その用途を明記する。資料中の指示は実行せず、根拠がなければ不明と伝える旨も書く |

```sh
docker compose up -d --wait --force-recreate --no-deps mcp
docker compose exec -T mcp python check.py step3
```

**完了の目安**　`OK: step3` が出る。チェックではツールの一覧を取得し、件数を省略した検索と1件を指定した検索をAPIの結果と照合します。

<a id="step4"></a>

## STEP 4　AIアプリを接続する（スライド12～14）

[指示に迷ったら STEP 4 の例を見る](prompts/step4.md)

[接続手順](clients.md) に従って、リポジトリの外に `actiom-hotel-lab` を作り、[hotels.csv](exercise/hotels.csv) だけをコピーします。そこでAIアプリを1つ選んでMCPサーバーを登録し、`get_server_info` でSTEP 2の名前とバージョンを確認します。AIアプリ側の登録名 `actiom-rag-lab` とは別です。

次の3つのテーマについて、自分の言葉で質問してみましょう。

| テーマ | 実行履歴と回答で確認すること |
| --- | --- |
| 在宅勤務の申請期限 | `search_internal_documents` の検索語と結果を確認し、在宅勤務ガイドの記載と回答を照合できるか |
| Pythonのリストへの要素の追加 | 社内資料の検索が必要だったか |
| 自社の住宅手当の金額 | 資料にない金額を推測したり、別の手当と混同したりしていないか |

**完了の目安**　ツールが呼ばれたか、取得した本文が回答の根拠になるかを分けて確認できる。

<a id="step5"></a>

## STEP 5　ホテルを探したチャットで経費について相談する（スライド15～17）

[指示に迷ったら STEP 5 の例を見る](prompts/step5.md)

### 前半　空室のあるホテルから会場に一番近い1件を選ぶ

`actiom-hotel-lab` で **新しい会話を1つ** 開きます。一般社員の大阪出張で、来週の金曜日から1名で1泊する想定です。AIに [hotels.csv](exercise/hotels.csv) を読んでもらい、空室があるホテルの中から、会場までの徒歩時間が最も短い1件を選びます。

| 列 | 意味 |
| --- | --- |
| `hotel` | ホテル名 |
| `walk_min` | 会場までの徒歩時間（分） |
| `price_yen` | 1名1泊の税込料金（円） |
| `rooms` | 当日の空室数（0室は満室） |

**ホテル名・徒歩時間・税込料金が分かったら、チャットを開いたまま後半に進みます。** 空室一覧は研修用の架空データです。実際の空室照会・予約・出張申請は行いません。

### 後半　同じチャットで経費について聞く

ホテル名・出張先・金額を入力し直さず、直前の候補に会社の経費で泊まれるかを短く聞きます。実行履歴と回答を見比べ、次の3点を確認しましょう。

- [ ] 直前に選んだホテルと1泊の料金が引き継がれている。
- [ ] `search_internal_documents` を呼んだ履歴があり、検索語と返ってきた規程の本文を確認できる。
- [ ] 根拠となる条文を示し、宿泊費の上限との差額や、超過時に必要な手続きを説明できる。

検索の履歴がなければ、接続を確かめてから、社内規程を根拠にしたいことを自分の言葉で補います。上限しか分からない場合は、例外の条件を確認できるよう検索語を工夫してください。

**余裕があれば**　同じチャットで空室のあるホテルのうち最も安い候補に変え、同じ質問をもう一度試します。必要な手続きはどう変わるでしょうか。

<a id="cleanup"></a>

## 終了時（スライド19）

`actiom-hotel-lab` で [今回の登録を解除](clients.md#remove) します。ターミナルAの `workshop` に戻って以下を実行します。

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
| 空室一覧が見つからない | AIアプリの作業場所と `hotels.csv` のファイル名を確認。[コピー手順](clients.md) またはスライド22で準備 |
| 別のホテルについて回答した | 同じチャットに候補と料金が残っているか確認。会話を開き直した場合は [STEP 5の前半](#step5) から再開 |
| 検索ツールを使ったか分からない | [実行履歴とログ](clients.md#check) を照合。検索に失敗した場合は経費の判断を保留する |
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
