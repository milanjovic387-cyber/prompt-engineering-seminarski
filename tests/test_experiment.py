import json
import unittest
from collections import Counter
from run_experiment import LABELS, load_data, load_prompt, parse_label, evaluate, summarize

class TestExperiment(unittest.TestCase):
    def test_dataset(self):
        rows = load_data()
        self.assertEqual(len(rows), 30)
        self.assertEqual(Counter(r["kategorija"] for r in rows), dict.fromkeys(LABELS, 5))
        self.assertEqual(len({r["poruka"] for r in rows}), 30)

    def test_valid_output(self):
        for label in LABELS:
            self.assertEqual(parse_label(json.dumps({"kategorija": label})), label)

    def test_invalid_output(self):
        for raw in ("PONUDA", '{"kategorija":"X"}', '{"kategorija":"SPAM","x":1}',
                    '[]','{"kategorija": ["SPAM"]}', '{"kategorija":"RACUN","kategorija":"SPAM"}',
                    '```json\n{"kategorija":"SPAM"}\n```', ""):
            self.assertIsNone(parse_label(raw))

    def test_prompt_examples_do_not_duplicate_test_messages(self):
        for row in load_data():
            self.assertNotIn(row["poruka"], load_prompt("few_shot"))

    def test_evaluation_and_metrics(self):
        # Kontrolisani testni odgovor NE predstavlja LLM niti rezultat istraživanja.
        gold = {r["poruka"]: r["kategorija"] for r in load_data()}
        results = evaluate(load_data(), lambda _p, msg: json.dumps({"kategorija": gold[msg]}), show=False)
        summary = summarize(results)
        self.assertEqual(len(results), 60)
        self.assertTrue(summary["kompletno"])
        self.assertEqual(summary["promjena_pp"], 0)
        for variant in summary["varijante"].values():
            self.assertEqual(variant["tacnost_pct"], 100)

    def test_first_api_error(self):
        def fail(*_args):
            raise TimeoutError
        results = evaluate(load_data(), fail, show=False)
        summary = summarize(results)
        self.assertEqual(len(results), 1)
        self.assertFalse(summary["kompletno"])
        self.assertIsNone(summary["promjena_pp"])

    def test_invalid_counts_as_incorrect(self):
        results = evaluate(load_data()[:1], lambda *_: "nije JSON", show=False)
        self.assertTrue(all(r["validan_json"] == 0 and r["tacno"] == 0 for r in results))

if __name__ == '__main__':
    unittest.main()
