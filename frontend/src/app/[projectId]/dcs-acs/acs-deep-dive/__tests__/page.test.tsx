import { render, screen, fireEvent } from '@testing-library/react';
import ACSDeepDivePage from '../page';

jest.mock('@/lib/useRouteParams', () => ({
  useRouteParams: () => ({ projectId: '77' }),
}));

jest.mock('@/hooks/useApi', () => ({
  useACSOverview: jest.fn(),
  useACSRecommendations: jest.fn(),
}));

const { useACSOverview, useACSRecommendations } = jest.requireMock('@/hooks/useApi');

describe('ACSDeepDivePage filters', () => {
  const baseDate = new Date('2025-09-01T00:00:00Z');

  beforeEach(() => {
    jest.clearAllMocks();

    useACSOverview.mockReturnValue({
      data: {
        readiness: {
          citation_score: 3.5,
          schema_coverage: 0.75,
          llm_txt: true,
          author_markup: false,
        },
        acs_score: 4.2,
        observed_citations: [
          {
            source: 'AI.com',
            title: 'AI Overview',
            lastSeen: new Date(baseDate).toISOString(),
            url: 'https://ai.com/overview',
          },
          {
            source: 'Botpedia',
            title: 'Crawler summary',
            lastSeen: new Date(baseDate).toISOString(),
            url: 'https://botpedia.dev',
          },
        ],
        bot_logs: {
          totals: {
            Perplexity: 15,
            Bing: 6,
          },
        },
      },
      isLoading: false,
      isError: false,
      error: null,
    });

    useACSRecommendations.mockReturnValue({
      data: { recommendations: [] },
      isLoading: false,
      isError: false,
      error: null,
    });
  });

  it('filters observed citations by keyword', () => {
    render(<ACSDeepDivePage />);

    const citations = screen.getAllByText(/https?:\/\//i);
    expect(citations).toHaveLength(2);

    const input = screen.getByPlaceholderText('Filter by source or title');
    fireEvent.change(input, { target: { value: 'bot' } });

    const filtered = screen.getAllByText(/https?:\/\//i);
    expect(filtered).toHaveLength(1);
    expect(filtered[0]).toHaveTextContent('https://botpedia.dev');
  });

  it('changes range filter buttons', () => {
    render(<ACSDeepDivePage />);

    const button7d = screen.getByRole('button', { name: '7d' });
    fireEvent.click(button7d);

    expect(button7d.className).toContain('bg-primary/10');
  });
});
