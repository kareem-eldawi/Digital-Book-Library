import requests

from library import Book

COVER_URL = "https://covers.openlibrary.org/b/id/{}-M.jpg"


def search_books(term, limit=6, sort=None):
    """Search Open Library and return a list of tidy result dictionaries.

    sort is optional: e.g. "rating" puts the best-rated books first.
    """
    params = {
        "q": term,
        "limit": limit,
        "lang": "en",  # also send back the English edition that best matches the search
        "fields": "key,title,author_name,first_publish_year,number_of_pages_median,subject,cover_i,"
        "editions,editions.title,editions.cover_i",
    }
    if sort:
        params["sort"] = sort

    response = requests.get(
        "https://openlibrary.org/search.json",
        params=params,
        timeout=10,  # give up after 10 seconds instead of waiting forever
    )
    response.raise_for_status()  # turn an error page (e.g. 503) into a Python error
    data = response.json()

    books = data["docs"]
    results = []

    for book in books:
        author = ", ".join(book.get("author_name", ["Unknown author"]))
        year = book.get("first_publish_year")
        key = book.get("key")
        pages = book.get("number_of_pages_median")

        subjects = book.get("subject", [])
        genre = subjects[0] if subjects else None

        # Open Library lists some books under their original title (e.g. Kafka on the Shore
        # as 海辺のカフカ). If the matching English edition has a different title, use its
        # title and cover; otherwise keep the main listing's.
        work_title = book.get("title", "Unknown title")
        edition_docs = book.get("editions", {}).get("docs", [])
        edition = edition_docs[0] if edition_docs else {}
        edition_title = edition.get("title")

        if edition_title and edition_title != work_title:
            title = edition_title
            cover_id = edition.get("cover_i") or book.get("cover_i")
        else:
            title = work_title
            cover_id = book.get("cover_i") or edition.get("cover_i")

        cover_url = COVER_URL.format(cover_id) if cover_id else None

        result = {
            "key": key,
            "title": title,
            "author": author,
            "year": year,
            "pages": pages,
            "genre": genre,
            "cover_url": cover_url,
        }
        results.append(result)

    return results


def browse_genre(subject, limit=6):
    """The best-rated books in a genre, e.g. browse_genre("science_fiction")."""
    return search_books(f"subject_key:{subject}", limit=limit, sort="rating")


def book_from_result(result, status="want to read"):
    """Turn one search result into a Book for your library, with the chosen status."""
    return Book(
        result["title"],
        result["author"],
        result["genre"] or "Unknown",  # Book needs a genre; filters call .lower() on it
        result["pages"],
        status=status,
        image=result["cover_url"],
        key=result["key"],
    )


if __name__ == "__main__":
    for book in search_books("dark matter"):
        print(book)
