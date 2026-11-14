import json
from typing import Any, Protocol

from openai import pydantic_function_tool
from pydantic import BaseModel, ConfigDict, Field


class LookupErrorParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        description="The search query to use based on the screenshot."
    )


class SearchClient(Protocol):
    def search(
        self,
        query: str,
        *,
        search_depth: str,
        max_results: int,
    ) -> dict[str, Any]: ...


tools = [
    pydantic_function_tool(
        LookupErrorParams,
        name="lookup_error",
        description=(
            "Searches the web for technical documentation, coding errors, "
            "and other details to help with debugging the error."
        ),
    )
]


def lookup_error(query: str, client: SearchClient) -> str:
    response = client.search(query, search_depth="basic", max_results=5)
    results = response.get("results")
    if not isinstance(results, list):
        raise ValueError("Tavily returned a response without a results list.")
    if not results:
        return json.dumps({"query": query, "results": []})

    sources: list[dict[str, str]] = []
    for result in results:
        if not isinstance(result, dict):
            raise ValueError("Tavily returned a malformed search result.")
        title = result.get("title")
        url = result.get("url")
        content = result.get("content")
        if not all(isinstance(value, str) for value in (title, url, content)):
            raise ValueError("Tavily returned a search result with missing fields.")
        sources.append(
            {
                "title": title,
                "url": url,
                "content": content[:1500],
            }
        )

    return json.dumps({"query": query, "results": sources}, ensure_ascii=False)
