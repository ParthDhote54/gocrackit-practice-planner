import { useRef, useState } from "react"
import {
  ArrowDown, ArrowRight, BookOpen, Check, CircleCheck, Clock3, FileText,
  ListChecks, MessageSquareText, RefreshCw, TriangleAlert,
} from "lucide-react"
import { useApi } from "./api"
import { Button, EvidenceAccordion, EvidenceItem, SessionSelect } from "./components/ui"
import type { Practice as PracticePlan, Session, SessionSummary } from "./contracts"
import { usePracticeProgress } from "./progress"

function Status({ title, message, onRetry }: { title: string; message: string; onRetry?: () => void }) {
  return (
    <section className="panel status-panel" role={onRetry ? "alert" : "status"}>
      {onRetry ? <TriangleAlert size={22} /> : <BookOpen size={22} />}
      <h2>{title}</h2>
      <p>{message}</p>
      {onRetry && <Button variant="outline" onClick={onRetry}><RefreshCw size={15} /> Try again</Button>}
    </section>
  )
}

function Loading() {
  return (
    <div className="workspace-grid" role="status" aria-label="Loading practice plan">
      <div className="panel loading-panel" aria-hidden="true">
        <div className="skeleton w-28" />
        <div className="skeleton h-9 w-3/4" />
        <div className="skeleton w-5/6" />
        <div className="skeleton w-1/3" />
      </div>
      <div className="panel loading-panel" aria-hidden="true">
        <div className="skeleton w-2/3" />
        <div className="skeleton h-11 w-full" />
        <div className="skeleton h-11 w-full" />
      </div>
    </div>
  )
}

function MentorRatings({ competencies }: Pick<Session, "competencies">) {
  return (
    <section className="aside-section" aria-labelledby="mentor-ratings">
      <h2 id="mentor-ratings">Mentor ratings</h2>
      <p className="aside-description">The mentor’s assessment for this session.</p>
      <dl className="rating-list">
        {competencies.map(({ label, rating }) => (
          <div className="rating-row" key={label}>
            <dt>{label}</dt>
            <dd className={rating ? "rating-label" : "text-muted"}>{rating ?? "Unrated"}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

function Practice({ session, plan }: { session: Session; plan: PracticePlan }) {
  const [openEvidence, setOpenEvidence] = useState<string[]>([])
  const instructions = useRef<HTMLHeadingElement>(null)
  const evidenceHeading = useRef<HTMLHeadingElement>(null)
  const progress = usePracticeProgress(session.id, plan)

  function goToExercise() {
    if (!progress.completedAt) progress.record("practice_started")
    instructions.current?.focus()
  }

  function showEvidence() {
    setOpenEvidence(plan.evidence.map(({ kind }) => kind))
    evidenceHeading.current?.focus()
  }

  return (
    <>
      <div className="workspace-grid">
        <article className="panel overflow-hidden" aria-labelledby="exercise-title">
          <div className="exercise-hero">
            <div className="exercise-meta">
              <span className="focus-label"><ListChecks size={16} /> {plan.focus}</span>
              <span className="duration"><Clock3 size={15} /> {plan.minutes} min</span>
            </div>
            <h2 id="exercise-title">{plan.title}</h2>
            <p>{session.summary}</p>
            <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
              <Button onClick={goToExercise}>
                {progress.completedAt ? "Review exercise" : progress.started ? "Continue practice" : "Start practice"}
                <ArrowRight size={16} />
              </Button>
              <Button variant="ghost" onClick={showEvidence}>See evidence <ArrowDown size={14} /></Button>
            </div>
          </div>

          <div className="exercise-body">
            <section className="why" aria-labelledby="why-heading">
              <h3 id="why-heading">Why this first?</h3>
              <p>{plan.why}</p>
            </section>

            <section aria-labelledby="practice-instructions">
              <h3 id="practice-instructions" ref={instructions} tabIndex={-1}>How to practice</h3>
              <ol className="steps">
                {plan.steps.map((step, index) => (
                  <li key={step}><span aria-hidden="true">{index + 1}</span><p>{step}</p></li>
                ))}
              </ol>
            </section>

            <section className="criteria" aria-labelledby="practice-criteria">
              <h3 id="practice-criteria">What done looks like</h3>
              <ul>
                {plan.criteria.map((criterion) => (
                  <li key={criterion}><Check size={16} aria-hidden="true" />{criterion}</li>
                ))}
              </ul>
            </section>
          </div>

          <div className="completion">
            <div role="status">
              {progress.completedAt ? (
                <p className="completion-title"><CircleCheck size={17} /> Practice completed</p>
              ) : <p className="completion-title">Finished the exercise?</p>}
              <p className="text-sm text-muted">
                {progress.completedAt
                  ? `Marked on ${new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(progress.completedAt))}.`
                  : "Mark it complete when you meet the criteria."}
              </p>
            </div>
            {progress.completedAt
              ? <Button variant="outline" onClick={() => progress.record("completion_undone")}>Undo completion</Button>
              : <Button onClick={() => progress.record("practice_completed")}><Check size={16} /> Mark complete</Button>}
            {!progress.storageAvailable && <p role="status" className="text-sm text-muted basis-full">Browser storage is unavailable. Progress lasts until you change sessions or reload.</p>}
          </div>
        </article>

        <aside className="panel self-start">
          <section className="aside-section" aria-labelledby="source-evidence">
            <h2 id="source-evidence" ref={evidenceHeading} tabIndex={-1}>Source evidence</h2>
            <p className="aside-description">Open a source to see what informed your exercise.</p>
            <EvidenceAccordion type="multiple" value={openEvidence} onValueChange={setOpenEvidence} className="evidence-list">
              {plan.evidence.map((source) => {
                const written = source.kind === "mentor_feedback"
                return (
                  <EvidenceItem key={source.kind} value={source.kind}
                    icon={written ? <FileText size={16} /> : <MessageSquareText size={16} />}
                    label={written ? "Written mentor feedback" : "Interview transcript"}>
                    {source.excerpt
                      ? <blockquote>“{source.excerpt}”</blockquote>
                      : <p className="source-note">Reference only. The original wording is in the private workbook.</p>}
                    <p className="source-locator">
                      {source.worksheet} · {source.cell}{source.line ? ` · line ${source.line}` : ""}
                    </p>
                    {!written && source.excerpt && <p className="source-note">Mentor turn from an automated transcript. Wording may contain errors.</p>}
                  </EvidenceItem>
                )
              })}
            </EvidenceAccordion>
          </section>
          <MentorRatings competencies={session.competencies} />
        </aside>
      </div>
      {!!session.notices.length && <ul className="data-notes">{session.notices.map((notice) => <li key={notice}>{notice}</li>)}</ul>}
    </>
  )
}

function SessionWorkspace({ session }: { session: Session }) {
  if (session.practice) return <Practice key={session.id} session={session} plan={session.practice} />

  return (
    <div className="workspace-grid">
      <div className="space-y-4">
        <Status title="No practice exercise yet" message="There is not enough clear evidence to choose a next exercise for this interview." />
        {!!session.notices.length && <ul className="data-notes">{session.notices.map((notice) => <li key={notice}>{notice}</li>)}</ul>}
      </div>
      <aside className="panel self-start"><MentorRatings competencies={session.competencies} /></aside>
    </div>
  )
}

export default function App() {
  const [chosen, setChosen] = useState("")
  const catalog = useApi<SessionSummary[]>("/api/sessions")
  const sessions = catalog.result.status === "ready" ? catalog.result.data : []
  const selected = sessions.some(({ id }) => id === chosen) ? chosen : sessions[0]?.id
  const detail = useApi<Session>(selected ? `/api/sessions/${encodeURIComponent(selected)}` : null)

  let body
  if (catalog.result.status === "error") {
    body = <Status title="Interviews could not be loaded" message={catalog.result.message} onRetry={catalog.retry} />
  } else if (catalog.result.status === "ready" && !selected) {
    body = <Status title="No mock interviews available" message="Load the sample interviews to see a practice plan." />
  } else if (detail.result.status === "error") {
    body = <Status title="This interview could not be loaded" message={detail.result.message} onRetry={detail.retry} />
  } else if (detail.result.status === "ready") {
    body = <SessionWorkspace session={detail.result.data} />
  } else {
    body = <Loading />
  }

  return (
    <>
      <header className="topbar">
        <div className="page-width topbar-inner">
          <span className="brand">
            <span className="brand-mark" aria-hidden="true"><BookOpen size={18} strokeWidth={2.2} /></span>
            GoCrackIt
          </span>
          <span className="sample-label"><span aria-hidden="true" /> Sample workspace</span>
        </div>
      </header>
      <main className="page-width">
        <div className="page-heading">
          <div>
            <h1>Post-interview practice</h1>
            <p>Turn your mentor’s feedback into a concrete next step.</p>
          </div>
          {selected && (
            <div className="session-control">
              <label htmlFor="interview-selector">Interview session</label>
              <SessionSelect id="interview-selector" value={selected} options={sessions} onChange={setChosen} />
            </div>
          )}
        </div>
        {body}
        <footer className="workspace-footer">
          <span>Fictionalized interview sample</span>
          <span>Practice progress stays in this browser.</span>
        </footer>
      </main>
    </>
  )
}
