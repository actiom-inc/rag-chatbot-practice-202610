# STEP 1　検索結果を読み取る（5〜7ページ）

5ページの手順で `workshop` から `docker compose up -d --wait rag` を実行し、[起動確認](http://127.0.0.1:8000/health) で documents が4、chunks が9であることを確認します。ここではコードを変更しません。

[Swagger UI](http://127.0.0.1:8000/docs) の POST /search で Try it out を押し、次の内容で Execute を押します。

```json
{"query":"大阪出張の宿泊費の上限は？","top_k":3}
```

## 読み方に迷ったら

HTTP 200 と results を確認します。AIに相談する場合は、次の文の後ろに、画面の Response body を貼ります。

> このJSONの results を見て、宿泊費の上限と、上限を超えたときの条件がどこに書かれているか教えてください。それぞれ source、chunk、該当する text を示してください。この結果で分からない部分は分けてください。コード変更は不要です。

## 例外が見つからなければ

> 上限超過の手続きが見つかりそうな検索語を2つ提案してください。

自分で query を変えて再検索します。04_travel_policy.txt の第8条と第9条を探し、文章が途切れていれば同じ資料の次のチャンクも読んで、上限と例外の条件を確認します。

[一覧](README.md)
