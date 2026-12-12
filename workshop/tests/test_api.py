"""実モデルや外部サービスを必要としない API の回帰テスト。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from practice import rag
from workshop import employee_api, rag_api


def embed(texts):
    return [[1.0, 0.0] if "宿泊" in text else [0.0, 1.0] for text in texts]


class WorkshopTests(unittest.TestCase):
    def test_seed_and_search(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(rag.settings, "CHROMA_PATH", Path(tmp) / "db"),
            patch.object(rag, "embed_passages", embed),
            patch.object(rag, "embed_queries", embed),
        ):
            for _ in range(2):
                with TestClient(rag_api.app, base_url="http://rag:8000") as client:
                    health = client.get("/health").json()
                    self.assertEqual(health["documents"], 4)
                    self.assertEqual(health["chunks"], 9)
                    sources = client.get("/documents").json()["sources"]
                    self.assertEqual(set(sources), set(rag_api.SOURCES))
                    metadatas = rag.get_collection().get()["metadatas"]
                    self.assertEqual({row["source"] for row in metadatas}, set(sources))
                    response = client.post("/search", json={"query": " 宿泊 "})
                    self.assertEqual(response.status_code, 200)
                    rows = response.json()["results"]
                    self.assertEqual(len(rows), 3)
                    self.assertEqual(rows[0]["source"], "04_travel_policy.txt")
                    self.assertEqual(set(rows[0]), {"source", "text", "chunk"})
                    self.assertIn("12,000円", rows[0]["text"])
                    single = client.post("/search", json={"query": "宿泊", "top_k": 1})
                    self.assertEqual(len(single.json()["results"]), 1)

    def test_invalid_input_rejected_before_search(self):
        with patch.object(rag, "search_documents") as search:
            client = TestClient(rag_api.app, base_url="http://localhost:8000")
            for data in [
                {"query": "  "},
                {"query": "あ" * 501},
                {"query": "規程", "top_k": 0},
                {"query": "規程", "top_k": 9},
                {"query": "規程", "top_k": True},
            ]:
                with self.subTest(data=data):
                    self.assertEqual(client.post("/search", json=data).status_code, 422)
            self.assertEqual(
                client.get("/health", headers={"host": "other.invalid"}).status_code,
                400,
            )
            search.assert_not_called()

    def test_employee(self):
        with TestClient(employee_api.app) as client:
            employee = client.get("/employees/E001").json()
            self.assertEqual(employee["department_head"], "佐藤 花子")
            self.assertEqual(client.get("/employees/E999").status_code, 404)
