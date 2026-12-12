# STEP 4・5　AIエージェントを接続する

## 1. 業務用の作業フォルダを作る

`docker compose exec -T mcp python check.py step3` が成功してから、PC側の新しいターミナルを `workshop` フォルダで開きます。次の操作で申請書だけをリポジトリの外にコピーします。作成先が既にある場合は、未使用のフォルダ名に変えてください。

macOS / Linux

```sh
mkdir "$HOME/actiom-trip-lab" && cp exercise/application.md "$HOME/actiom-trip-lab/" && cd "$HOME/actiom-trip-lab"
```

Windows PowerShell

```powershell
New-Item -ItemType Directory -Path "$HOME/actiom-trip-lab" -ErrorAction Stop
Copy-Item ./exercise/application.md "$HOME/actiom-trip-lab/"
Set-Location "$HOME/actiom-trip-lab"
```

ここからは新しいフォルダで操作します。前の会話やリポジトリ内の資料を参照せず、MCPによる検索を確かめるためです。フォルダの移動だけでPC上のファイルへのアクセスを制限できるわけではありません。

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

この作業フォルダのプロジェクト設定に追加します。初回は先に作業フォルダで `gemini` を開きます。[フォルダの信頼確認](https://geminicli.com/docs/cli/trusted-folders/) が表示されたら、自分で作成したフォルダと申請書の中身を確認し、対象をこのフォルダだけに限定して **Trust folder** を選びます。いったん `/quit` で終了してから以下を実行します。登録時に `untrusted workspace` と出た場合も同じ手順で確認します。

```sh
gemini mcp add --scope project --transport http actiom-rag-lab http://127.0.0.1:8001/mcp
gemini mcp list
gemini
```

## 3. 接続を確かめる

この教材はローカルの認証なしサーバーです。Codexで `Auth: Unsupported` と表示されても、認証機能についての表示なので、次の方法で接続を判断します。

登録一覧に表示されても、まだツールを実行できるとは限りません。新しいセッションで `get_server_info` の実行を依頼し、サーバー名とバージョンが返るか確認します。利用許可を求められたら、対象ツールと引数を確認します。次に [STEP 4 の質問](README.md) を試します。

検索履歴が見つからないときは、AIの操作履歴にあるツール名と、別ターミナルの `workshop` で実行した `docker compose logs --tail=30 mcp rag` を見比べます。直近の `CallToolRequest` と `POST /search` を確認します。

## 4. 終了時に登録を解除する

CLIを終了して、同じ業務用フォルダで**今回追加したものだけ**を解除します。

| 利用したCLI | コマンド |
| --- | --- |
| Codex CLI | `codex mcp remove actiom-rag-lab` |
| Claude Code | `claude mcp remove --scope local actiom-rag-lab` |
| Gemini CLI | `gemini mcp remove --scope project actiom-rag-lab` |

登録時の一覧コマンドで解除を確認します。Dockerの停止は [受講者手順](README.md) に戻り、`workshop` で実行します。
