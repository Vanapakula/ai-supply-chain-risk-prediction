import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, setApiPersona } from './api/client'
import type { Meta, PersonaId } from './api/types'
import { isPersonaId } from './domain'

const STORAGE_KEY = 'scrisk.persona'

function readStoredPersona(): PersonaId {
  try {
    const v = window.localStorage.getItem(STORAGE_KEY)
    if (v && isPersonaId(v)) return v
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

interface Provenance {
  /** True for the built-in synthetic seed (and while /api/meta is still loading). */
  isSynthetic: boolean
  /** Short phrase for copy: "synthetic data" or "public dataset X (licence Y)". */
  phrase: string
  dataset: Meta['dataset']
}

/** What data the app is running on, read from /api/meta (never hard-coded). */
function provenance(meta: Meta | null): Provenance {
  const dataset = meta?.dataset ?? null
  const isSynthetic = dataset ? dataset.is_synthetic : meta?.data_mode !== 'dataset_pack'
  const phrase = isSynthetic
    ? 'synthetic data'
    : dataset
      ? `public dataset ${dataset.name} (licence ${dataset.license})`
      : 'public dataset (see About for its licence)'
  return { isSynthetic, phrase, dataset }
}

export function useProvenance(): Provenance {
  return provenance(useApp().meta)
}
