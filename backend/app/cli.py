import argparse

from app.db import SessionLocal
from app.services.ingestion import sync_montreal_events, sync_piknic_events


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Culture ingestion jobs")
    parser.add_argument("command", choices=["sync-all", "sync-montreal", "sync-piknic"])
    args = parser.parse_args()

    with SessionLocal() as session:
        jobs = []
        if args.command in {"sync-all", "sync-montreal"}:
            jobs.append(sync_montreal_events)
        if args.command in {"sync-all", "sync-piknic"}:
            jobs.append(sync_piknic_events)
        for job in jobs:
            crawl = job(session)
            print(
                f"crawl={crawl.id} status={crawl.status} "
                f"items={crawl.items_published} duration_ms={crawl.duration_ms}"
            )


if __name__ == "__main__":
    main()
