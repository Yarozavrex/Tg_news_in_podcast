import argparse
import csv
import sqlite3
from pathlib import Path

from ai_podcast_bot.config import get_settings
from ai_podcast_bot.db import Database


def connect() -> sqlite3.Connection:
    settings = get_settings()
    Database(settings.database_path).init()
    connection = sqlite3.connect(settings.database_path)
    connection.row_factory = sqlite3.Row
    return connection


def print_rows(rows: list[sqlite3.Row], columns: list[str]) -> None:
    if not rows:
        print("No rows.")
        return

    widths = {
        column: max(len(column), *(len(str(row[column] or "")) for row in rows))
        for column in columns
    }
    header = " | ".join(column.ljust(widths[column]) for column in columns)
    separator = "-+-".join("-" * widths[column] for column in columns)
    print(header)
    print(separator)
    for row in rows:
        print(" | ".join(str(row[column] or "").ljust(widths[column]) for column in columns))


def users(args: argparse.Namespace) -> None:
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT id, channel, last_request_at, updated_at
            FROM users
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (args.limit,),
        ).fetchall()
    print_rows(rows, ["id", "channel", "last_request_at", "updated_at"])


def jobs(args: argparse.Namespace) -> None:
    with connect() as connection:
        rows = connection.execute(
            """
            SELECT id, user_id, channel, status, audio_path, error, created_at, finished_at
            FROM jobs
            ORDER BY id DESC
            LIMIT ?
            """,
            (args.limit,),
        ).fetchall()
    print_rows(
        rows,
        ["id", "user_id", "channel", "status", "audio_path", "error", "created_at", "finished_at"],
    )


def job(args: argparse.Namespace) -> None:
    with connect() as connection:
        row = connection.execute("SELECT * FROM jobs WHERE id = ?", (args.job_id,)).fetchone()
    if row is None:
        print(f"Job not found: {args.job_id}")
        return

    for key in row.keys():
        print(f"{key}: {row[key]}")

    artifacts_dir = get_settings().job_artifacts_dir / str(args.job_id)
    print(f"artifacts_dir: {artifacts_dir}")
    if artifacts_dir.exists():
        print("artifacts:")
        for path in sorted(artifacts_dir.iterdir()):
            print(f"- {path}")


def artifacts(args: argparse.Namespace) -> None:
    root = get_settings().job_artifacts_dir
    if not root.exists():
        print(f"No artifacts directory: {root}")
        return

    job_dirs = sorted(
        [path for path in root.iterdir() if path.is_dir()],
        key=lambda path: int(path.name) if path.name.isdigit() else -1,
        reverse=True,
    )
    if args.limit:
        job_dirs = job_dirs[: args.limit]

    for job_dir in job_dirs:
        print(job_dir)
        for path in sorted(job_dir.iterdir()):
            print(f"  - {path.name}")


def export(args: argparse.Namespace) -> None:
    settings = get_settings()
    output_dir = args.output_dir or Path("data") / "exports"
    output_dir.mkdir(parents=True, exist_ok=True)

    with connect() as connection:
        for table in ("users", "jobs"):
            rows = connection.execute(f"SELECT * FROM {table} ORDER BY 1 DESC").fetchall()
            csv_path = output_dir / f"{table}.csv"
            md_path = output_dir / f"{table}.md"
            write_csv(csv_path, rows)
            write_markdown(md_path, rows)
            print(f"Exported {table}: {csv_path}")
            print(f"Exported {table}: {md_path}")

    print(f"Database: {settings.database_path}")


def write_csv(path: Path, rows: list[sqlite3.Row]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(dict(row) for row in rows)


def write_markdown(path: Path, rows: list[sqlite3.Row]) -> None:
    if not rows:
        path.write_text("No rows.\n", encoding="utf-8")
        return
    columns = list(rows[0].keys())
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for row in rows:
        values = [
            str(row[column] or "").replace("|", "\\|").replace("\n", " ")
            for column in columns
        ]
        lines.append("| " + " | ".join(values) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Admin helper for AI Podcast Bot.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    users_parser = subparsers.add_parser("users", help="Show users.")
    users_parser.add_argument("--limit", type=int, default=20)
    users_parser.set_defaults(func=users)

    jobs_parser = subparsers.add_parser("jobs", help="Show recent jobs.")
    jobs_parser.add_argument("--limit", type=int, default=20)
    jobs_parser.set_defaults(func=jobs)

    job_parser = subparsers.add_parser("job", help="Show one job and its artifacts.")
    job_parser.add_argument("job_id", type=int)
    job_parser.set_defaults(func=job)

    artifacts_parser = subparsers.add_parser("artifacts", help="List job artifact directories.")
    artifacts_parser.add_argument("--limit", type=int, default=20)
    artifacts_parser.set_defaults(func=artifacts)

    export_parser = subparsers.add_parser("export", help="Export users/jobs to CSV and Markdown.")
    export_parser.add_argument("--output-dir", type=Path, default=None)
    export_parser.set_defaults(func=export)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
