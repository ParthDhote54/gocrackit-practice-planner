import argparse
import csv
from pathlib import Path

from .contracts import Catalog
from .ingest import load_records
from .planner import build_session

DATA = Path(__file__).resolve().parents[1] / "data"


def publication_copy(catalog: Catalog) -> Catalog:
    sessions = []
    for session in catalog.sessions:
        if session.practice is None:
            sessions.append(session)
            continue
        sources = tuple(source.model_copy(update={"excerpt": None}) for source in session.practice.evidence)
        practice = session.practice.model_copy(update={"evidence": sources})
        sessions.append(session.model_copy(update={"practice": practice}))
    return Catalog(sessions=tuple(sessions))


def prepare(source: Path, output: Path, *, omit_excerpts: bool = False) -> tuple[Catalog, int]:
    records, invalid_ids = load_records(source)
    catalog = Catalog(sessions=tuple(build_session(record) for record in records))
    if omit_excerpts:
        catalog = publication_copy(catalog)
    output.mkdir(parents=True, exist_ok=True)
    (output / "practice-plans.json").write_text(
        catalog.model_dump_json(indent=2) + "\n", encoding="utf-8",
    )
    fields = ["interview_id", "focus", "exercise_id", "kind", "worksheet", "cell", "line", "speaker", "excerpt"]
    with (output / "evidence.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for session in catalog.sessions:
            if session.practice:
                for evidence in session.practice.evidence:
                    writer.writerow({
                        "interview_id": session.id,
                        "focus": session.practice.focus,
                        "exercise_id": session.practice.id,
                        **evidence.model_dump(),
                    })
    return catalog, invalid_ids


def main():
    parser = argparse.ArgumentParser(description="Build evidence-backed practice plans from the assignment data.")
    parser.add_argument("source", type=Path, help="Original XLSX or worksheet-values JSON")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--omit-excerpts", action="store_true", help="Build the publication-safe catalog")
    args = parser.parse_args()
    output = args.output or (DATA if args.omit_excerpts else DATA / "private")
    try:
        catalog, invalid_ids = prepare(args.source, output, omit_excerpts=args.omit_excerpts)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not prepare practice plans: {error}\n")
    plans = sum(session.practice is not None for session in catalog.sessions)
    flagged = sum(bool(session.notices) for session in catalog.sessions)
    print(f"{len(catalog.sessions)} sessions, {plans} grounded plans, {flagged} sessions with notices.")
    print(f"Skipped {invalid_ids} rows with invalid or missing interview IDs.")


if __name__ == "__main__":
    main()
