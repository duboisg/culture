import argparse

from app.db import SessionLocal
from app.services.ingestion import sync_montreal_events


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Culture ingestion jobs")
    parser.add_argument("command", choices=["sync-montreal"])
    args = parser.parse_args()

    with SessionLocal() as session:
        if args.command == "sync-montreal":
            crawl = sync_montreal_events(session)
            print(
                f"crawl={crawl.id} status={crawl.status} "
                f"items={crawl.items_published} duration_ms={crawl.duration_ms}"
            )


if __name__ == "__main__":
    main()

