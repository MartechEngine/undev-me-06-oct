import React from 'react';
import { renderWithProviders, screen } from '@/test/test-utils';

// Ensure router params exist for the page
jest.mock('@/lib/useRouteParams', () => ({
  useRouteParams: () => ({ projectId: '101' }),
}));

// Keep light UI mocks so rendering never fails due to styling-only components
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
  Button: ({ children, ...rest }: { children: React.ReactNode } & React.ButtonHTMLAttributes<HTMLButtonElement>) => (
    <button {...rest}>{children}</button>
  ),
}));

jest.mock('@/components/ui/badge', () => ({
  __esModule: true,
  Badge: ({ children }: { children: React.ReactNode }) => <span>{children}</span>,
}));

jest.mock('@/components/ui/progress', () => ({
  __esModule: true,
  Progress: (props: { value?: number; className?: string }) => <div data-progress={props.value} />,
}));

jest.mock('@/components/ui/skeleton', () => ({
  __esModule: true,
  Skeleton: () => <div data-skeleton="true" />,
}));

// Minimal mocks for data hooks so the page can mount
jest.mock('@/hooks/useApi', () => ({
  useVisualHealthSummary: () => ({ data: null, isLoading: false, error: null }),
  useScreenshotSummary: () => ({ data: null, isLoading: false, error: null }),
  useProjectScreenshots: () => ({ data: null, isLoading: false, error: null }),
}));

// Now import the real page
import Page from '../page';

describe('Visual Health Page smoke test', () => {
  it('renders at least the screenshot gallery section or placeholder without crashing', async () => {
    const consoleErr = jest.spyOn(console, 'error').mockImplementation(() => {});

    renderWithProviders(<Page />);

    // Check early header text or gallery section markers
    const possibleMarkers = [
      /Visual Health Check/i,
      /Screenshot Gallery/i,
      /Enter a page ID to preview screenshots\./i,
    ];

    const found = await Promise.any(
      possibleMarkers.map(async (rx) => screen.findByText(rx))
    ).catch(() => null);

    // Print the first error stack if any
    if (!found && consoleErr.mock.calls.length > 0) {
      // eslint-disable-next-line no-console
      console.error('Captured console.error during render:', consoleErr.mock.calls[0][0]);
    }

    expect(found).toBeTruthy();

    consoleErr.mockRestore();
  });
});
