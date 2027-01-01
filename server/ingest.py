from dataclasses import dataclass
import json
from numbers import Real
from pathlib import Path
import re
import unicodedata

from openpyxl.utils import get_column_letter
import pandas as pd

TRANSCRIPT = "Fictionalised Transcript"
FEEDBACK = "Feedback"
RATINGS = {
    "problem_solving": "Problem solving",
    "communication": "Communication",
    "understand_customers_business": "Customer and business understanding",
    "leadership": "Leadership",
    "entrepreneurial_drive": "Entrepreneurial drive",
}


@dataclass(frozen=True)
class SourceCell:
    text: str
    address: str


@dataclass(frozen=True)
class SourceRecord:
    interview_id: str
    transcript: SourceCell | None
    feedback: SourceCell | None
    ratings: dict[str, SourceCell | None]
    notices: tuple[str, ...]


def read_sheets(path: Path) -> dict:
    if path.suffix.lower() == ".json":
        return json.loads(path.read_text(encoding="utf-8-sig"))
    if path.suffix.lower() == ".xlsx":
        return {
            name: frame.values.tolist()
            for name, frame in pd.read_excel(
                path, sheet_name=[TRANSCRIPT, FEEDBACK], header=None,
                dtype=object, keep_default_na=False, engine="openpyxl",
            ).items()
        }
    raise ValueError("Use an XLSX workbook or a JSON export keyed by worksheet name.")


def normalize_header(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKC", str(value)).lower()).strip("_")


def normalize_id(value: object) -> str | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, Real) and float(value).is_integer():
        value = int(value)
    text = str(value).strip()
    if value is None or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", text):
        return None
    return text


def source_frame(rows: list, id_column: str, fields: tuple[str, ...], sheet: str):
    if not rows:
        raise ValueError(f"{sheet} must include a header row.")
    headers = [normalize_header(value) for value in rows[0]]
    relevant = (id_column, *fields)
    duplicates = [name for name in relevant if headers.count(name) > 1]
    if id_column not in headers or duplicates:
        raise ValueError(f"{sheet} has a missing ID column or ambiguous headers.")

    positions = {name: index for index, name in enumerate(headers) if name in relevant}
    records = []
    invalid_ids = 0
    for number, row in enumerate(rows[1:], start=2):
        if not any(str(value).strip() for value in row if value is not None):
            continue
        row_id = row[positions[id_column]] if positions[id_column] < len(row) else None
        interview_id = normalize_id(row_id)
        if interview_id is None:
            invalid_ids += 1
            continue

        cells = {}
        for field in fields:
            column = positions.get(field)
            value = row[column] if column is not None and column < len(row) else None
            cells[field] = (
                SourceCell(str(value), f"{get_column_letter(column + 1)}{number}")
                if value is not None and str(value).strip() else None
            )
        records.append({"id": interview_id, **cells})

    frame = pd.DataFrame(records, columns=["id", *fields])
    notices: dict[str, str] = {}
    for interview_id, group in frame[frame.duplicated("id", keep=False)].groupby("id"):
        comparable = group[list(fields)].map(lambda cell: cell.text if cell else None)
        if len(comparable.drop_duplicates()) == 1:
            notices[interview_id] = f"Identical {sheet.lower()} rows were merged."
        else:
            frame.loc[frame["id"] == interview_id, list(fields)] = None
            notices[interview_id] = f"Conflicting {sheet.lower()} rows were excluded from analysis."
    return frame.drop_duplicates("id"), notices, invalid_ids


def load_records(path: Path) -> tuple[list[SourceRecord], int]:
    sheets = read_sheets(path)
    transcript, transcript_notes, bad_transcript_ids = source_frame(
        sheets.get(TRANSCRIPT, []), "mock_interview_id", ("fictionalised_transcript",), TRANSCRIPT,
    )
    feedback, feedback_notes, bad_feedback_ids = source_frame(
        sheets.get(FEEDBACK, []), "appointment_id", ("action_point", *RATINGS), FEEDBACK,
    )
    joined = transcript.merge(feedback, on="id", how="outer", validate="one_to_one", sort=True)
    records = [
        SourceRecord(
            interview_id=row["id"],
            transcript=row["fictionalised_transcript"] if isinstance(row["fictionalised_transcript"], SourceCell) else None,
            feedback=row["action_point"] if isinstance(row["action_point"], SourceCell) else None,
            ratings={key: row[key] if isinstance(row[key], SourceCell) else None for key in RATINGS},
            notices=tuple(notes[row["id"]] for notes in (transcript_notes, feedback_notes) if row["id"] in notes),
        )
        for row in joined.to_dict("records")
    ]
    return records, bad_transcript_ids + bad_feedback_ids
