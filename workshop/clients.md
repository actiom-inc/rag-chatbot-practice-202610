# STEP 4・5　AIアプリから旅費規程を検索する

## 1. ホテルの空室一覧を用意する（スライド12）

`OK: step3` を確認したら、Dockerは起動したままにします。新しいターミナルを **`workshop` フォルダ** で開き、リポジトリの外に [hotels.csv](exercise/hotels.csv) だけをコピーします。配布ファイルやスライド22で準備済みなら、そのフォルダでターミナルを開いて第2項へ進みます。

作成先が既にあるときは、未使用の名前に変更してください。作成やコピーに失敗したら、次へ進む前に場所とファイル名を確認します。

macOS / Linux

```sh
mkdir "$HOME/actiom-hotel-lab" &&
  cp exercise/hotels.csv "$HOME/actiom-hotel-lab/" &&
  cd "$HOME/actiom-hotel-lab"
```

Windows PowerShell

```powershell
New-Item -ItemType Directory -Path "$HOME/actiom-hotel-lab" -ErrorAction Stop
Copy-Item ./exercise/hotels.csv "$HOME/actiom-hotel-lab/" -ErrorAction Stop
Set-Location "$HOME/actiom-hotel-lab"
```

ここからは **`actiom-hotel-lab`** で作業します。AIが空室一覧を手元で読み、規程はMCP経由で検索する流れを確認するため、規程やソースコードはコピーしません。作業場所を分けてもPC上のファイルへのアクセス自体は制限されないので、実行履歴を確認してください。

## 2. 使うCLIを1つ選ぶ

接続先は共通で `http://127.0.0.1:8001/mcp` です。PC上で直接動くCLIを使います。`actiom-rag-lab` という同名の登録が既にある場合は別名を選び、解除時も同じ名前を指定してください。

### [Codex CLI](https://developers.openai.com/codex/mcp/)

ユーザー設定に追加されるため、研修後に必ず解除します。

```sh
codex mcp add actiom-rag-lab --url http://127.0.0.1:8001/mcp
codex mcp list
codex
```

### [Claude Code](https://code.claude.com/docs/en/mcp)

この作業フォルダで利用するローカル設定です。

```sh
claude mcp add --scope local --transport http actiom-rag-lab http://127.0.0.1:8001/mcp
claude mcp list
claude
```

### [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/)

この作業フォルダのプロジェクト設定に追加します。初回は先に作業フォルダで `gemini` を開きます。[フォルダの信頼確認](https://geminicli.com/docs/cli/trusted-folders/) が表示されたら、自分で作成したフォルダと `hotels.csv` の内容を確認し、対象をこのフォルダだけに限定して **Trust folder** を選びます。いったん `/quit` で終了してから以下を実行します。登録時に `untrusted workspace` と出た場合も同じ手順で確認します。

```sh
gemini mcp add --scope project --transport http actiom-rag-lab http://127.0.0.1:8001/mcp
gemini mcp list
gemini
```

<a id="check"></a>

## 3. 接続を確かめる

この教材はローカルの認証なしサーバーです。Codexで `Auth: Unsupported` と表示されても、認証機能についての表示なので、次の方法で接続を判断します。

登録一覧に表示されても、まだツールを実行できるとは限りません。新しいセッションで `get_server_info` の実行を依頼し、サーバー名とバージョンが返るか確認します。利用許可を求められたら、対象ツールと引数を確認します。[STEP 4の3つのテーマ](README.md#step4) を試したら、[STEP 5](README.md#step5) で新しい会話を開きます。ホテルを選んだ後の経費相談は、必ずその会話で続けてください。

検索履歴が見つからないときは、AIの操作履歴にあるツール名と、別ターミナルの `workshop` で実行した `docker compose logs --tail=30 mcp rag` を見比べます。直近の `CallToolRequest` と `POST /search` を確認します。

<a id="remove"></a>

## 4. 終了時に登録を解除する

CLIを終了して、登録時のフォルダで **今回追加したものだけ** を解除します。

| 利用したCLI | コマンド |
| --- | --- |
| Codex CLI | `codex mcp remove actiom-rag-lab` |
| Claude Code | `claude mcp remove --scope local actiom-rag-lab` |
| Gemini CLI | `gemini mcp remove --scope project actiom-rag-lab` |

登録時の一覧コマンドで解除を確認します。Dockerの停止は [受講者手順の終了時](README.md#cleanup) に戻り、`workshop` で実行します。
