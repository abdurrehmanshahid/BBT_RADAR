import argparse

from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.models import Article
from app.services.local_summarizer import generate_local_summary
from app.services.summarizer import summarize


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate stored article summaries locally.")
    parser.add_argument("--article-id", type=int)
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()
    init_db()
    with SessionLocal() as db:
        query = select(Article).where(Article.content_text.is_not(None)).order_by(Article.id.desc())
        if args.article_id:
            query = query.where(Article.id == args.article_id)
        articles = db.scalars(query.limit(args.limit)).all()
        updated = 0
        for article in articles:
            source_text = article.content_text or article.excerpt
            article.summary = generate_local_summary(article.title, source_text) or summarize(
                article.title, source_text, article.excerpt
            )
            db.commit()
            updated += 1
            print(f"[{article.id}] {article.title}\n{article.summary}\n")
        print(f"Regenerated {updated} summary/summaries.")


if __name__ == "__main__":
    main()
