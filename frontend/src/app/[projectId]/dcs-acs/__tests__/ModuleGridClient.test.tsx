import { render, screen, within } from '@testing-library/react';
import ModuleGridClient from '../ModuleGridClient';
import { useQuery } from '@tanstack/react-query';

jest.mock('@tanstack/react-query', () => ({
  useQuery: jest.fn(),
}));

const useQueryMock = useQuery as unknown as jest.Mock;

describe('ModuleGridClient module gating', () => {
  beforeEach(() => {
    useQueryMock.mockReset();
  });

  it('shows open link when modules are enabled', () => {
    useQueryMock.mockReturnValue({
      data: { settings: { modules: {} } },
    });

    render(<ModuleGridClient projectId="55" />);

    const card = screen.getByText('Visual Health Check').closest('.glass-card');
    expect(card).not.toBeNull();
    if (!card) throw new Error('Visual Health card not found');

    expect(within(card as HTMLElement).getByRole('link', { name: /open/i })).toBeInTheDocument();
  });

  it('shows disabled state when visual health flag is false', () => {
    useQueryMock.mockReturnValue({
      data: { settings: { modules: { visual_health: false } } },
    });

    render(<ModuleGridClient projectId="55" />);

    const card = screen.getByText('Visual Health Check').closest('.glass-card');
    expect(card).not.toBeNull();
    if (!card) throw new Error('Visual Health card not found');

    expect(within(card as HTMLElement).getByText('Disabled by project settings')).toBeInTheDocument();
  });

  it('replaces AI summary availability based on ai_summary flag', () => {
    useQueryMock.mockReturnValue({
      data: { settings: { modules: { ai_summary: false } } },
    });

    render(<ModuleGridClient projectId="55" />);

    const card = screen.getByText('AI Summary').closest('.glass-card');
    expect(card).not.toBeNull();
    if (!card) throw new Error('AI Summary card not found');

    expect(within(card as HTMLElement).getByText('Disabled by project settings')).toBeInTheDocument();
  });
});
