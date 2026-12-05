import { createContext, useCallback, useContext, useEffect, useMemo, useState, type CSSProperties, type ReactNode } from "react";
import { api } from "../api";

/** Environment scope: one environment (DEV, QAS, PRD ...) or "" for every environment. Fleet pages pass it to the API
 *  so every number on the page is computed for that environment only. */

/** Transport order, the way changes travel through a landscape. */
export const ENV_ORDER = ["SBX", "DEV", "TRN", "QAS", "PRE", "PRD", "OTHER"] as const;

export const ENV_LABEL: Record<string, string> = {
  SBX: "Sandbox", DEV: "Development", TRN: "Training", QAS: "Quality / Test", PRE: "Pre-production", PRD: "Production", OTHER: "Other",
};

/** Colour of an environment as a CSS custom property (defined for light and dark themes in styles.css). */
export const envStyle = (env: string | null | undefined): CSSProperties =>
  ({ "--env": `var(--env-${(env || "other").toLowerCase()}, var(--env-other))` }) as CSSProperties;

export const envLabel = (env: string | null | undefined) => (env ? ENV_LABEL[env] ?? env : "All environments");

export interface EnvironmentOption { key: string; label: string; count: number }

interface EnvironmentScope {
  /** Selected environment key, or "" for every environment. */
  env: string;
  setEnv: (env: string) => void;
  /** Environments that have systems (plus the selected one), in transport order. */
  options: EnvironmentOption[];
  total: number;
  /** Reload the per-environment system counts (after adding or editing a system). */
  refresh: () => void;
}

const KEY = "sentinel.environment";
const read = () => {
  try { return localStorage.getItem(KEY) ?? ""; } catch { return ""; }
};

const EnvironmentContext = createContext<EnvironmentScope>({ env: "", setEnv: () => {}, options: [], total: 0, refresh: () => {} });

export function EnvironmentProvider({ children }: { children: ReactNode }) {
  const [env, setEnvState] = useState(read);
  const [counts, setCounts] = useState<Record<string, number>>({});
  const refresh = useCallback(() => {
    api.systems().then((list) => {
      const next: Record<string, number> = {};
      list.forEach((s) => { next[s.environment] = (next[s.environment] ?? 0) + 1; });
      setCounts(next);
    }).catch(() => {});
  }, []);
  useEffect(() => { refresh(); }, [refresh]);
  const setEnv = useCallback((next: string) => {
    setEnvState(next);
    try { if (next) localStorage.setItem(KEY, next); else localStorage.removeItem(KEY); } catch { /* storage unavailable */ }
  }, []);
  const value = useMemo<EnvironmentScope>(() => {
    const keys = [...ENV_ORDER, ...Object.keys(counts).filter((k) => !(ENV_ORDER as readonly string[]).includes(k))];
    const options = keys.filter((k) => counts[k] || k === env).map((k) => ({ key: k, label: envLabel(k), count: counts[k] ?? 0 }));
    return { env, setEnv, options, total: Object.values(counts).reduce((a, b) => a + b, 0), refresh };
  }, [env, setEnv, counts, refresh]);
  return <EnvironmentContext.Provider value={value}>{children}</EnvironmentContext.Provider>;
}

export const useEnvironment = () => useContext(EnvironmentContext);
