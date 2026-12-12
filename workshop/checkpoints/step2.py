"""STEP 2 完成版。ホストへの公開先はComposeでループバックに限定。"""

from mcp.server.fastmcp import FastMCP
from transport import LOCAL_ONLY

mcp = FastMCP(
    "internal-rag",
    host="0.0.0.0",
    port=8001,
    stateless_http=True,
    transport_security=LOCAL_ONLY,
)


@mcp.tool()
def get_server_info() -> dict:
    """接続確認用に研修サーバーの名前とバージョンを返す。"""
    return {"name": "internal-rag", "version": "1.0.0"}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
