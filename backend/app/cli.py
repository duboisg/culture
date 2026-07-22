import argparse

from app.db import SessionLocal
from app.services.ingestion import (
    sync_all_events,
    sync_montreal_events,
    sync_piknic_events,
    sync_quartier_spectacles_events,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Culture ingestion jobs")
    parser.add_argument(
        "command",
        choices=["sync-all", "sync-montreal", "sync-piknic", "sync-quartier-spectacles"],
    )
    args = parser.parse_args()

    with SessionLocal() as session:
        if args.command == "sync-all":
            crawls = sync_all_events(session)
        elif args.command == "sync-montreal":
            crawls = [sync_montreal_events(session)]
        elif args.command == "sync-piknic":
            crawls = [sync_piknic_events(session)]
        else:
            crawls = [sync_quartier_spectacles_events(session)]
        for crawl in crawls:
            print(
                f"crawl={crawl.id} status={crawl.status} "
                f"items={crawl.items_published} duration_ms={crawl.duration_ms}"
                + (f" error={crawl.error_message}" if crawl.error_message else "")
            )
        if any(crawl.status == "failed" for crawl in crawls):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
