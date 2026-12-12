"""Streamable HTTP でツールを列挙し、実際に呼び出して確認する。"""

import argparse
import asyncio
import json
import os

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def call(session, name, args):
    result = await session.call_tool(name, args)
    if result.isError:
        raise ValueError(f"{name} の実行失敗: {result.content}")
    data = result.structuredContent
    if data is None:
        data = json.loads(result.content[0].text)
    print(name, json.dumps(data, ensure_ascii=False, indent=2))
    return data


async def check(session, step):
    await session.initialize()
    tools = {tool.name: tool for tool in (await session.list_tools()).tools}
    print("ツール一覧:", ", ".join(tools))
    required = ["get_server_info"]
    if step != "step2":
        required.append("search_internal_documents")
    if step == "challenge":
        required.extend(["list_documents", "get_employee"])
    for name in required:
        if name not in tools or not tools[name].description:
            raise ValueError(f"{name} の登録と説明文を確認してください。")

    info = await call(session, "get_server_info", {})
    if not info.get("name") or not info.get("version"):
        raise ValueError("name と version が必要です。")
    if step == "step2":
        return

    # 引数の省略と指定を両方試す。直接APIを呼んだ場合の結果と照合する。
    async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
        for args in (
            {"query": "大阪出張の宿泊費の上限は？"},
            {"query": "在宅勤務の申請期限", "top_k": 1},
        ):
            result = await call(session, "search_internal_documents", args)
            response = await client.post(os.environ["RAG_URL"] + "/search", json=args)
            response.raise_for_status()
            if (
                not result.get("results")
                or result["results"] != response.json()["results"]
            ):
                raise ValueError(
                    "検索結果とAPIが一致しません。query、top_k、results の形式を確認してください。"
                )
    if step == "challenge":
        docs = await call(session, "list_documents", {})
        employee = await call(session, "get_employee", {"employee_id": "E001"})
        if len(docs["sources"]) != 4 or employee["department_head"] != "佐藤 花子":
            raise ValueError("資料一覧と社員情報を確認してください。")


async def main(step):
    async with (
        asyncio.timeout(60),
        httpx.AsyncClient(trust_env=False, timeout=30) as client,
        streamable_http_client("http://127.0.0.1:8001/mcp", http_client=client) as (
            read,
            write,
            _,
        ),
        ClientSession(read, write) as session,
    ):
        await check(session, step)
    print(f"OK: {step}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["step2", "step3", "challenge"])
    try:
        asyncio.run(main(parser.parse_args().step))
    except (ExceptionGroup, TimeoutError, httpx.HTTPError, ValueError) as error:
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        raise SystemExit(
            f"NG: {type(error).__name__} {error}\n詳しくは docker compose logs --tail=50 mcp rag"
        ) from None
