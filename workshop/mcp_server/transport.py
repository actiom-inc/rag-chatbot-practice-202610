"""コンテナ内の待ち受けと、MCPクライアントに許可する接続先を区別する。"""

from mcp.server.transport_security import TransportSecuritySettings

LOCAL_ONLY = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=["localhost:8001", "127.0.0.1:8001"],
    allowed_origins=["http://localhost:8001", "http://127.0.0.1:8001"],
)
