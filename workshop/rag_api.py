"""前回の検索機能を使う、研修専用の読み取りAPI。"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from practice import rag

SAMPLES = Path(__file__).resolve().parents[1] / "samples"
SOURCES = (
    "01_ai_training.txt",
    "02_remote_work.txt",
    "03_helpdesk.txt",
    "04_travel_policy.txt",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    for name in SOURCES:
        rag.index_document(name, (SAMPLES / name).read_text(encoding="utf-8"))
    yield


app = FastAPI(title="社内資料検索（研修用）", lifespan=lifespan)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "rag"]
)


class SearchRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    query: str = Field(
        min_length=1, max_length=500, examples=["大阪出張の宿泊費の上限は？"]
    )
    top_k: int = Field(default=3, ge=1, le=8, strict=True)


class Match(BaseModel):
    source: str
    text: str
    chunk: int


@app.get("/health")
def health():
    return {"status": "ok", "documents": len(SOURCES), "chunks": rag.document_count()}


@app.get("/documents")
def documents():
    return {"sources": SOURCES}


@app.post("/search")
def search(request: SearchRequest) -> dict[str, list[Match]]:
    """質問に近い資料の本文・出典ファイル名・チャンク番号を返す。"""
    return {
        "results": [
            Match(**row) for row in rag.search_documents(request.query, request.top_k)
        ]
    }


if __name__ == "__main__":
    # 事前準備だけネット接続を使う。回答生成のAPIキーは不要。
    from practice.embeddings import embed_queries

    print("Embeddingモデル準備完了", len(embed_queries(["宿泊費"])[0]), "次元")
