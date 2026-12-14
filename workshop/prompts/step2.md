# STEP 2　接続確認用のツールを作る（8〜9ページ）

AIで `workshop/mcp_server` を開きます。8ページの要件を自分の言葉で伝えてみましょう。

`internal-rag` と `1.0.0` は完成版の例です。別の値を決めても構いません。STEP 4 で照合できるよう、決めた名前とバージョンを控えます。

## 最初の依頼

> server.py だけを編集してください。Pythonの mcp.server.fastmcp.FastMCP で、MCPサーバーを作ってください。コンテナ内の 0.0.0.0:8001、パス /mcp で待ち受け、transport_security には transport.py の LOCAL_ONLY を使います。
>
> 引数なしの get_server_info をツールとして登録し、接続確認に使うことを説明文に書いてください。戻り値は name にサーバー名、version にバージョンを入れた辞書にします。今回は例としてサーバー名を internal-rag、バージョンを 1.0.0 にし、{"name":"internal-rag","version":"1.0.0"} を返してください。仮の終了処理を置き換え、直接実行時に streamable-http で起動してください。検索機能はまだ追加しません。

## 確認

別のターミナルの workshop で実行します。

```sh
docker compose up -d --wait --force-recreate --no-deps mcp
docker compose exec -T mcp python check.py step2
```

ツール一覧に `get_server_info` があり、自分が指定した名前とバージョン、`OK: step2` が表示されることを確認します。

## OK: step2 が出なければ

次の文にエラーと `docker compose logs --tail=50 rag mcp` の該当箇所を追記します。

> 起動とツール呼び出しのどちらで失敗していますか。ログから原因を絞り、接続先の制限とテストは残して server.py だけを修正してください。

保存して上の2行を再実行します。[一覧](README.md)
