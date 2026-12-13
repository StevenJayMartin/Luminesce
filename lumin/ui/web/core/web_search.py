import requests


def search_web(query: str) -> str:
    """
    Placeholder web search.

    Returns text that can be injected into
    the LLM prompt.
    """

    try:
        return f"""
Web Search Results:

User searched for:
{query}

(No real search engine connected yet.)
"""
    except Exception as e:
        return f"Web search error: {e}"
    