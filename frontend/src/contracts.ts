export interface SessionSummary {
  id: string
  label: string
}

export interface Competency {
  label: string
  rating: string | null
  cell: string | null
}

export interface SourceEvidence {
  kind: "mentor_feedback" | "transcript"
  worksheet: "Feedback" | "Fictionalised Transcript"
  cell: string
  line: number | null
  speaker: "mentor"
  excerpt: string | null
}

export interface Practice {
  id: string
  version: number
  focus: string
  title: string
  why: string
  minutes: number
  steps: string[]
  criteria: string[]
  evidence: [SourceEvidence, SourceEvidence]
}

export interface Session extends SessionSummary {
  summary: string | null
  competencies: Competency[]
  practice: Practice | null
  notices: string[]
}
