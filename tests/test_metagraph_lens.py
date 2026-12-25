import json, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from metagraph_lens import analyze, cosine, gini, load_snapshot

SAMPLE = pathlib.Path(__file__).parent.parent / "examples" / "sample_snapshot.json"

class TestLens(unittest.TestCase):
    def setUp(self):
        self.r = analyze(load_snapshot(str(SAMPLE)))
    def test_counts(self):
        self.assertEqual((self.r["neurons"], self.r["active"], self.r["validators"]), (8, 7, 3))
    def test_copy_pair_detected(self):
        pairs = {(p["a"], p["b"]) for p in self.r["weight_copy_pairs"]}
        self.assertIn(("0", "1"), pairs); self.assertNotIn(("0", "2"), pairs)
    def test_anomalies(self):
        text = " ".join(self.r["anomalies"])
        self.assertIn("uid 7", text); self.assertIn("uid 5", text); self.assertIn("uid 2", text)
    def test_gini_bounds(self):
        self.assertEqual(gini([1, 1, 1]), 0.0); self.assertGreater(gini([0, 0, 10]), 0.5)
    def test_cosine(self):
        self.assertAlmostEqual(cosine({"a": 1}, {"a": 1}), 1.0)
        self.assertEqual(cosine({"a": 1}, {"b": 1}), 0.0)
    def test_duplicate_uid_rejected(self):
        p = pathlib.Path("/tmp/dup_snapshot.json")
        p.write_text(json.dumps({"neurons": [{"uid": 1}, {"uid": 1}]}))
        with self.assertRaises(ValueError):
            load_snapshot(str(p))

if __name__ == "__main__":
    unittest.main()
