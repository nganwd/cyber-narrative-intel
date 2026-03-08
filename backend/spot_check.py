"""
Spot-check utility — inspect documents and their NER results in the SQLite database.

Usage:
    cd backend
    .\venv\Scripts\activate
    python spot_check.py              # Show 15 most recent articles with entities
    python spot_check.py --limit 5    # Show 5 articles
    python spot_check.py --stats      # Show entity extraction statistics
    python spot_check.py --empty      # Show articles where NER found nothing
"""

import argparse
import json
import sqlite3
import os
import sys

DB_PATH = os.path.join(os.path.dirname(__file__), "cybernarrative.db")


def get_connection():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        print("Start the backend first: uvicorn app.main:app --reload --port 8000")
        sys.exit(1)
    return sqlite3.connect(DB_PATH)


def show_articles(limit: int = 15):
    """Display recent articles with their extracted entities."""
    conn = get_connection()
    cursor = conn.execute(
        """
        SELECT d.doc_id, d.title, d.canonical_url, d.published_at,
               d.entities_json_text, d.snippet, s.name as source_name
        FROM normalized_documents d
        LEFT JOIN source_registry s ON d.source_id = s.source_id
        ORDER BY d.fetched_at DESC
        LIMIT ?
        """,
        (limit,),
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("\nNo articles in database yet.")
        print("Run ingestion first: POST http://localhost:8000/api/v1/ingestion/all")
        return

    print(f"\n{'='*80}")
    print(f"  SPOT CHECK — {len(rows)} most recent articles")
    print(f"{'='*80}")

    for i, (doc_id, title, url, pub_at, entities_text, snippet, source) in enumerate(rows, 1):
        print(f"\n--- Article {i} ---")
        print(f"  Title:    {title[:100]}")
        print(f"  Source:   {source or 'unknown'}")
        print(f"  Date:     {pub_at or 'unknown'}")
        print(f"  URL:      {url[:80]}")

        if entities_text:
            entities = json.loads(entities_text)
            non_empty = {k: v for k, v in entities.items() if v}
            if non_empty:
                print(f"  Entities:")
                for key, values in non_empty.items():
                    print(f"    {key:17s}: {', '.join(values[:5])}")
            else:
                print(f"  Entities: (none extracted)")
        else:
            print(f"  Entities: (not processed — NER was not run)")

        if snippet:
            print(f"  Snippet:  {snippet[:150]}...")

    print(f"\n{'='*80}\n")


def show_stats():
    """Show aggregate NER extraction statistics."""
    conn = get_connection()

    total = conn.execute("SELECT COUNT(*) FROM normalized_documents").fetchone()[0]
    with_entities = conn.execute(
        "SELECT COUNT(*) FROM normalized_documents WHERE entities_json_text IS NOT NULL"
    ).fetchone()[0]
    without_entities = total - with_entities

    print(f"\n{'='*60}")
    print(f"  NER EXTRACTION STATS")
    print(f"{'='*60}")
    print(f"  Total articles:     {total}")
    print(f"  With NER results:   {with_entities}")
    print(f"  Without NER:        {without_entities}")

    if with_entities > 0:
        cursor = conn.execute(
            "SELECT entities_json_text FROM normalized_documents WHERE entities_json_text IS NOT NULL"
        )
        entity_counts = {
            "organizations": 0, "locations": 0, "persons": 0,
            "threat_actors": 0, "attack_types": 0, "products": 0,
            "cves": 0, "sectors": 0,
        }
        articles_with_any = 0

        for (text,) in cursor:
            entities = json.loads(text)
            has_any = False
            for key in entity_counts:
                count = len(entities.get(key, []))
                entity_counts[key] += count
                if count > 0:
                    has_any = True
            if has_any:
                articles_with_any += 1

        print(f"  Meaningful entities: {articles_with_any}/{with_entities} articles")
        print(f"\n  Entity type breakdown (total extracted):")
        for key, count in sorted(entity_counts.items(), key=lambda x: -x[1]):
            bar = "#" * min(count, 40)
            print(f"    {key:17s}: {count:4d}  {bar}")

    conn.close()
    print(f"\n{'='*60}\n")


def show_empty(limit: int = 10):
    """Show articles where NER found no entities (for debugging)."""
    conn = get_connection()
    cursor = conn.execute(
        """
        SELECT d.title, d.canonical_url, d.snippet, s.name
        FROM normalized_documents d
        LEFT JOIN source_registry s ON d.source_id = s.source_id
        WHERE d.entities_json_text IS NULL
           OR d.entities_json_text = '{}'
           OR d.entities_json_text LIKE '%[]%'
        ORDER BY d.fetched_at DESC
        LIMIT ?
        """,
        (limit,),
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("\nAll articles have entity extractions. Looking good!")
        return

    print(f"\n--- Articles with NO entities extracted ({len(rows)} shown) ---")
    for title, url, snippet, source in rows:
        print(f"\n  [{source}] {title[:90]}")
        print(f"  {url[:80]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Spot-check NER results in the database")
    parser.add_argument("--limit", type=int, default=15, help="Number of articles to show")
    parser.add_argument("--stats", action="store_true", help="Show aggregate NER statistics")
    parser.add_argument("--empty", action="store_true", help="Show articles with no entities")
    args = parser.parse_args()

    if args.stats:
        show_stats()
    elif args.empty:
        show_empty(args.limit)
    else:
        show_articles(args.limit)
