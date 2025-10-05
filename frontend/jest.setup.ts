import '@testing-library/jest-dom';
import React from 'react';
// eslint-disable-next-line @typescript-eslint/no-explicit-any
declare const jest: any;
jest.mock('next/image', () => ({
  __esModule: true,
  default: ({ src, alt, fill: _fill, unoptimized: _unoptimized, ...rest }: { src?: string; alt?: string; fill?: boolean; unoptimized?: boolean; [key: string]: unknown }) =>
    React.createElement('img', {
      src: typeof src === 'string' ? src : '',
      alt,
      ...rest,
    }),
}));

jest.mock('next/link', () => ({
  __esModule: true,
  default: ({ href, children, ...rest }: { href: string; children: React.ReactNode; [key: string]: unknown }) =>
    React.createElement('a', { href, ...rest }, children),
}));

// Replace lucide-react icons with simple spans to reduce DOM complexity in tests
jest.mock('lucide-react', () => {
  const ProxyIcon = (name: string) => (props: Record<string, unknown>) =>
    React.createElement('span', { 'data-icon': name, ...props });
  return new Proxy({}, {
    get: (_target, prop: string) => ProxyIcon(prop),
  });
});

// App-router hooks mock
jest.mock('next/navigation', () => ({
  __esModule: true,
  useRouter: () => ({ push: jest.fn(), replace: jest.fn(), back: jest.fn() }),
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({}),
  usePathname: () => '/',
}));

// Polyfill URL blob helpers for JSDOM so download tests can run
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const gAny: any = global;
if (!('URL' in gAny)) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  (gAny as any).URL = {};
}
try {
  if (!('createObjectURL' in URL)) {
    Object.defineProperty(URL, 'createObjectURL', { writable: true, value: jest.fn(() => 'blob:mock') });
  }
  if (!('revokeObjectURL' in URL)) {
    Object.defineProperty(URL, 'revokeObjectURL', { writable: true, value: jest.fn() });
  }
} catch {
  // ignore if URL is not configurable in this environment
}
