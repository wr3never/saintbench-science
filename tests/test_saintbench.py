import json
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import saintbench as sb

class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.data,self.digest=sb.read_dataset()
        self.item=self.data["items"][0]

    def test_balanced_pilot(self):
        self.assertEqual(len(self.data["items"]),24)
        self.assertEqual(set(Counter(i["category"] for i in self.data["items"]).values()),{6})
        self.assertEqual(Counter(i["gold"]["answer"] for i in self.data["items"]),dict.fromkeys("ABCD",6))
        self.assertEqual(sum(i["gold"]["insufficient"] for i in self.data["items"]),9)

    def test_prompt_does_not_include_gold_metadata(self):
        p=sb.prompt(self.item)
        self.assertNotIn("gold",p)
        self.assertNotIn(self.item["gold"]["explanation"],p)
        self.assertNotIn("source:",p)
        self.assertIn("Evidence cards",p)

    def test_oracle(self):
        run=sb.run(self.data,self.digest,"oracle",None,0,42)
        self.assertTrue(run["fixture"])
        self.assertEqual(run["summary"]["accuracy_all"],1)
        self.assertEqual(run["summary"]["grounded_accuracy_all"],1)
        self.assertEqual(run["summary"]["brier_valid"],0)

    def test_seeded_baseline(self):
        run=sb.run(self.data,self.digest,"random",None,0,42)
        self.assertEqual(run["summary"]["accuracy_all"],.25)
        self.assertEqual(run["summary"]["grounded_accuracy_all"],0)

    def test_false_citation_and_brier(self):
        ans={"answer":self.item["gold"]["answer"],"citations":["E999"],"confidence":.8}
        score=sb.score(self.item,ans)
        self.assertTrue(score["answer_correct"])
        self.assertFalse(score["grounded_correct"])
        self.assertEqual(score["unknown_citations"],["E999"])
        self.assertAlmostEqual(score["brier"],.04)

    def test_partial_citations(self):
        score=sb.score(self.item,{"answer":self.item["gold"]["answer"],"citations":self.item["gold"]["evidence"][:1],"confidence":.5})
        self.assertEqual(score["citation_precision"],1)
        self.assertLess(score["citation_recall"],1)

    def test_errors_in_denominator(self):
        run=sb.run(self.data,self.digest,"oracle",None,2,42)
        run["items"][0]["status"]="error"
        m=sb.summarize(run["items"])
        self.assertEqual(m["accuracy_all"],.5)
        self.assertEqual(m["valid"],1)
        self.assertEqual(m["format_or_request_failures"],1)

    def test_provider_mock_integration(self):
        raw=json.dumps({"answer":self.item["gold"]["answer"],"citations":self.item["gold"]["evidence"],"confidence":.9})
        response={"model":"mock-model","usage":{"input_tokens":120,"output_tokens":30},"output":[{"type":"message","content":[{"type":"output_text","text":raw}]}]}
        with patch.dict("os.environ",{"XAI_API_KEY":"test-key"}),patch.object(sb,"xai_request",return_value=response) as req:
            result=sb.run(self.data,self.digest,"xai","mock-model",1,42)
            self.assertEqual(result["summary"]["grounded_accuracy_all"],1)
            self.assertEqual(result["items"][0]["provider_model"],"mock-model")
            args=req.call_args.args
            self.assertEqual(args[0],"/responses")
            self.assertNotIn("expected",args[2])
            self.assertEqual(args[2]["model"],"mock-model")
            self.assertNotIn("test-key",json.dumps(result))

    def test_parse_schema(self):
        self.assertEqual(sb.parse('{"answer":"A","citations":["E1"],"confidence":0.8}')["answer"], "A")
        bad=[
            '{"answer":"Z","citations":[],"confidence":0.1}',
            '{"answer":"A","citations":["E1","E1"],"confidence":0.2}',
            '{"answer":"A","citations":[],"confidence":true}',
            '{"answer":"A","citations":[],"confidence":NaN}',
            '{"answer":"A","answer":"B","citations":[],"confidence":0.3}',
            '{"answer":"A","citations":[],"confidence":1.1}',
            '{"answer":"A","citations":[],"confidence":0.5,"extra":1}',
            "not json",
        ]
        for sample in bad:
            with self.subTest(sample=sample),self.assertRaises(ValueError):
                sb.parse(sample)

    def test_provider_failure(self):
        with patch.dict("os.environ",{"XAI_API_KEY":"test-key"}),patch.object(sb,"xai_request",side_effect=RuntimeError("xAI request rejected (HTTP 429)")):
            result=sb.run(self.data,self.digest,"xai","mock-model",1,42)
        self.assertEqual(result["summary"]["accuracy_all"],0)
        self.assertEqual(result["summary"]["valid"],0)
        self.assertIsNone(result["summary"]["brier_valid"])

if __name__ == "__main__":
    unittest.main()
