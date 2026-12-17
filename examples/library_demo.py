"""Demo of the Book and Library classes and SQLite storage.

Run from the project folder with:  python -m examples.library_demo
It uses its own demo_library.db, so your real library (library.db) is never touched.
"""

from pathlib import Path

from library import Book, Library
from storage import load_library, save_library

DEMO_FILE = Path(__file__).resolve().parent.parent / "demo_library.db"


def main():
    book1 = Book("Dark Matter", "Blake Crouch", "Science fiction", 342)
    book2 = Book("Kafka on the Shore", "Haruki Murakami", "Fiction", 467)
    book3 = Book("The Lord of the Rings", "J.R.R. Tolkien", "Fantasy", 1193)

    book1.update_status("read")  # status first: only started or finished books can be rated
    book1.set_rating(4.5)
    book1.write_review("Excellent book, would definitely recommend!")
    book3.update_status("currently reading")

    save_library(Library([book1, book2, book3]), DEMO_FILE)
    loaded = load_library(DEMO_FILE)

    for book in loaded.books:
        print(f"{book} | {book.status} | rating: {book.rating}")


if __name__ == "__main__":
    main()
