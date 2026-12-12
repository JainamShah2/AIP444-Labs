import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.schemas.posting import JobPosting
from src.schemas.profile import ProbeMap, ResumeProfile
from src.schemas.target import TargetResearchReport
from src.utils.llm_client import UsageMetrics
from src.workflows import interview


def _tool_call(name: str, arguments: dict[str, str], call_id: str) -> object:
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(
            name=name,
            arguments=json.dumps(arguments),
        ),
    )


class _FakeClient:
    def __init__(self, actions: list[list[tuple[str, dict[str, str]]]]) -> None:
        self.responses: list[object] = []
        for turn, turn_actions in enumerate(actions):
            tool_calls = [
                _tool_call(name, arguments, f"{turn}-{index}")
                for index, (name, arguments) in enumerate(turn_actions)
            ]
            message = SimpleNamespace(content=None, tool_calls=tool_calls)
            self.responses.append(
                SimpleNamespace(
                    choices=[SimpleNamespace(message=message)]
                )
            )
        self.requests: list[dict[str, object]] = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create)
        )

    def create(self, **kwargs: object) -> object:
        self.requests.append(kwargs)
        return self.responses.pop(0)


class InterviewWorkflowTests(unittest.TestCase):
    def _write_context(self, root: Path) -> None:
        targets_dir = root / "data" / "targets"
        targets_dir.mkdir(parents=True)
        (root / "data" / "profile").mkdir(parents=True)
        (root / "data" / "analysis").mkdir(parents=True)
        (targets_dir / "demo.json").write_text(
            JobPosting(
                job_title="Developer",
                company="Example",
            ).model_dump_json(),
            encoding="utf-8",
        )
        (targets_dir / "demo.research.json").write_text(
            TargetResearchReport(
                status="partial",
                message="Some sources are unavailable.",
            ).model_dump_json(),
            encoding="utf-8",
        )
        (root / "data" / "profile" / "resume.json").write_text(
            ResumeProfile(skills=["Python"]).model_dump_json(),
            encoding="utf-8",
        )
        (root / "data" / "analysis" / "probe-map.json").write_text(
            ProbeMap().model_dump_json(),
            encoding="utf-8",
        )

    def test_runs_all_stages_and_flushes_linked_transcript(self) -> None:
        actions = [
            [("ask_question", {"stage": "resume_deep_dive", "text": "Describe your Python work."})],
            [("ask_followup", {"qid": "q001", "text": "What did you own?"})],
            [("advance_stage", {"reason": "Resume examples covered."})],
            [("ask_question", {"stage": "technical", "text": "How do you tune SQL?"})],
            [("advance_stage", {"reason": "Technical topics covered."})],
            [("ask_question", {"stage": "behavioral", "text": "Describe a difficult delivery."})],
            [("end_interview", {"reason": "All stages completed."})],
        ]
        client = _FakeClient(actions)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_context(root)
            with (
                patch.object(
                    interview,
                    "create_openrouter_client",
                    return_value=client,
                ),
                patch.object(
                    interview,
                    "log_usage_metrics",
                    return_value=UsageMetrics(
                        5,
                        5,
                        10,
                        0.002,
                        "openrouter",
                    ),
                ),
                patch.object(
                    interview.click,
                    "prompt",
                    side_effect=["resume answer", "follow-up answer", "technical answer", "behavioral answer"],
                ),
                patch.object(
                    interview,
                    "grade_interview",
                    return_value=object(),
                ) as grade_interview,
                patch.object(
                    interview,
                    "render_interview_report",
                    return_value=Path("report.html"),
                ) as render_report,
                patch.object(interview.click, "echo"),
            ):
                session_dir = interview.run_interview(
                    "demo",
                    project_root=root,
                    model="test-model",
                    debug=True,
                )

            grade_interview.assert_called_once()
            self.assertEqual(
                grade_interview.call_args.kwargs["interview_cost_usd"],
                0.014,
            )
            render_report.assert_called_once()
            transcript_path = session_dir / "transcript.jsonl"
            entries = [
                json.loads(line)
                for line in transcript_path.read_text(encoding="utf-8").splitlines()
            ]
            self.assertTrue(
                all(
                    {"timestamp", "role", "stage", "qid", "text"} <= entry.keys()
                    for entry in entries
                )
            )
            self.assertEqual(
                sum(entry["role"] == "tool_call" for entry in entries),
                7,
            )
            self.assertEqual(
                sum(entry["role"] == "tool_result" for entry in entries),
                7,
            )
            self.assertEqual(
                [
                    entry["stage"]
                    for entry in entries
                    if entry["role"] == "assistant"
                ],
                [
                    "resume_deep_dive",
                    "resume_deep_dive",
                    "technical",
                    "behavioral",
                ],
            )
            followup_answer = next(
                entry
                for entry in entries
                if entry["role"] == "candidate"
                and entry["text"] == "follow-up answer"
            )
            self.assertEqual(followup_answer["qid"], "q001")
            self.assertEqual(len(client.requests), 7)
            self.assertTrue((session_dir / "debug.log").is_file())
            self.assertTrue(
                any(
                    json.loads(entry["text"]).get("event") == "usage_summary"
                    for entry in entries
                    if entry["role"] == "system"
                    and entry["text"].startswith("{")
                )
            )
            self.assertIn(
                '"status": "partial"',
                client.requests[0]["messages"][1]["content"],
            )
            self.assertTrue(
                all(
                    request["tool_choice"] == "required"
                    and len(request["tools"]) == 4
                    for request in client.requests
                )
            )

    def test_three_rejections_force_progress_and_return_tool_errors(self) -> None:
        actions = [
            [("ask_followup", {"qid": "missing", "text": "Invalid follow-up."})]
            for _ in range(3)
        ] + [
            [("ask_question", {"stage": "technical", "text": "Explain a query plan."})],
            [("advance_stage", {"reason": "Technical examples covered."})],
            [("ask_question", {"stage": "behavioral", "text": "Describe teamwork."})],
            [("end_interview", {"reason": "Interview complete."})],
        ]
        client = _FakeClient(actions)

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_context(root)
            with (
                patch.object(
                    interview,
                    "create_openrouter_client",
                    return_value=client,
                ),
                patch.object(
                    interview,
                    "log_usage_metrics",
                    return_value=UsageMetrics(
                        1,
                        1,
                        2,
                        None,
                        "unavailable",
                    ),
                ),
                patch.object(
                    interview.click,
                    "prompt",
                    side_effect=["technical answer", "behavioral answer"],
                ),
                patch.object(
                    interview,
                    "grade_interview",
                    return_value=object(),
                ),
                patch.object(
                    interview,
                    "render_interview_report",
                    return_value=Path("report.html"),
                ),
                patch.object(interview.click, "echo"),
            ):
                session_dir = interview.run_interview(
                    "demo",
                    project_root=root,
                    model="test-model",
                )

            entries = [
                json.loads(line)
                for line in (session_dir / "transcript.jsonl")
                .read_text(encoding="utf-8")
                .splitlines()
            ]
            rejected_results = [
                entry
                for entry in entries
                if entry["role"] == "tool_result"
                and json.loads(entry["text"]).get("ok") is False
            ]
            self.assertEqual(len(rejected_results), 3)
            self.assertTrue(
                any(
                    "Forced stage advance from resume_deep_dive to technical"
                    in entry["text"]
                    for entry in entries
                )
            )
            self.assertEqual(len(client.requests), 7)

    def test_question_and_followup_limits_reject_excess_actions(self) -> None:
        state = interview._InterviewState()
        with tempfile.TemporaryDirectory() as temporary:
            transcript = interview._Transcript(
                Path(temporary) / "transcript.jsonl"
            )
            with (
                patch.object(interview.click, "prompt", return_value="answer"),
                patch.object(interview.click, "echo"),
            ):
                for _ in range(interview.MAX_QUESTIONS_PER_STAGE):
                    interview._dispatch_tool(
                        "ask_question",
                        {
                            "stage": "resume_deep_dive",
                            "text": "Describe an example.",
                        },
                        state,
                        transcript,
                    )
                with self.assertRaises(interview._ToolRejected):
                    interview._dispatch_tool(
                        "ask_question",
                        {
                            "stage": "resume_deep_dive",
                            "text": "One question too many.",
                        },
                        state,
                        transcript,
                    )

                for _ in range(interview.MAX_FOLLOWUPS_PER_QUESTION):
                    interview._dispatch_tool(
                        "ask_followup",
                        {"qid": "q001", "text": "Please elaborate."},
                        state,
                        transcript,
                    )
                with self.assertRaises(interview._ToolRejected):
                    interview._dispatch_tool(
                        "ask_followup",
                        {"qid": "q001", "text": "One follow-up too many."},
                        state,
                        transcript,
                    )

                state.stage_index = 1
                state.main_question_count = interview.MAX_MAIN_QUESTIONS
                with self.assertRaises(interview._ToolRejected):
                    interview._dispatch_tool(
                        "ask_question",
                        {
                            "stage": "technical",
                            "text": "Total question limit reached.",
                        },
                        state,
                        transcript,
                    )
            transcript.close()

    def test_model_turn_limit_stops_the_loop(self) -> None:
        client = _FakeClient([[] for _ in range(3)])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_context(root)
            with (
                patch.object(
                    interview,
                    "create_openrouter_client",
                    return_value=client,
                ),
                patch.object(
                    interview,
                    "log_usage_metrics",
                    return_value=UsageMetrics(
                        1,
                        1,
                        2,
                        None,
                        "unavailable",
                    ),
                ),
                patch.object(interview, "MAX_MODEL_TURNS", 3),
            ):
                session_dir = interview.run_interview(
                    "demo",
                    project_root=root,
                    model="test-model",
                )

            entries = [
                json.loads(line)
                for line in (session_dir / "transcript.jsonl")
                .read_text(encoding="utf-8")
                .splitlines()
            ]
            self.assertEqual(len(client.requests), 3)
            self.assertTrue(
                any(
                    "Interview ended after 3 model turns." in entry["text"]
                    for entry in entries
                )
            )


if __name__ == "__main__":
    unittest.main()
