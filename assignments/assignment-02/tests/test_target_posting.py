import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from click.testing import CliRunner
from pydantic import ValidationError

from src.cli import cli
from src.schemas.posting import JobPosting
from src.schemas.target import (
    ResearchFinding,
    ResearchSource,
    TargetResearchReport,
)
from src.utils import llm_client
from src.utils.llm_client import MAX_RETRIES, UsageMetrics
from src.workflows import target_posting


_SEARCH_RECORD = {
    "query": "Example Corp recent news",
    "title": "Example Corp announces expansion",
    "url": "https://example.com/news",
    "content": "Example Corp announced an expansion in its annual update.",
    "published_date": "2026-12-01",
}


class _FakeClient:
    def __init__(self) -> None:
        tool_call = SimpleNamespace(
            id="search-1",
            function=SimpleNamespace(
                name="web_search",
                arguments=json.dumps({"query": _SEARCH_RECORD["query"]}),
            ),
        )
        self.responses = [
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content=None,
                            tool_calls=[tool_call],
                        )
                    )
                ]
            ),
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content="The search phase is complete.",
                            tool_calls=None,
                        )
                    )
                ]
            ),
        ]
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create)
        )
        self.requests: list[dict[str, object]] = []

    def create(self, **kwargs: object) -> object:
        self.requests.append(kwargs)
        return self.responses.pop(0)


def _record_search_result(
    _client: object,
    query: str,
    search_records: list[dict[str, str]],
) -> str:
    search_records.append({**_SEARCH_RECORD, "query": query})
    return json.dumps({"results": search_records})


def _complete_report() -> TargetResearchReport:
    url = _SEARCH_RECORD["url"]
    return TargetResearchReport(
        status="complete",
        findings=[
            ResearchFinding(
                topic="Recent news",
                summary="The company announced an expansion.",
                sources=[
                    ResearchSource(
                        url=url,
                        publisher="Example Corp",
                        source_type="Official company source",
                        published_date="2026-12-01",
                    )
                ],
                uncertainty="Based on one company source.",
            )
        ],
        source_urls=[url],
    )


class TargetResearchSynthesisTests(unittest.TestCase):
    def setUp(self) -> None:
        self.posting = JobPosting(
            job_title="Developer",
            company="Example Corp",
        )

    def test_search_results_use_bounded_structured_synthesis(self) -> None:
        client = _FakeClient()
        structured_report = _complete_report()
        with (
            patch.object(
                target_posting,
                "create_openrouter_client",
                return_value=client,
            ),
            patch.object(
                target_posting,
                "log_usage_metrics",
                return_value=UsageMetrics(
                    10,
                    5,
                    15,
                    0.001,
                    "openrouter",
                ),
            ),
            patch.object(
                target_posting,
                "_search_web",
                side_effect=_record_search_result,
            ),
            patch.object(
                target_posting,
                "call_structured",
                return_value=structured_report,
            ) as structured_call,
        ):
            result = target_posting._research(
                self.posting,
                "test-model",
                object(),
            )

        self.assertEqual(result.status, "complete")
        self.assertEqual(result.source_urls, [_SEARCH_RECORD["url"]])
        self.assertEqual(len(result.findings), 1)
        self.assertEqual(len(client.requests), 2)
        self.assertIs(
            structured_call.call_args.kwargs["response_model"],
            TargetResearchReport,
        )
        synthesis_input = json.loads(
            structured_call.call_args.kwargs["messages"][1]["content"]
        )
        self.assertEqual(
            synthesis_input["search_results"][0]["url"],
            _SEARCH_RECORD["url"],
        )
        self.assertLessEqual(
            target_posting._RESEARCH_AGENT_MAX_TURNS
            + MAX_RETRIES
            + 1,
            target_posting.MAX_MODEL_TURNS,
        )

    def test_validation_failure_logs_details_and_keeps_real_sources(self) -> None:
        client = _FakeClient()
        try:
            TargetResearchReport.model_validate({"findings": []})
        except ValidationError as error:
            validation_error = error
        else:
            self.fail("Expected validation to require a research status.")

        with (
            patch.object(
                target_posting,
                "create_openrouter_client",
                return_value=client,
            ),
            patch.object(
                target_posting,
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
                target_posting,
                "_search_web",
                side_effect=_record_search_result,
            ),
            patch.object(
                target_posting,
                "call_structured",
                side_effect=validation_error,
            ),
            patch.object(target_posting._LOGGER, "debug") as debug_log,
        ):
            result = target_posting._research(
                self.posting,
                "test-model",
                object(),
            )

        self.assertEqual(result.status, "partial")
        self.assertEqual(result.source_urls, [_SEARCH_RECORD["url"]])
        self.assertTrue(result.findings)
        self.assertTrue(
            any(
                call.args[0] == "research_synthesis_validation_error=%s"
                and call.args[1] == str(validation_error)
                for call in debug_log.call_args_list
            )
        )

    def test_structured_retries_log_exact_validation_details_when_enabled(
        self,
    ) -> None:
        try:
            TargetResearchReport.model_validate({"findings": []})
        except ValidationError as error:
            validation_error = error
        else:
            self.fail("Expected validation to require a research status.")

        class _FailingParser:
            def parse(self, **_kwargs: object) -> object:
                raise validation_error

        client = SimpleNamespace(
            beta=SimpleNamespace(
                chat=SimpleNamespace(
                    completions=_FailingParser(),
                )
            )
        )
        with (
            patch.object(
                llm_client,
                "create_openrouter_client",
                return_value=client,
            ),
            patch.object(llm_client.time, "sleep"),
            patch.object(llm_client._LOGGER, "debug") as debug_log,
        ):
            with self.assertRaises(ValidationError):
                llm_client.call_structured(
                    messages=[],
                    response_model=TargetResearchReport,
                    model="test-model",
                    log_validation_errors=True,
                )

        validation_logs = [
            call
            for call in debug_log.call_args_list
            if call.args[0] == "llm_validation_error=%s"
        ]
        self.assertEqual(len(validation_logs), MAX_RETRIES + 1)
        self.assertTrue(
            all(call.args[1] == str(validation_error) for call in validation_logs)
        )

    def test_target_command_prints_generated_filenames(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            posting_pdf = Path(temporary) / "indeed9.pdf"
            posting_pdf.write_bytes(b"")
            with patch(
                "src.cli.target_posting",
                return_value=(
                    JobPosting(job_title="Developer"),
                    TargetResearchReport(status="partial"),
                ),
            ):
                result = CliRunner().invoke(
                    cli,
                    ["target", str(posting_pdf), "--model", "test-model"],
                )

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Posting JSON: data/targets/indeed9.json", result.output)
        self.assertIn(
            "Research JSON: data/targets/indeed9.research.json",
            result.output,
        )


if __name__ == "__main__":
    unittest.main()
