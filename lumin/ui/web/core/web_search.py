
from ddgs import DDGS


def search_web(query: str) -> str:
    """Retrieve web results for Ollama prompt augmentation."""

    try:
        results = DDGS().text(query, max_results=5)

        if not results:
            return "No web search results found.\n\n"

        output = ["Web Search Results:"]

        for result in results:
            output.append(
                f"\nTitle: {result.get('title', '')}"
                f"\nURL: {result.get('href', '')}"
                f"\nSummary: {result.get('body', '')}\n"
            )

        return "\n".join(output) + "\n"

    except Exception as e:
        return f"Web search unavailable: {e}\n\n"