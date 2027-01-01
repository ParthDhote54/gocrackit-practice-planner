import { useEffect, useState } from "react"

type Result<T> =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; data: T }

export function useApi<T>(path: string | null) {
  const [request, setRequest] = useState<{ path: string; result: Result<T> } | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (path === null) return
    const controller = new AbortController()
    setRequest({ path, result: { status: "loading" } })

    async function load(url: string) {
      try {
        const response = await fetch(url, { signal: controller.signal, cache: "no-store" })
        if (!response.ok) {
          const body = await response.json().catch(() => null)
          const message = typeof body?.detail === "string"
            ? body.detail
            : "Could not load the practice workspace. Check that the local API is running."
          throw new Error(message)
        }
        const data: T = await response.json()
        if (!controller.signal.aborted) setRequest({ path: url, result: { status: "ready", data } })
      } catch (error) {
        if (controller.signal.aborted) return
        const message = error instanceof TypeError
          ? "Could not reach the practice workspace. Check that the local API is running."
          : error instanceof Error ? error.message : "The workspace could not be loaded."
        setRequest({ path: url, result: { status: "error", message } })
      }
    }

    void load(path)
    return () => controller.abort()
  }, [path, attempt])

  const result: Result<T> = request && request.path === path ? request.result : { status: "loading" }
  return { result, retry: () => setAttempt((value) => value + 1) }
}
