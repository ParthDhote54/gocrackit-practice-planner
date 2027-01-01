import { useEffect, useState } from "react"
import type { Practice } from "./contracts"

const STORAGE_KEY = "gocrackit.practice-events.v1"
const EVENT_TYPES = ["exercise_shown", "practice_started", "practice_completed", "completion_undone"] as const
type EventType = typeof EVENT_TYPES[number]

interface PracticeEvent {
  interviewId: string
  exerciseId: string
  version: number
  type: EventType
  timestamp: string
}

function readEvents(): PracticeEvent[] {
  try {
    const events: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "[]")
    if (!Array.isArray(events)) return []
    return events.filter((event): event is PracticeEvent => event
      && typeof event.interviewId === "string"
      && typeof event.exerciseId === "string"
      && Number.isInteger(event.version)
      && EVENT_TYPES.includes(event.type)
      && typeof event.timestamp === "string"
      && Number.isFinite(Date.parse(event.timestamp)))
  } catch {
    return []
  }
}

function sameExercise(event: PracticeEvent, interviewId: string, practice: Practice) {
  return event.interviewId === interviewId
    && event.exerciseId === practice.id
    && event.version === practice.version
}

export function usePracticeProgress(interviewId: string, practice: Practice) {
  const [events, setEvents] = useState(readEvents)
  const [storageAvailable, setStorageAvailable] = useState(true)

  useEffect(() => {
    setEvents((existing) => existing.some((event) =>
      sameExercise(event, interviewId, practice) && event.type === "exercise_shown")
      ? existing
      : [...existing, {
        interviewId, exerciseId: practice.id, version: practice.version,
        type: "exercise_shown", timestamp: new Date().toISOString(),
      }])
  }, [interviewId, practice])

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(events))
      setStorageAvailable(true)
    } catch {
      setStorageAvailable(false)
    }
  }, [events])

  const current = events.filter((event) => sameExercise(event, interviewId, practice))
  const started = current.some((event) => event.type === "practice_started")
  const completion = current.findLast((event) =>
    event.type === "practice_completed" || event.type === "completion_undone")
  const completedAt = completion?.type === "practice_completed" ? completion.timestamp : null

  function record(type: Exclude<EventType, "exercise_shown">) {
    const event: PracticeEvent = {
      interviewId, exerciseId: practice.id, version: practice.version,
      type, timestamp: new Date().toISOString(),
    }
    setEvents((existing) => {
      const relevant = existing.filter((entry) => sameExercise(entry, interviewId, practice))
      if (type === "practice_started" && relevant.some((entry) => entry.type === type)) return existing
      const lastCompletion = relevant.findLast((entry) =>
        entry.type === "practice_completed" || entry.type === "completion_undone")
      if (type === "practice_completed" && lastCompletion?.type === type) return existing
      if (type === "completion_undone" && lastCompletion?.type !== "practice_completed") return existing
      return [...existing, event]
    })
  }

  return { started, completedAt, record, storageAvailable }
}
