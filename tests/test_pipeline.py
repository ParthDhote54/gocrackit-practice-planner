from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl.utils.cell import coordinate_to_tuple

from server.app import app
from server.ingest import FEEDBACK, TRANSCRIPT, load_records, read_sheets
from server.planner import RULES, EvidenceAnchor, build_session
from server.prepare import DATA, prepare

WRITTEN_FIXTURE = "Rehearse one product case"
TRANSCRIPT_FIXTURE = "Practice your answer out loud"
FIXTURE_RULE = replace(
    RULES[0],
    feedback_anchor=EvidenceAnchor(len(WRITTEN_FIXTURE), sha256(WRITTEN_FIXTURE.encode()).hexdigest()),
    transcript_anchor=EvidenceAnchor(len(TRANSCRIPT_FIXTURE), sha256(TRANSCRIPT_FIXTURE.encode()).hexdigest()),
)


def fixture_session(record):
    return build_session(record, (FIXTURE_RULE,))


class PipelineTests(unittest.TestCase):
    def load(self, transcript_rows, feedback_rows):
        sheets = {
            TRANSCRIPT: [["Mock Interview ID", "Fictionalised Transcript"], *transcript_rows],
            FEEDBACK: [["appointment_id", "action_point", "communication"], *feedback_rows],
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.json"
            path.write_text(json.dumps(sheets), encoding="utf-8")
            return load_records(path)

    def test_joins_by_id_not_row_order_and_preserves_physical_source_cells(self):
        rows, invalid = self.load(
            [[1, f"Editorial note\nMentor: {TRANSCRIPT_FIXTURE}"], [2, "Mentee: Do not treat this as feedback."]],
            [[2, "Something unrelated", "Average"], [], [" 1 ", WRITTEN_FIXTURE, "Good"]],
        )
        session = fixture_session(rows[0])
        self.assertEqual(invalid, 0)
        self.assertEqual((session.id, session.competencies[1].rating), ("1", "Good"))
        self.assertEqual(session.practice.evidence[0].cell, "B4")
        self.assertEqual((session.practice.evidence[1].cell, session.practice.evidence[1].line), ("B2", 2))
        self.assertIsNone(fixture_session(rows[1]).practice)

    def test_missing_values_remain_missing_and_ambiguous_speakers_are_rejected(self):
        rows, invalid = self.load(
            [[2, f"Mentee: {TRANSCRIPT_FIXTURE}\n[participant]: {TRANSCRIPT_FIXTURE}"], [3, "Mentor: Hello"]],
            [[2, WRITTEN_FIXTURE], [None, "Missing key"]],
        )
        self.assertEqual(invalid, 1)
        session = fixture_session(rows[0])
        self.assertIsNone(session.practice)
        self.assertTrue(all(competency.rating is None for competency in session.competencies))
        self.assertIn("Written mentor actions are unavailable.", fixture_session(rows[1]).notices)

    def test_identical_duplicates_merge_and_conflicts_withhold_affected_evidence(self):
        rows, _ = self.load(
            [[3, f"Mentor: {TRANSCRIPT_FIXTURE}"]] * 2,
            [[3, WRITTEN_FIXTURE], [3, "Conflicting action"]],
        )
        self.assertEqual(len(rows), 1)
        self.assertIsNone(fixture_session(rows[0]).practice)
        self.assertTrue(any("Identical" in notice for notice in rows[0].notices))
        self.assertTrue(any("Conflicting" in notice for notice in rows[0].notices))

    def test_duplicate_matching_mentor_excerpts_are_rejected(self):
        turn = f"Mentor: {TRANSCRIPT_FIXTURE}"
        rows, _ = self.load([[1, f"{turn}\n{turn}"]], [[1, WRITTEN_FIXTURE]])
        self.assertIsNone(fixture_session(rows[0]).practice)

    @unittest.skipUnless((DATA / "private" / "source.json").is_file(), "Private source export is local only")
    def test_sample_rebuild_proves_each_excerpt_against_its_cited_source(self):
        source = DATA / "private" / "source.json"
        original = read_sheets(source)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            catalog, invalid = prepare(source, output / "local")
            release, _ = prepare(source, output / "release", omit_excerpts=True)
            for artifact in ("practice-plans.json", "evidence.csv"):
                self.assertEqual((output / "local" / artifact).read_bytes(), (DATA / "private" / artifact).read_bytes())
                self.assertEqual((output / "release" / artifact).read_bytes(), (DATA / artifact).read_bytes())
            self.assertTrue(all(
                evidence.excerpt is None
                for session in release.sessions
                for evidence in session.practice.evidence
            ))
        self.assertEqual(invalid, 0)
        self.assertEqual([session.id for session in catalog.sessions], ["1", "2", "3"])
        self.assertEqual(len({session.practice.id for session in catalog.sessions}), 3)
        for session in catalog.sessions:
            for evidence in session.practice.evidence:
                row, column = coordinate_to_tuple(evidence.cell)
                values = original[evidence.worksheet][row - 1]
                self.assertEqual(str(values[0]), session.id)
                cell = values[column - 1]
                if evidence.line is not None:
                    cell = cell.split("\n")[evidence.line - 1]
                    self.assertTrue(cell.startswith("Mentor:"))
                self.assertIn(evidence.excerpt, cell)


class ApiTests(unittest.TestCase):
    def test_sample_contract_and_invalid_session(self):
        with patch.dict("os.environ", {
            "GOCRACKIT_CATALOG": str(DATA / "practice-plans.json"),
            "GOCRACKIT_COMMIT": "test-revision",
        }), TestClient(app) as client:
            index = client.get("/api/sessions")
            self.assertEqual(index.status_code, 200)
            self.assertEqual(index.headers["cache-control"], "no-store")
            self.assertEqual(index.headers["x-app-revision"], "test-revision")
            self.assertEqual([entry["id"] for entry in index.json()], ["1", "2", "3"])
            for entry in index.json():
                detail = client.get(f"/api/sessions/{entry['id']}")
                self.assertEqual(detail.status_code, 200)
                practice = detail.json()["practice"]
                self.assertEqual({evidence["kind"] for evidence in practice["evidence"]}, {"mentor_feedback", "transcript"})
                self.assertTrue(all(evidence["excerpt"] is None for evidence in practice["evidence"]))
                self.assertGreater(len(practice["criteria"]), 0)
            self.assertEqual(client.get("/api/sessions/unknown").status_code, 404)
            self.assertEqual(client.get("/api/sessions/invalid.id").status_code, 422)

    def test_missing_catalog_responds_with_actionable_error(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(
            "os.environ", {"GOCRACKIT_CATALOG": str(Path(temp) / "absent.json")}
        ), TestClient(app) as client:
            response = client.get("/api/sessions")
            self.assertEqual(response.status_code, 503)
            self.assertIn("local dataset", response.json()["detail"])
