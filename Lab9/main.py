import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from agents import (
    Agent,
    AgentUpdatedStreamEvent,
    OpenAIChatCompletionsModel,
    RawResponsesStreamEvent,
    RunItemStreamEvent,
    Runner,
    set_default_openai_api,
    set_default_openai_client,
    set_tracing_disabled,
)
from openai import AsyncOpenAI


DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash-1017"


def compact_summary(value: Any, limit: int = 180) -> str:
    if isinstance(value, list):
        text_parts = [
            getattr(item, "text", None)
            for item in value
            if isinstance(getattr(item, "text", None), str)
        ]
        if text_parts:
            rendered = " ".join(text_parts)
        else:
            rendered = json.dumps(
                value,
                ensure_ascii=False,
                separators=(",", ":"),
                default=lambda item: (
                    item.model_dump()
                    if hasattr(item, "model_dump")
                    else str(item)
                ),
            )
    elif hasattr(value, "model_dump"):
        rendered = json.dumps(
            value.model_dump(),
            ensure_ascii=False,
            separators=(",", ":"),
            default=str,
        )
    elif isinstance(value, (dict, tuple)):
        rendered = json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":"),
            default=lambda item: (
                item.model_dump()
                if hasattr(item, "model_dump")
                else str(item)
            ),
        )
    else:
        rendered = str(value)

    rendered = " ".join(rendered.split())
    if len(rendered) > limit:
        return f"{rendered[:limit]}... ({len(rendered)} chars total)"
    return rendered


def log_stream_event(event: Any) -> None:
    if isinstance(event, AgentUpdatedStreamEvent):
        print(f"[Agent] {event.new_agent.name}")
        return

    if isinstance(event, RunItemStreamEvent):
        item = event.item
        name = getattr(item, "tool_name", None)
        if event.name == "tool_called":
            arguments = getattr(item.raw_item, "arguments", None)
            print(f"[Tool Call] {name or 'unknown'}: {compact_summary(arguments, 220)}")
            return
        if event.name == "tool_output":
            output = getattr(item, "output", item.raw_item)
            result = compact_summary(output, 140)
            print(
                f"[Tool Result] {name or 'unknown'}: "
                f"{len(str(output))} chars; {result}"
            )
            return
        if event.name == "message_output_created":
            content = getattr(item.raw_item, "content", item.raw_item)
            print(f"[Agent Message] {compact_summary(content, 240)}")
            return
        print(f"[Agent Trace] {event.name}")
        return

    if isinstance(event, RawResponsesStreamEvent):
        return


async def run_agent(url: str) -> int:
    lab_dir = Path(__file__).resolve().parent

    from dotenv import load_dotenv

    load_dotenv(lab_dir / ".env")

    openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
    tavily_api_key = os.getenv("TAVILY_API_KEY")
    if not openrouter_api_key or not tavily_api_key:
        print(
            "Error: Set OPENROUTER_API_KEY and TAVILY_API_KEY in Lab9/.env.",
            file=sys.stderr,
        )
        return 1

    client = AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=openrouter_api_key,
    )
    set_default_openai_client(client, use_for_tracing=False)
    set_default_openai_api("chat_completions")
    set_tracing_disabled(True)

    from tools import assess_credibility, read_url, save_report, web_search

    system_prompt = (lab_dir / "SYSTEM_PROMPT.md").read_text(encoding="utf-8")
    model = os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL)

    agent = Agent(
        name="Source Credibility Analyzer",
        instructions=system_prompt,
        model=OpenAIChatCompletionsModel(
            model=model,
            openai_client=client,
        ),
        tools=[read_url, web_search, assess_credibility, save_report],
    )

    print("[Agent Trace] Starting source credibility investigation")
    result = Runner.run_streamed(
        agent,
        input=f"Evaluate the credibility of this source: {url}",
        max_turns=15,
    )

    async for event in result.stream_events():
        log_stream_event(event)

    print(f"[Final Output] {compact_summary(result.final_output, 400)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analyze the credibility of an online source."
    )
    parser.add_argument("url", help="Target URL to investigate.")
    args = parser.parse_args()

    if not args.url.strip():
        parser.error("A target URL is required.")

    try:
        return asyncio.run(run_agent(args.url.strip()))
    except Exception as error:
        print(f"Error: Agent execution failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
