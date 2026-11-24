"""実API・モデルダウンロードなしでChromaの登録/検索を確認する。"""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load_rag_checkpoint(name: str = "step4"):
    file_path = ROOT / "checkpoints" / name / "rag.py"
    spec = importlib.util.spec_from_file_location(f"rag_checkpoint_{name}", file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_embed(texts):
    # テスト対象はDBの永続化・メタデータ・類似検索の接続。
    # Embeddingの品質テストではないので固定ベクトルを使う。
    return [[1.0, 0.0, 0.0] for _ in texts]


class RagDatabaseTests(unittest.TestCase):
    def test_chroma_index_search_and_persistence(self):
        rag = load_rag_checkpoint()
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "chroma"
            with (
                patch.object(rag.settings, "CHROMA_PATH", db_path),
                patch.object(rag, "embed_passages", fake_embed),
                patch.object(rag, "embed_queries", fake_embed),
            ):
                text = "一般社員の国内宿泊費は12,000円です。上限超過は部門長の承認が必要です。"
                count = rag.index_document("travel.txt", text)
                self.assertGreaterEqual(count, 1)
                self.assertEqual(rag.document_count(), count)

                # 同じ資料を登録しても重複を増やさない。
                rag.index_document("travel.txt", text)
                self.assertEqual(rag.document_count(), count)

                matches = rag.search_documents("宿泊費の上限は？")
                self.assertTrue(matches)
                self.assertEqual(matches[0]["source"], "travel.txt")
                self.assertIn("12,000円", matches[0]["text"])
                self.assertIsInstance(matches[0]["chunk"], int)

                # PersistentClientを再度開いても登録結果が残る。
                self.assertEqual(rag.get_collection().count(), count)

    def test_strict_prompt_mentions_sources_and_unknowns(self):
        rag = load_rag_checkpoint()
        result = rag.build_rag_system_prompt([
            {"text": "上限は12,000円です。", "source": "travel.txt", "chunk": 1}
        ])
        self.assertIn("travel.txt", result)
        self.assertIn("資料からは確認できません", result)
        self.assertIn("12,000円", result)


class ChallengeBTests(unittest.TestCase):
    def test_list_delete_and_replace_documents(self):
        rag = load_rag_checkpoint("challenge_b")
        with tempfile.TemporaryDirectory() as directory:
            with (
                patch.object(rag.settings, "CHROMA_PATH", Path(directory) / "chroma"),
                patch.object(rag, "embed_passages", fake_embed),
                patch.object(rag, "embed_queries", fake_embed),
            ):
                rag.index_document("training.txt", "締切日は2026年11月30日です。" * 30)
                rag.index_document("travel.txt", "宿泊費の上限は12,000円です。")
                listed = {item["source"]: item["chunks"] for item in rag.list_documents()}
                self.assertEqual(set(listed), {"training.txt", "travel.txt"})
                self.assertGreater(listed["training.txt"], 1)

                # 同名ファイルを短い内容で再登録すると、古いチャンクは残らない。
                rag.index_document("training.txt", "締切日は2026年12月5日です。")
                listed = {item["source"]: item["chunks"] for item in rag.list_documents()}
                self.assertEqual(listed["training.txt"], 1)
                texts = [m["text"] for m in rag.search_documents("締切日", top_k=8)]
                self.assertFalse(any("11月30日" in text for text in texts))
                self.assertTrue(any("12月5日" in text for text in texts))

                self.assertEqual(rag.delete_document("travel.txt"), 1)
                self.assertEqual([item["source"] for item in rag.list_documents()], ["training.txt"])
                self.assertEqual(rag.delete_document("missing.txt"), 0)


class ChallengeCTests(unittest.TestCase):
    def test_eval_set_and_judges(self):
        rag = load_rag_checkpoint("challenge_c")
        eval_set = rag.load_eval_set(ROOT / "samples" / "challenge" / "eval_questions.csv")
        self.assertGreaterEqual(len(eval_set), 5)
        sample_names = {path.name for path in (ROOT / "samples").glob("0*.txt")}
        for item in eval_set:
            self.assertTrue(item["question"])
            self.assertTrue(item["expected_keywords"])
            if item["expected_source"]:
                self.assertIn(item["expected_source"], sample_names)

        # 「;」はすべて必要、「|」はどれか1つ。表記ゆれ（カンマ・全角）は無視する。
        self.assertTrue(rag.judge_answer("上限は12000円で、部門長の承認が必要です。", "12,000円;承認"))
        self.assertFalse(rag.judge_answer("上限は12,000円です。", "12,000円;承認"))
        self.assertTrue(rag.judge_answer("受付は９時から18時までです。", "9:00|9時;18:00|18時"))

        matches = [{"source": "a.txt"}, {"source": "b.txt"}]
        self.assertTrue(rag.judge_retrieval(matches, "b.txt"))
        self.assertFalse(rag.judge_retrieval(matches, "c.txt"))
        self.assertIsNone(rag.judge_retrieval(matches, ""))


if __name__ == "__main__":
    unittest.main()
