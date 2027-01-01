from dataclasses import dataclass
from hashlib import sha256
import re

from .contracts import Competency, Practice, Session, SourceEvidence
from .ingest import FEEDBACK, RATINGS, TRANSCRIPT, SourceRecord


@dataclass(frozen=True)
class EvidenceAnchor:
    length: int
    digest: str

    def find(self, text: str) -> list[str]:
        matches = []
        for word in re.finditer(r"(?<!\S)\S", text):
            excerpt = text[word.start():word.start() + self.length]
            if len(excerpt) == self.length and sha256(excerpt.encode()).hexdigest() == self.digest:
                matches.append(excerpt)
        return matches


@dataclass(frozen=True)
class ExerciseRule:
    id: str
    feedback_anchor: EvidenceAnchor
    transcript_anchor: EvidenceAnchor
    summary: str
    focus: str
    title: str
    why: str
    minutes: int
    steps: tuple[str, ...]
    criteria: tuple[str, ...]


# Length and digest identify exact excerpts without storing their text in code.
# A rule may fire only when both excerpts are found in the same interview.
RULES = (
    ExerciseRule(
        id="record-and-revise",
        feedback_anchor=EvidenceAnchor(103, "fb89b7fcc6e8d4be7eb2434581bbb3c504834413f2c67686567bea8ca4a7e343"),
        transcript_anchor=EvidenceAnchor(139, "b9c93abe3715e7d6c95134df26e815674a8dbd5a41c3dd3edc06c8e8b45816ac"),
        summary="Your mentor suggested recording an answer and listening back for structure and creativity.",
        focus="Structure and originality",
        title="Record a PM answer, then make it sharper",
        why="Playback lets you hear where your reasoning is hard to follow. A second take gives you a way to verify that the structure is clearer and that you added a distinct idea.",
        minutes=20,
        steps=(
            "Pick a product design prompt. Try “How would you improve a photo-sharing app for travelers?” and record a three-minute first take.",
            "Listen back. Mark one point where your reasoning is hard to follow and one place where you could offer a different idea.",
            "Record again. State the user and problem up front, then explain your idea and one way you would test it.",
        ),
        criteria=(
            "You recorded two takes of the same prompt.",
            "In the second take, you named the user and problem before the solution and added one idea absent from the first take.",
        ),
    ),
    ExerciseRule(
        id="customer-first-case",
        feedback_anchor=EvidenceAnchor(72, "217021339abd06e1272e618bca2a8a9a63034ca28502934fad84bc7b54d13584"),
        transcript_anchor=EvidenceAnchor(116, "7797290a349e77fb6f11759f871b8acad39781605ecb567bdefb65e26e93e34f"),
        summary="Your mentor called out product sense and asked you to consider whether a problem matters to other users.",
        focus="Customer-first product sense",
        title="Solve a product case from the user’s perspective",
        why="The mentor challenged whether the problem matters beyond your own experience. Practicing that judgment first makes it easier to explain which solution you would prioritize and why.",
        minutes=25,
        steps=(
            "Take the prompt “Improve an existing feature in a grocery delivery app.” Choose one user segment and write a problem statement for that group.",
            "Write two questions you would ask to verify how often the problem occurs and how much it matters. Mark any assumptions you make.",
            "Compare two solutions, choose one with a clear trade-off, and give a three-minute answer ending with one success metric.",
        ),
        criteria=(
            "Your answer names a user segment, a problem, and a way to verify that the problem is significant.",
            "You compare two options, explain one trade-off, and propose one measurable outcome.",
        ),
    ),
    ExerciseRule(
        id="star-failure-story",
        feedback_anchor=EvidenceAnchor(76, "7d33b380ab68ea034fa91493730da7114fed0082aa8e1767559d582edd08afee"),
        transcript_anchor=EvidenceAnchor(108, "7ecae5ba83f28e7ba7f956c6d992817e64ea03ac22388df76ed7683e4c904943"),
        summary="Your mentor flagged the failure question as a moment where you could be better prepared and suggested using STAR.",
        focus="Behavioral storytelling",
        title="Rehearse one failure story using STAR",
        why="The mentor named a specific question that caught you off guard. Preparing one story gives you a concrete answer to rehearse and refine before the next interview.",
        minutes=15,
        steps=(
            "Choose a real setback you can discuss without sharing identifying or confidential details.",
            "Outline four short beats: Situation, Task, Action, and Result. Name your own decision, what happened, and what you changed afterward.",
            "Say it aloud in two minutes. Trim context if it crowds out your action, the outcome, or what you learned.",
        ),
        criteria=(
            "Your two-minute answer covers all four STAR beats and describes your own action.",
            "You state a specific outcome and one change you made afterward. Use a number only if you can substantiate it.",
        ),
    ),
)

SPEAKER = re.compile(r"^(?P<speaker>Mentor|Mentee):\s*(?P<body>.*)$", re.IGNORECASE)


def speaker_turns(text: str):
    for line_number, line in enumerate(text.split("\n"), start=1):
        match = SPEAKER.match(line.strip())
        if match:
            yield line_number, match["speaker"].lower(), match["body"]


def build_session(record: SourceRecord, rules: tuple[ExerciseRule, ...] = RULES) -> Session:
    notices = list(record.notices)
    practice = None
    summary = None
    if record.feedback is None:
        notices.append("Written mentor actions are unavailable.")
    if record.transcript is None:
        notices.append("A transcript is unavailable.")

    if record.feedback is not None and record.transcript is not None:
        turns = tuple(speaker_turns(record.transcript.text))
        matches = []
        for rule in rules:
            feedback_matches = rule.feedback_anchor.find(record.feedback.text)
            if len(feedback_matches) != 1:
                continue
            transcript_matches = [
                (number, excerpt)
                for number, speaker, body in turns
                if speaker == "mentor"
                for excerpt in rule.transcript_anchor.find(body)
            ]
            if len(transcript_matches) == 1:
                line_number, transcript_excerpt = transcript_matches[0]
                matches.append((rule, feedback_matches[0], line_number, transcript_excerpt))

        if len(matches) == 1:
            rule, feedback_excerpt, line_number, transcript_excerpt = matches[0]
            summary = rule.summary
            practice = Practice(
                id=rule.id, version=1, focus=rule.focus, title=rule.title,
                why=rule.why, minutes=rule.minutes, steps=rule.steps, criteria=rule.criteria,
                evidence=(
                    SourceEvidence(
                        kind="mentor_feedback", worksheet=FEEDBACK, cell=record.feedback.address,
                        excerpt=feedback_excerpt,
                    ),
                    SourceEvidence(
                        kind="transcript", worksheet=TRANSCRIPT, cell=record.transcript.address,
                        line=line_number, excerpt=transcript_excerpt,
                    ),
                ),
            )
        elif matches:
            notices.append("More than one exercise fits the evidence. A mentor should choose the priority.")
        else:
            notices.append("No supported exercise matched both written feedback and an unambiguous mentor turn.")

    competencies = tuple(
        Competency(label=label, rating=cell.text.strip() if cell else None, cell=cell.address if cell else None)
        for key, label in RATINGS.items()
        for cell in [record.ratings[key]]
    )
    return Session(
        id=record.interview_id, label=f"Mock interview {record.interview_id}",
        summary=summary, competencies=competencies, practice=practice, notices=tuple(notices),
    )
