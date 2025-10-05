import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import AuditDashboard from '../page';

jest.mock('next/navigation', () => ({
  useRouter: () => ({ push: jest.fn() }),
}));

jest.mock('@/components/evidence/useEvidenceDrawer', () => ({
  useEvidenceDrawer: () => ({ open: jest.fn() }),
}));

jest.mock('@/components/ui/use-toast', () => ({
  useToast: () => ({ toast: jest.fn() }),
}));

jest.mock('@/hooks/useProjects', () => ({
  usePrimaryDomain: jest.fn(() => 'example.com'),
  useProjectDomains: jest.fn(() => ({ data: [{ id: 1, domain: 'example.com', is_primary: true }] })),
}));

jest.mock('@/lib/useRouteParams', () => ({
  useRouteParams: () => ({ projectId: '101' }),
}));

jest.mock('@/hooks/useApi', () => ({
  useLatestScanSummary: jest.fn(() => ({
    data: {
      scan_id: 'scan-1',
      status: 'completed',
      dcs_scores: { overall_score: 80, trend: 'up', pillars: [] },
      cost_summary: { credits_spent: 23 },
    },
    isLoading: false,
    isError: false,
    error: null,
  })),
  useLatestDCSIssues: jest.fn(() => ({
    data: { issues: [] },
    isLoading: false,
    isError: false,
    error: null,
  })),
  useCreateScan: jest.fn(() => ({ mutateAsync: jest.fn(), isPending: false })),
  useIssueEvidence: jest.fn(() => ({ mutateAsync: jest.fn(), isPending: false })),
  useACSOverview: jest.fn(() => ({ data: null, isLoading: false, isError: false })),
  useACSRecommendations: jest.fn(() => ({ data: { recommendations: [] }, isLoading: false, isError: false })),
  useRecentScans: jest.fn(() => ({ data: { scans: [] }, isLoading: false, isError: false, error: null, refetch: jest.fn() })),
  useCancelScan: jest.fn(() => ({ mutateAsync: jest.fn() })),
  useBudgetReservations: jest.fn(() => ({ data: [], isLoading: false })),
  useVirtualizedIssues: jest.fn(() => ({ data: { issues: [] }, isLoading: false })),
}));

jest.mock('@tanstack/react-query', () => {
  const actual = jest.requireActual('@tanstack/react-query');
  return {
    ...actual,
    useQuery: jest.fn((config: { queryKey: unknown[] }) => {
      const key = JSON.stringify(config.queryKey);
      if (key.includes('"budget-estimate"') && key.includes('"quick"')) {
        return { data: { estimated_credits: 12 }, isLoading: false, isError: false, error: null };
      }
      if (key.includes('"budget-estimate"') && key.includes('"comprehensive"')) {
        return { data: { estimated_credits: 34 }, isLoading: false, isError: false, error: null };
      }
      return { data: undefined, isLoading: false, isError: false, error: null };
    }),
  };
});

describe('AuditDashboard budget estimates', () => {
  it('renders quick and deep audit credit estimates', () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuditDashboard />
      </QueryClientProvider>
    );

    expect(screen.getByText(/Quick audit estimate:/i)).toHaveTextContent('12');
    expect(screen.getByText(/Deep audit estimate:/i)).toHaveTextContent('34');
  });
});
