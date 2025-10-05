import { downloadScreenshot, type ScreenshotLike } from '../download';
import type { AxiosInstance } from 'axios';

describe('downloadScreenshot helper', () => {
  let originalCreate: typeof document.createElement;
  let appendSpy: jest.SpyInstance;
  let removeSpy: jest.SpyInstance;
  let clicks: HTMLAnchorElement[];

  beforeEach(() => {
    clicks = [];
    originalCreate = document.createElement.bind(document);
    jest.spyOn(document, 'createElement').mockImplementation((tagName: string) => {
      const el = originalCreate(tagName);
      if (tagName === 'a') {
        const anchor = el as HTMLAnchorElement;
        anchor.click = jest.fn(() => clicks.push(anchor));
      }
      return el;
    });
    appendSpy = jest.spyOn(document.body, 'appendChild').mockImplementation((n: Node) => n);
    removeSpy = jest.spyOn(document.body, 'removeChild').mockImplementation((n: Node) => n);
  });

  afterEach(() => {
    (document.createElement as unknown as jest.SpyInstance).mockRestore?.();
    appendSpy.mockRestore();
    removeSpy.mockRestore();
  });

  it('uses signed URL when available', async () => {
    const mockClient = {
      get: jest.fn().mockResolvedValue({ data: { signed_url: 'https://signed.example/url' } }),
    } as unknown as AxiosInstance;

    const shot: ScreenshotLike = { asset_id: 999, url: 'https://example.com/fallback.png' };

    await downloadScreenshot(mockClient, 101, shot);

    expect(mockClient.get).toHaveBeenCalledWith('/api/v1/visual-health/projects/101/screenshots/999/download');
    expect(clicks).toHaveLength(1);
    expect(clicks[0].href).toBe('https://signed.example/url');
    expect(appendSpy).toHaveBeenCalled();
    expect(removeSpy).toHaveBeenCalled();
  });

  it('falls back to direct URL when signed URL is missing', async () => {
    const mockClient = {
      get: jest.fn().mockResolvedValue({ data: {} }),
    } as unknown as AxiosInstance;

    const shot: ScreenshotLike = { asset_id: 999, url: 'https://example.com/fallback.png' };

    await downloadScreenshot(mockClient, 101, shot);

    expect(mockClient.get).toHaveBeenCalledWith('/api/v1/visual-health/projects/101/screenshots/999/download');
    expect(clicks).toHaveLength(1);
    expect(clicks[0].href).toBe('https://example.com/fallback.png');
  });

  it('falls back to direct URL when API throws', async () => {
    const mockClient = {
      get: jest.fn().mockRejectedValue(new Error('boom')),
    } as unknown as AxiosInstance;

    const shot: ScreenshotLike = { screenshot_id: 111, url: 'https://example.com/fallback.png' };

    await downloadScreenshot(mockClient, 101, shot);

    expect(mockClient.get).toHaveBeenCalledWith('/api/v1/visual-health/projects/101/screenshots/111/download');
    expect(clicks).toHaveLength(1);
    expect(clicks[0].href).toBe('https://example.com/fallback.png');
  });
});

