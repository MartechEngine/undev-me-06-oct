import React from 'react';
import { renderWithProviders, screen, fireEvent, waitFor } from '@/test/test-utils';
import VisualHealthPage from '../page';

// Provide projectId via useRouteParams
jest.mock('@/lib/useRouteParams', () => ({
  useRouteParams: () => ({ projectId: '101' }),
}));

// Minimal mocks for UI primitives
jest.mock('@/components/common/PageTitle', () => ({
  __esModule: true,
  default: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

jest.mock('@/components/ui/card', () => ({
  __esModule: true,
  Card: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  CardContent: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  CardHeader: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  CardTitle: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  CardDescription: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
}));

jest.mock('@/components/ui/input', () => ({
  __esModule: true,
  Input: (props: React.InputHTMLAttributes<HTMLInputElement>) => <input {...props} />,
}));

jest.mock('@/components/ui/button', () => ({
  __esModule: true,
  Button: ({ children, asChild: _asChild, ...rest }: { children: React.ReactNode; asChild?: boolean } & React.ButtonHTMLAttributes<HTMLButtonElement>) => (
    <button {...rest}>{children}</button>
  ),
}));

jest.mock('@/components/ui/badge', () => ({
  __esModule: true,
  Badge: ({ children }: { children: React.ReactNode }) => <span>{children}</span>,
}));

jest.mock('@/components/ui/progress', () => ({
  __esModule: true,
  Progress: (props: { value?: number }) => <div data-progress={props.value} />,
}));

jest.mock('@/components/ui/skeleton', () => ({
  __esModule: true,
  Skeleton: () => <div data-skeleton="true" />,
}));

// Mock data hooks to control state
jest.mock('@/hooks/useApi', () => ({
  useVisualHealthSummary: jest.fn(() => ({
    data: null,
    isLoading: false,
    error: null,
  })),
  useScreenshotSummary: jest.fn(() => ({
    data: {
      total_pages: 1,
      screenshots_available: 1,
      ai_insights_generated: 0,
      storage_used: '1 MB',
      last_updated: new Date().toISOString(),
    },
    isLoading: false,
    error: null,
  })),
  useProjectScreenshots: jest.fn((projectId: number, pageId?: number) => {
    if (pageId === 42) {
      return {
        data: {
          page_id: 42,
          url: 'https://site.example/page',
          screenshots: [
            {
              asset_id: 999,
              url: 'https://example.com/fallback.png',
              timestamp: new Date().toISOString(),
              device_type: 'desktop',
            },
          ],
        },
        isLoading: false,
        error: null,
      };
    }
    return {
      data: null,
      isLoading: false,
      error: null,
    };
  }),
}));

// Spy on download helper
jest.mock('../download', () => ({
  downloadScreenshot: jest.fn(),
}));

import { downloadScreenshot } from '../download';
import { useProjectScreenshots } from '@/hooks/useApi';

const typedUseProjectScreenshots = useProjectScreenshots as jest.Mock;

function typePageId(value: string) {
  const input = screen.getByPlaceholderText('Enter page ID');
  fireEvent.change(input, { target: { value } });
}

describe('VisualHealthPage integration', () => {
  it('loads screenshots when a page ID is entered and triggers download helper', async () => {
    const downloadSpy = downloadScreenshot as jest.Mock;
    downloadSpy.mockResolvedValue(undefined);

    renderWithProviders(<VisualHealthPage />);

    // Initially no screenshot cards or download button
    expect(screen.queryByText(/Download/i)).toBeNull();

    typePageId('42');
    fireEvent.click(screen.getByRole('button', { name: /load screenshots/i }));

    await screen.findByRole('button', { name: /download/i });

    fireEvent.click(screen.getByRole('button', { name: /download/i }));

    await waitFor(() => {
      expect(downloadSpy).toHaveBeenCalledWith(expect.anything(), 101, expect.objectContaining({ asset_id: 999 }));
    });

    // Ensure hook switched to the populated branch
    expect(typedUseProjectScreenshots).toHaveBeenCalledWith(101, 42, expect.anything());
  });
});
