import argparse
import importlib.util
import os
import sys
from pathlib import Path
from typing import Any

from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from tools import LookupErrorParams, SearchClient, lookup_error, tools


MAX_ITERATIONS = 5
DEFAULT_MODEL = "anthropic/claude-haiku-5.5"


def load_image_data_url(image_path: Path) -> str:
    helper_path = Path(__file__).resolve().with_name("img-debug.py")
    spec = importlib.util.spec_from_file_location("lab8_img_debug", helper_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load image helper at {helper_path}.")

    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    image_base64 = helper.process_image(str(image_path))
    return f"data:image/jpeg;base64,{image_base64}"


def build_messages(
    system_prompt: str,
    image_data_url: str,
    user_prompt: str,
) -> list[dict[str, Any]]:
    text = user_prompt.strip() or "Please analyze the attached screenshot."
    return [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": text},
                {
                    "type": "image_url",
                    "image_url": {"url": image_data_url},
                },
            ],
        },
    ]


def run_conversation(
    client: OpenAI,
    tavily_client: SearchClient,
    system_prompt: str,
    image_data_url: str,
    user_prompt: str,
    model: str,
) -> str: 
    messages = build_messages(system_prompt, image_data_url, user_prompt)

    for _ in range(MAX_ITERATIONS):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
        assistant_message = response.choices[0].message
        if not assistant_message.tool_calls:
            return assistant_message.content or ""

        messages.append(assistant_message.model_dump(exclude_none=True))
        for tool_call in assistant_message.tool_calls:
            if tool_call.function.name != "lookup_error":
                result = f"Error: Unknown tool '{tool_call.function.name}'."
            else:
                try:
                    params = LookupErrorParams.model_validate_json(
                        tool_call.function.arguments
                    )
                except ValidationError as error:
                    result = f"Error: Invalid lookup_error arguments: {error}"
                else:
                    print("[Tool Call] lookup_error", file=sys.stderr)
                    result = lookup_error(params.query, tavily_client)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                }
            )

    raise RuntimeError(
        f"The model did not return a final answer after {MAX_ITERATIONS} tool-call rounds."
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analyze a screenshot for technical errors using vision and web search."
    )
    parser.add_argument("image", type=Path, help="Path to the screenshot to analyze.")
    parser.add_argument(
        "--prompt",
        default="",
        help="Optional context or question about the screenshot.",
    )
    args = parser.parse_args()

    image_path = args.image.expanduser()
    if not image_path.is_file():
        parser.error(f"Screenshot not found: {image_path}")

    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().with_name(".env"))
    openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
    tavily_api_key = os.getenv("TAVILY_API_KEY")
    if not openrouter_api_key or not tavily_api_key:
        print(
            "Error: Set OPENROUTER_API_KEY and TAVILY_API_KEY in Lab8/.env.",
            file=sys.stderr,
        )
        return 1

    try:
        tavily_module = importlib.import_module("tavily")
        TavilyClient = tavily_module.TavilyClient

        image_data_url = load_image_data_url(image_path)
        system_prompt = Path(__file__).with_name("SYSTEM_PROMPT.md").read_text(
            encoding="utf-8"
        )
        client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=openrouter_api_key,
        )
        tavily_client = TavilyClient(api_key=tavily_api_key)
        answer = run_conversation(
            client=client,
            tavily_client=tavily_client,
            system_prompt=system_prompt,
            image_data_url=image_data_url,
            user_prompt=args.prompt,
            model=os.getenv("OPENROUTER_MODEL", DEFAULT_MODEL),
        )
    except (ImportError, OSError, OpenAIError, RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(answer)
    return 0 


if __name__ == "__main__":
    raise SystemExit(main())
