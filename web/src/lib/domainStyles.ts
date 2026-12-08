export const DOMAIN_COLOR_VAR: Record<string, string> = {
  backend: "var(--domain-backend)",
  data: "var(--domain-data)",
  infra: "var(--domain-infra)",
  perf: "var(--domain-perf)",
  ai: "var(--domain-ai)",
  lang: "var(--domain-lang)",
  frontend: "var(--domain-frontend)",
  eng: "var(--domain-eng)",
};

export function domainColor(domainId: string | undefined): string {
  if (!domainId) return "var(--ink-faint)";
  return DOMAIN_COLOR_VAR[domainId] ?? "var(--ink-faint)";
}

export interface StatusStyle {
  dotClass: string;
  pillClass: string;
  barClass: string;
}

const STATUS_MAP: Record<string, StatusStyle> = {
  正常: {
    dotClass: "bg-status-ok",
    pillClass: "bg-status-ok-soft text-status-ok",
    barClass: "bg-status-ok",
  },
  低频: {
    dotClass: "bg-status-low",
    pillClass: "bg-status-low-soft text-status-low",
    barClass: "bg-status-low",
  },
  疑似停更: {
    dotClass: "bg-status-stale",
    pillClass: "bg-status-stale-soft text-status-stale",
    barClass: "bg-status-stale",
  },
  入口失效: {
    dotClass: "bg-status-down",
    pillClass: "bg-status-down-soft text-status-down",
    barClass: "bg-status-down",
  },
};

export function freshnessStyle(status: string | undefined): StatusStyle {
  if (!status || !STATUS_MAP[status]) {
    return {
      dotClass: "bg-ink-faint",
      pillClass: "bg-surface-subtle text-ink-muted",
      barClass: "bg-ink-faint",
    };
  }
  return STATUS_MAP[status];
}
