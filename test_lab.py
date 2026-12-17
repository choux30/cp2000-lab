"""Run with python3 -m unittest -v. No network calls or API credentials."""
import json
import os
import unittest
from unittest.mock import Mock, patch

from engine import CASES, CARDS, QUESTIONS, claim, explain, load, search
from evaluate import evaluate, score
from service import get_json

try:
    import httpx
    from fastapi.testclient import TestClient
    import main
    import planner
    import service
except ModuleNotFoundError as exc:
    if exc.name not in ("fastapi", "httpx"):
        raise
    TestClient = None


def answer(*ids):
    return dict(action="answer", ids=list(ids), query="")


class Local(unittest.TestCase):
    def test_cases_and_key_agree(self):
        expected = load("expected.json")
        self.assertEqual(set(expected), set(CASES))
        for key, value in expected.items():
            self.assertLessEqual(set(value["ids"]), set(CARDS))
            with self.subTest(case=key):
                self.assertTrue(score(explain(key), value)["exact"])

    def test_followups_for_every_eligible_case(self):
        targets = load("followup_expected.json")
        self.assertEqual(set(targets), set(QUESTIONS))
        for key, case in CASES.items():
            if case["notice"] != "CP2000" or case["task"] != "explain":
                continue
            for follow, target in targets.items():
                with self.subTest(case=key, followup=follow):
                    self.assertEqual(explain(key, followup=follow)["claims"], [claim(target)])

    def test_original_day_one(self):
        case = CASES["S01"]["amounts"]
        self.assertEqual(case["payer"] - case["reported"], 200)
        self.assertEqual(explain("S01")["claims"], [claim("match"), claim("proposal")])

    def test_sources(self):
        for key in CARDS:
            c = claim(key)
            self.assertTrue(c["url"].startswith("https://www.irs.gov/"))
            self.assertTrue(c["section"] and c["title"] and c["text"])

    def test_offline_even_with_key(self):
        with patch.dict(os.environ, OPENAI_API_KEY="ignored"):
            self.assertEqual(explain("S01")["calls"], 0)

    def test_scope_and_missing_facts_before_model(self):
        mock = Mock()
        for key in ("S11", "S12", "S29", "S30"):
            self.assertEqual(explain(key, "agent", planner=mock)["status"], "out_of_scope")
        for key in ("S18", "S28"):
            self.assertEqual(explain(key, "agent", planner=mock)["status"], "abstain")
        mock.assert_not_called()

    def test_second_search(self):
        r = explain("S22")
        self.assertEqual(r["actions"], ["search", "answer"])
        self.assertNotIn("date", [h["id"] for h in r["searches"][0]])
        self.assertIn("date", r["retrieved"])

    def test_model_research(self):
        mock = Mock(side_effect=[dict(action="search", ids=[], query="date deadline"),
                                 answer("date", "dispute")])
        result = explain("S22", "agent", planner=mock)
        self.assertEqual(result["calls"], 2)
        self.assertEqual(result["claims"], [claim("date"), claim("dispute")])

    def test_search_cap(self):
        mock = Mock(return_value=dict(action="search", ids=[], query="date"))
        r = explain("S07", "agent", planner=mock)
        self.assertEqual((r["status"], mock.call_count), ("abstain", 2))

    def test_no_evidence(self):
        self.assertEqual(search("zzzz"), [])
        with patch("engine.rank", return_value=[]):
            self.assertEqual(explain("S01")["status"], "abstain")

    def test_invalid_evidence(self):
        for decision in (answer("fake"), answer("joint"), answer("match", "match"),
                         answer(), answer("match", "no_reply", "proposal", "compare"),
                         {**answer("match"), "url": "forged"}, None,
                         dict(action="answer", ids=[{}], query="")):
            mock = Mock(return_value=decision)
            self.assertEqual(explain("S01", "agent", planner=mock)["status"], "abstain")

    def test_amendment_conditions(self):
        for key, ids in (("S02", ["amend"]), ("S03", ["no_amend"]),
                         ("S02", ["amend", "no_amend"])):
            mock = Mock(return_value=answer(*ids))
            self.assertEqual(explain(key, "agent", planner=mock)["status"], "abstain")

    def test_grader_rejects_incomplete_or_modified_source(self):
        expected = load("expected.json")["S01"]
        r = explain("S01")
        r["claims"][0]["url"] = "https://www.irs.gov/incorrect"
        self.assertFalse(score(r, expected)["exact"])
        r["claims"].pop(0)
        self.assertFalse(score(r, expected)["exact"])

    def test_grader_distinguishes_scope_and_abstention(self):
        self.assertFalse(score(explain("S11"), load("expected.json")["S18"])["exact"])

    def test_practice_separation(self):
        self.assertEqual(len(get_json("/api/catalog")["cases"]), 18)
        for path in ("/api/explain/S19", "/api/explain/S01/unknown", "/expected.json"):
            with self.assertRaises(KeyError):
                get_json(path)

    def test_benchmark(self):
        self.assertEqual(evaluate()["totals"]["exact"], 30)
        self.assertEqual(evaluate("baseline")["totals"]["exact"], 20)
        self.assertEqual(evaluate(split="challenge")["totals"]["cases"], 12)


@unittest.skipUnless(TestClient, "Install requirements.txt for FastAPI and provider tests")
class Integration(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        service.live_answer.cache_clear()
        self.headers = {"Origin": "http://testserver", "X-Lab-Action": "run"}
        patcher = patch.dict(os.environ, OPENAI_API_KEY="mock-key")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_endpoints(self):
        for url in ["/", "/app.js", "/style.css", "/mark.svg", "/health",
                    "/api/catalog", "/api/explain/S03", "/api/explain/S01/bill",
                    "/api/evaluation/challenge", "/openapi.json"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertNotIn("mock-key", self.client.get("/api/catalog").text)

    def test_invalid_requests(self):
        for url in ["/api/explain/NOPE", "/api/explain/S01/custom", "/api/evaluation/no",
                    "/expected.json", "/api/explain/S22"]:
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post("/api/explain/S01", json={}).status_code, 405)
        self.assertEqual(self.client.get("/health", headers={"Host": "invalid"}).status_code, 400)

    def test_live_disabled_and_cross_origin(self):
        with patch.object(main, "LIVE", False):
            self.assertEqual(self.client.post("/api/live/S01", headers=self.headers).status_code, 403)
        with patch.object(main, "LIVE", True):
            self.assertEqual(self.client.post("/api/live/S01").status_code, 403)
            self.assertEqual(self.client.get("/api/live/S01").status_code, 405)

    @patch("planner.httpx.post")
    def test_structured_output_and_cache(self, post):
        part = {"type": "output_text", "text": json.dumps(answer("match", "proposal"))}
        post.return_value.json.return_value = {"status": "completed",
            "output": [{"type": "message", "content": [part]}]}
        with patch.object(main, "LIVE", True):
            a = self.client.post("/api/live/S01", headers=self.headers).json()
            b = self.client.post("/api/live/S01", headers=self.headers).json()
        self.assertEqual(a["claims"], [claim("match"), claim("proposal")])
        self.assertFalse(a["cached"])
        self.assertTrue(b["cached"])
        post.assert_called_once()
        body = post.call_args.kwargs["json"]
        self.assertFalse(body["store"])
        self.assertTrue(body["text"]["format"]["strict"])
        self.assertEqual(set(json.loads(body["input"])), {"facts", "question", "evidence", "turn"})

    @patch("planner.httpx.post")
    def test_errors_do_not_count_as_success_or_cache(self, post):
        post.return_value.json.return_value = {"status": "completed",
            "output": [{"type": "message", "content": [{"type": "refusal"}]}]}
        with patch.object(main, "LIVE", True):
            for _ in range(2):
                self.assertEqual(self.client.post("/api/live/S01", headers=self.headers).status_code, 502)
        self.assertEqual(post.call_count, 2)
        with self.assertRaises(planner.ModelError):
            evaluate("agent", case="S01")

    @patch("planner.httpx.post")
    def test_incomplete_and_timeout(self, post):
        post.return_value.json.return_value = {"status": "incomplete"}
        with self.assertRaises(planner.ModelError):
            explain("S01", "agent")
        post.side_effect = httpx.TimeoutException("secret error")
        with self.assertRaisesRegex(planner.ModelError, "Request failed"):
            explain("S01", "agent")


if __name__ == "__main__":
    unittest.main()
