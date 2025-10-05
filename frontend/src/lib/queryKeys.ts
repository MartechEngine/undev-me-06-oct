// Centralized React Query key factories
export const queryKeys = {
  credits: {
    root: ['credits'] as const,
    balance: ['credits', 'balance'] as const,
    ledger: (params: { skip: number; limit: number }) => ['credits', 'ledger', params] as const,
  },
  scans: {
    recent: (projectId: number) => ['scans', 'recent', projectId] as const,
    status: (projectId: number, scanId: string | number) => ['scan-status', projectId, scanId] as const,
  },
  dcs: {
    summaryLatest: (projectId: number) => ['dcs', 'summary', 'latest', projectId] as const,
    visualHealth: (projectId: number) => ['dcs', 'visual-health', 'summary', projectId] as const,
  },
  rankTracker: {
    stats: (projectId: number) => ['rank-tracker', 'stats', projectId] as const,
  },
  budgets: {
    estimate: (projectId: number, type: string) => ['budget-estimate', projectId, type] as const,
  },
  projects: {
    list: (includeArchived = false) => ['projects', { includeArchived }] as const,
    detail: (projectId: number) => ['projects', projectId] as const,
    settings: (projectId: number) => ['projects', 'settings', projectId] as const,
    domains: (projectId: number) => ['projects', projectId, 'domains'] as const,
    domainValidationLatest: (projectId: number) => ['projects', projectId, 'domain-validation', 'latest'] as const,
  },
};
