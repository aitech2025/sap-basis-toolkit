import { Check, ChevronDown, Layers } from "lucide-react";
import { cn } from "../lib/utils";
import { envLabel, envStyle, useEnvironment } from "../lib/environment";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger,
} from "./ui/dropdown-menu";

/** Environment code in the environment's colour (PRD red, QAS amber, DEV blue ...). */
export function EnvBadge({ env, full = false, className }: { env: string | null | undefined; full?: boolean; className?: string }) {
  if (!env) return null;
  return (
    <span style={envStyle(env)} title={full ? undefined : envLabel(env)}
      className={cn("inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-[hsl(var(--env)/0.12)] px-1.5 py-0.5 text-[11px] font-bold leading-none text-[hsl(var(--env))] ring-1 ring-inset ring-[hsl(var(--env)/0.3)]",
        full && "rounded-full px-2.5 py-1 text-xs", className)}>
      <span className="font-mono">{env}</span>{full && <span className="font-semibold">{envLabel(env)}</span>}
    </span>
  );
}

const Dot = ({ env }: { env: string }) => (
  <span style={envStyle(env)} className="h-2.5 w-2.5 shrink-0 rounded-full bg-[hsl(var(--env))]" aria-hidden="true" />
);

/** Top-bar switcher: which environment every monitoring page shows. */
export function EnvironmentSwitcher() {
  const { env, setEnv, options, total, refresh } = useEnvironment();
  return (
    <DropdownMenu onOpenChange={(open) => open && refresh()}>
      <DropdownMenuTrigger asChild>
        <button type="button" style={env ? envStyle(env) : undefined} aria-label={`Environment: ${envLabel(env)}. Change environment`}
          className={cn("flex h-11 items-center gap-2 rounded-full px-3 text-sm font-semibold outline-none transition-colors focus-visible:ring-2 focus-visible:ring-ring sm:px-4",
            env ? "bg-[hsl(var(--env)/0.12)] text-[hsl(var(--env))] ring-1 ring-inset ring-[hsl(var(--env)/0.35)] hover:bg-[hsl(var(--env)/0.18)]"
                : "bg-surface text-foreground hover:bg-muted")}>
          {env ? <Dot env={env} /> : <Layers className="h-4 w-4 text-muted-foreground" aria-hidden="true" />}
          <span className="hidden sm:inline">{envLabel(env)}</span>
          <span className="font-mono sm:hidden">{env || "All"}</span>
          <ChevronDown className="h-4 w-4 opacity-60" aria-hidden="true" />
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-64">
        <DropdownMenuLabel className="text-xs font-medium text-muted-foreground">Show systems of</DropdownMenuLabel>
        <DropdownMenuItem onSelect={() => setEnv("")} aria-current={env === "" ? "true" : undefined}>
          <Layers className="text-muted-foreground" />
          <span>All environments</span>
          <span className="ml-auto flex items-center gap-2 text-xs tabular-nums text-muted-foreground">{total}{env === "" && <Check className="h-4 w-4 text-foreground" />}</span>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        {options.map((o) => (
          <DropdownMenuItem key={o.key} onSelect={() => setEnv(o.key)} aria-current={env === o.key ? "true" : undefined}>
            <Dot env={o.key} />
            <span>{o.label}</span>
            <span className="font-mono text-[11px] text-muted-foreground">{o.key}</span>
            <span className="ml-auto flex items-center gap-2 text-xs tabular-nums text-muted-foreground">{o.count}{env === o.key && <Check className="h-4 w-4 text-foreground" />}</span>
          </DropdownMenuItem>
        ))}
        {!options.length && <p className="px-2 py-1.5 text-xs text-muted-foreground">No systems registered yet.</p>}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/** Coloured strip across the top of the page while one environment is selected, so the scope is never missed. */
export function EnvironmentBar() {
  const { env } = useEnvironment();
  if (!env) return null;
  return <div style={envStyle(env)} className="h-1 w-full bg-[hsl(var(--env))]" role="presentation" />;
}

/** Shown on a system page when the system is outside the selected environment. */
export function OutOfScopeNotice({ sid, environment }: { sid: string; environment: string }) {
  const { env, setEnv } = useEnvironment();
  if (!env || env === environment) return null;
  return (
    <div className="banner info flex flex-wrap items-center gap-x-3 gap-y-2" role="status">
      <span>
        {sid} is a <strong>{envLabel(environment)}</strong> system, outside the environment you are viewing ({envLabel(env)}).
      </span>
      <span className="ml-auto flex gap-2">
        <button type="button" className="btn small" onClick={() => setEnv(environment)}>Switch to {envLabel(environment)}</button>
        <button type="button" className="btn small" onClick={() => setEnv("")}>All environments</button>
      </span>
    </div>
  );
}
