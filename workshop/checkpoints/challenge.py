"""応用 A・C の完成版。STEP 3 に読み取り専用ツールを追加する。"""

import os
from typing import Annotated

from pydantic import Field
from step3 import mcp, request_json


@mcp.tool()
def list_documents() -> dict:
    """社内資料検索の対象になっているファイル名の一覧を取得する。"""
    return request_json("GET", os.environ["RAG_URL"] + "/documents")


@mcp.tool()
def get_employee(employee_id: Annotated[str, Field(pattern=r"^E[0-9]{3}$")]) -> dict:
    """社員番号から、所属部署・役職と部門長を確認する。"""
    return request_json("GET", os.environ["EMPLOYEE_URL"] + "/employees/" + employee_id)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
