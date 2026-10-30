import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, setApiPersona } from './api/client'
import type { Meta, PersonaId } from './api/types'

const STORAGE_KEY = 'scrisk.persona'
const PERSONA_IDS: PersonaId[] = ['viewer', 'planner', 'analyst', 'risk_manager', 'demo_admin']

function readStoredPersona(): PersonaId {
  try {
    const v = window.localStorage.getItem(STORAGE_KEY)
    if (v && (PERSONA_IDS as string[]).includes(v)) return v as PersonaId
  } catch {
    /* storage unavailable (private mode, blocked) */
  }
  return 'viewer'
}

interface AppContextValue {
  persona: PersonaId
  setPersona: (p: PersonaId) => void
  meta: Meta | null
  metaError: unknown
  refreshMeta: () => void
}

const AppContext = createContext<AppContextValue | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [persona, setPersonaState] = useState<PersonaId>(() => {
    const p = readStoredPersona()
    setApiPersona(p)
    return p
  })
  const [meta, setMeta] = useState<Meta | null>(null)
  const [metaError, setMetaError] = useState<unknown>(null)
  const [tick, setTick] = useState(0)

  const setPersona = useCallback((p: PersonaId) => {
    setApiPersona(p)
    setPersonaState(p)
    try {
      window.localStorage.setItem(STORAGE_KEY, p)
    } catch {
      /* ignore */
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    api
      .meta()(controller.signal)
      .then((m) => {
        setMeta(m)
        setMetaError(null)
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) setMetaError(err)
      })
    return () => controller.abort()
  }, [tick])

  const refreshMeta = useCallback(() => setTick((t) => t + 1), [])
  const value = useMemo(
    () => ({ persona, setPersona, meta, metaError, refreshMeta }),
    [persona, setPersona, meta, metaError, refreshMeta],
  )
  return <AppContext.Provider value={value}>{children}</AppContext.Provider>
}

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useApp must be used inside AppProvider')
  return ctx
}

export const REVIEWER_PERSONAS: PersonaId[] = ['planner', 'analyst', 'risk_manager']
