import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.agents import grader
from src.reports.html_report import render_interview_report
from src.schemas.posting import JobPosting
from src.schemas.profile import ProbeMap, ResumeProfile
from src.utils.llm_client import UsageMetrics


class GraderReportTests(unittest.TestCase):
    def test_grades_grouped_exchange_verifies_quote_and_writes_report(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            session_dir = root / "data" / "interviews" / "session-1"
            session_dir.mkdir(parents=True)
            transcript_path = session_dir / "transcript.jsonl"
            transcript_entries = [
                {
                    "timestamp": "2025-02-01T10:00:00+00:00",
                    "role": "system",
                    "stage": "resume_deep_dive",
                    "qid": None,
                    "text": "Session started.",
                },
                {
                    "timestamp": "2025-02-01T10:01:00+00:00",
                    "role": "assistant",
                    "stage": "resume_deep_dive",
                    "qid": "q001",
                    "text": "Describe a Python project.",
                },
                {
                    "timestamp": "2025-02-01T10:02:00+00:00",
                    "role": "candidate",
                    "stage": "resume_deep_dive",
                    "qid": "q001",
                    "text": "<script>alert(1)</script> I built a parser.",
                },
                {
                    "timestamp": "2025-02-01T10:03:00+00:00",
                    "role": "assistant",
                    "stage": "resume_deep_dive",
                    "qid": "q001",
                    "text": "What part did you own?",
                },
                {
                    "timestamp": "2025-02-01T10:04:00+00:00",
                    "role": "candidate",
                    "stage": "resume_deep_dive",
                    "qid": "q001",
                    "text": "I implemented the parser.",
                },
            ]
            transcript_path.write_text(
                "\n".join(
                    json.dumps(entry) for entry in transcript_entries
                )
                + "\n",
                encoding="utf-8",
            )
            resume_path = root / "resume.json"
            probe_path = root / "probe-map.json"
            posting_path = root / "target.json"
            resume_path.write_text(
                ResumeProfile(skills=["Python"]).model_dump_json(),
                encoding="utf-8",
            )
            probe_path.write_text(
                ProbeMap().model_dump_json(),
                encoding="utf-8",
            )
            posting_path.write_text(
                JobPosting(
                    job_title="Python Developer",
                    company="Example Inc.",
                ).model_dump_json(),
                encoding="utf-8",
            )

            response_model = grader._response_model(["q001"])
            response = response_model.model_validate(
                {
                    "q001": {
                        "scores": {
                            "specificity": 4,
                            "structure": 3,
                            "technical_accuracy": None,
                            "relevance": 5,
                            "evidence": 4,
                        },
                        "verbatim_quote": "I built a parser.",
                        "improvement_suggestion": "Explain the parsing approach and a verified outcome.",
                    },
                    "top_strength": "Relevant hands-on implementation example.",
                    "top_weakness": "The answer omitted a clear outcome.",
                    "practice_items": [
                        {
                            "title": "Add context",
                            "action": "Rehearse the problem, action, and outcome.",
                        },
                        {
                            "title": "Explain tradeoffs",
                            "action": "Practice describing one design decision.",
                        },
                    ],
                }
            )

            def fake_call_structured(**kwargs: object) -> object:
                callback = kwargs["usage_callback"]
                callback(
                    UsageMetrics(
                        prompt_tokens=100,
                        completion_tokens=40,
                        total_tokens=140,
                        cost_usd=0.001,
                        cost_source="openrouter",
                    )
                )
                prompt = kwargs["messages"][1]["content"]
                self.assertIn("<script>alert(1)</script>", prompt)
                self.assertIn("What part did you own?", prompt)
                return response

            with patch.object(
                grader,
                "call_structured",
                side_effect=fake_call_structured,
            ):
                scorecard = grader.grade_interview(
                    transcript_path=transcript_path,
                    resume_path=resume_path,
                    probe_map_path=probe_path,
                    target_posting_path=posting_path,
                    model="test-model",
                    interview_cost_usd=0.002,
                    interview_cost_source="openrouter",
                )

            self.assertEqual(len(scorecard.exchanges), 1)
            exchange = scorecard.exchanges[0]
            self.assertEqual(exchange.followups, ["What part did you own?"])
            self.assertEqual(len(exchange.answers), 2)
            self.assertTrue(exchange.quote_valid)
            self.assertEqual(scorecard.average_scores.technical_accuracy, None)
            self.assertEqual(scorecard.session_cost_usd, 0.003)
            self.assertEqual(scorecard.session_cost_source, "openrouter")
            saved_scorecard = json.loads(
                (session_dir / "scorecard.json").read_text(encoding="utf-8")
            )
            self.assertTrue(saved_scorecard["exchanges"][0]["quote_valid"])

            report_path = root / "reports" / "interviews" / "session-1.html"
            render_interview_report(scorecard, report_path)
            report = report_path.read_text(encoding="utf-8")
            self.assertIn("Valid", report)
            self.assertIn("Total session cost", report)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", report)
            self.assertNotIn("<script>alert(1)</script>", report)
            self.assertIn("What to practice", report)

    def test_quote_not_present_in_answer_is_marked_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            session_dir = root / "interview-2"
            session_dir.mkdir()
            transcript_path = session_dir / "transcript.jsonl"
            transcript_path.write_text(
                "\n".join(
                    json.dumps(entry)
                    for entry in (
                        {
                            "timestamp": "2025-02-01T10:00:00+00:00",
                            "role": "system",
                            "stage": "resume_deep_dive",
                            "qid": None,
                            "text": "Started.",
                        },
                        {
                            "timestamp": "2025-02-01T10:01:00+00:00",
                            "role": "assistant",
                            "stage": "resume_deep_dive",
                            "qid": "q001",
                            "text": "What did you build?",
                        },
                        {
                            "timestamp": "2025-02-01T10:02:00+00:00",
                            "role": "candidate",
                            "stage": "resume_deep_dive",
                            "qid": "q001",
                            "text": "I built a parser.",
                        },
                    )
                )
                + "\n",
                encoding="utf-8",
            )
            resume_path = root / "resume.json"
            probe_path = root / "probe-map.json"
            posting_path = root / "target.json"
            resume_path.write_text(ResumeProfile().model_dump_json(), encoding="utf-8")
            probe_path.write_text(ProbeMap().model_dump_json(), encoding="utf-8")
            posting_path.write_text(JobPosting().model_dump_json(), encoding="utf-8")
            response_model = grader._response_model(["q001"])
            response = response_model.model_validate(
                {
                    "q001": {
                        "scores": {
                            "specificity": 1,
                            "structure": 1,
                            "technical_accuracy": None,
                            "relevance": 1,
                            "evidence": 1,
                        },
                        "verbatim_quote": "I led a team of 20.",
                        "improvement_suggestion": "Use a quote grounded in the answer.",
                    },
                    "top_strength": "The candidate answered.",
                    "top_weakness": "The answer needs detail.",
                    "practice_items": [
                        {"title": "Practice", "action": "Add relevant detail."},
                        {"title": "Structure", "action": "Use a clear sequence."},
                    ],
                }
            )
            with patch.object(grader, "call_structured", return_value=response):
                scorecard = grader.grade_interview(
                    transcript_path=transcript_path,
                    resume_path=resume_path,
                    probe_map_path=probe_path,
                    target_posting_path=posting_path,
                    model="test-model",
                    interview_cost_usd=None,
                    interview_cost_source="unavailable",
                )
            self.assertFalse(scorecard.exchanges[0].quote_valid)
            self.assertIsNone(scorecard.session_cost_usd)
            self.assertEqual(scorecard.session_cost_source, "unavailable")


if __name__ == "__main__":
    unittest.main()
