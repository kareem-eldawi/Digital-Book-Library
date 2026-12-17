"""AI book recommendations, personalised from the reader's library."""

import json
import os

import anthropic
import requests
from dotenv import load_dotenv

from catalogue import search_books

load_dotenv()  # reads ANTHROPIC_API_KEY from the .env file, so the key never appears in the code

MODEL = "claude-haiku-5-5"  # Anthropic's fastest, cheapest model: plenty for book suggestions

# The "system prompt" sets the rules for every request. Asking for JSON with fixed keys
# means the reply can be read by code, not just by a person.
SYSTEM_PROMPT = """You are a book recommendation assistant inside a personal reading library app.
Recommend real, published books only, and never a book the reader already has in their library.
Reply with JSON only: a list of objects, each with the keys "title", "author" and "reason".
"reason" is one sentence, addressed to the reader, explaining why the book suits them.
Do not write anything before or after the JSON."""


class RecommendationError(Exception):
    """Raised when recommendations can't be produced. The message is safe to show the user."""


def describe_library(library):
    """Summarise the reader's library as text the AI can use to personalise its suggestions."""
    lines = []
    for book in library.books:
        line = f"- {book.title} by {book.author} ({book.status})"
        if book.rating is not None:
            line += f", rated {book.rating:g}/5"
        if book.review:
            line += f', my review: "{book.review}"'
        lines.append(line)
    if not lines:
        return "(My library is empty.)"
    return "\n".join(lines)


def build_prompt(library, request, count):
    """The message sent to the AI: the reader's library, plus what they're in the mood for."""
    prompt = f"Here is my reading library:\n{describe_library(library)}\n\n"
    if request.strip():
        prompt += f"What I'm looking for: {request.strip()}\n\n"
    else:
        prompt += "Base your suggestions on what I've enjoyed most.\n\n"
    prompt += f"Recommend {count} books."
    return prompt


def parse_suggestions(text):
    """Turn the AI's reply into a list of {"title", "author", "reason"} dictionaries."""
    # Models sometimes wrap the JSON in extra text or a code block, so take just the [ ... ] part
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise RecommendationError("The AI's reply wasn't in the expected format. Please try again.")
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        raise RecommendationError("The AI's reply wasn't in the expected format. Please try again.")

    suggestions = []
    for item in data:
        # Skip anything that isn't a dictionary with at least a title and an author
        if isinstance(item, dict) and item.get("title") and item.get("author"):
            suggestions.append({
                "title": str(item["title"]),
                "author": str(item["author"]),
                "reason": str(item.get("reason", "")),
            })
    return suggestions


def ai_available():
    """True when an API key is set. Without one, the app hides the AI section."""
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def recommend_books(library, request="", count=5):
    """Ask the AI for recommendations, then confirm each one is a real book on Open Library.

    Returns search-result dictionaries (like catalogue.search_books) with an extra "reason" key.
    """
    if not ai_available():
        raise RecommendationError("No API key found. Add ANTHROPIC_API_KEY to your .env file.")

    client = anthropic.Anthropic()
    try:
        message = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": build_prompt(library, request, count)}],
        )
    except anthropic.AnthropicError as error:  # covers connection problems, a bad key, rate limits...
        print(f"AI request failed: {error!r}")  # the real reason, in the terminal, for debugging
        raise RecommendationError("Couldn't get recommendations from the AI service. Please try again.")

    text = "".join(block.text for block in message.content if block.type == "text")
    suggestions = parse_suggestions(text)

    # AI models occasionally suggest books that don't exist, so look each one up on
    # Open Library. That confirms it's real and gets its cover and key for the Add button.
    results = []
    seen_keys = set()
    for suggestion in suggestions:
        try:
            matches = search_books(f"{suggestion['title']} {suggestion['author']}", limit=1)
        except requests.RequestException:
            raise RecommendationError("Couldn't reach Open Library to check the recommendations.")
        if not matches:
            continue  # not found: possibly made up, so leave it out

        match = matches[0]
        # Make sure the search found the same book, not just something with similar words
        suggested, found = suggestion["title"].lower(), match["title"].lower()
        if suggested not in found and found not in suggested:
            continue
        # Skip books already in the library, and duplicates within these suggestions
        if match["key"] in seen_keys or library.find_by_key(match["key"]):
            continue

        seen_keys.add(match["key"])
        match["reason"] = suggestion["reason"]
        # Open Library sometimes gives the author's name in the original script (e.g. 村上春樹);
        # the AI's version is the one readers will recognise
        match["author"] = suggestion["author"]
        results.append(match)

    return results
