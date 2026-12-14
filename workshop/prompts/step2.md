# STEP 2　接続確認用のツールを作る（8〜9ページ）

AIで workshop/mcp_server を開きます。

## 最初の依頼

> server.py だけを編集してください。Pythonの mcp.server.fastmcp.FastMCP で、名前が internal-rag のMCPサーバーを作ってください。コンテナ内の 0.0.0.0:8001、パス /mcp で待ち受け、stateless_http=True、transport_security には transport.py の LOCAL_ONLY を使います。
>
> 引数なしの get_server_info をツールとして登録し、用途を説明するdocstringを付けてください。戻り値は {"name":"internal-rag","version":"1.0.0"} です。仮の終了処理を置き換え、直接実行時に streamable-http で起動してください。検索機能はまだ追加しません。

## 確認

別のターミナルの workshop で実行します。

```sh
docker compose up -d --wait --force-recreate --no-deps mcp
docker compose exec -T mcp python check.py step2
```

## OK: step2 が出なければ

次の文にエラーと docker compose logs --tail=30 mcp の該当箇所を追記します。

> 起動とツール呼び出しのどちらで失敗していますか。ログから原因を絞り、接続先の制限とテストは残して server.py だけを修正してください。

保存して上の2行を再実行します。[一覧](README.md)
