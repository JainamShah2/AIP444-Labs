import json
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from agents import function_tool
from tavily import TavilyClient

from models import CredibilityEvaluation


@function_tool
def read_url(url: str) -> str:
    """Fetch a web page or article through Jina Reader."""
    reader_url = f"https://r.jina.ai/{url}"
    request = Request(
        reader_url,
        headers={"User-Agent": "AIP444-Lab9-Credibility-Agent/1.0"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            text = response.read().decode("utf-8", errors="replace")
    except HTTPError as error:
        return f"Error: Jina Reader returned HTTP {error.code} for {url}. {error.reason}"
    except URLError as error:
        return f"Error: Network failure while reading {url}: {error.reason}"
    except TimeoutError:
        return f"Error: Timed out while reading {url}."
    except Exception as error:
        return f"Error: Could not read {url}: {error}"

    return text[:10000]


@function_tool
def web_search(query: str) -> str:
    """Search the web with Tavily for supporting, contradicting, or contextual evidence."""
    import os

    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return "Error: TAVILY_API_KEY is not configured."

    try:
        client = TavilyClient(api_key=api_key)
        response = client.search(
            query=query,
            search_depth="basic",
            max_results=5,
            include_answer=False,
        )
    except Exception as error:
        message = str(error)
        lowered = message.lower()
        if "429" in lowered or "rate" in lowered or "limit" in lowered:
            return f"Error: Tavily search rate limit or quota error: {message}"
        return f"Error: Tavily search API failure: {message}"

    results = response.get("results")
    if not isinstance(results, list):
        return "Error: Tavily returned a malformed response without a results list."

    sources: list[dict[str, Any]] = []
    for result in results:
        if not isinstance(result, dict):
            continue
        title = result.get("title")
        url = result.get("url")
        content = result.get("content")
        if all(isinstance(value, str) for value in (title, url, content)):
            sources.append(
                {
                    "title": title,
                    "url": url,
                    "content": content[:1500],
                }
            )

    return json.dumps(
        {"query": query, "results": sources},
        ensure_ascii=False,
    )


@function_tool
def assess_credibility(evaluation: CredibilityEvaluation) -> dict[str, Any]:
    """Record a completed evidence-backed credibility evaluation."""
    return {
        "status": "evaluation_recorded",
        "evaluation": evaluation.model_dump(),
    }


@function_tool
def save_report(filename: str, content: str) -> str:
    """Write the final Markdown credibility report to disk."""
    try:
        output_path = Path(filename).expanduser()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")
        return f"Report saved successfully to {output_path.resolve()}."
    except OSError as error:
        return f"Error: Could not save report to {filename}: {error}"
