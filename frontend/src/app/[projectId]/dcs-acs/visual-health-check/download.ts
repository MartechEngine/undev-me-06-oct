import type { AxiosInstance } from 'axios';

export type ScreenshotLike = {
  asset_id?: number | string;
  screenshot_id?: number | string;
  url?: string | null;
};

/**
 * Tries to get a signed URL for a screenshot; falls back to direct URL if missing.
 */
export async function downloadScreenshot(
  apiClient: AxiosInstance,
  projectIdNum: number,
  shot: ScreenshotLike
) {
  try {
    const id = shot?.asset_id ?? shot?.screenshot_id;
    if (id && projectIdNum) {
      const resp = await apiClient.get<{ signed_url?: string }>(
        `/api/v1/visual-health/projects/${projectIdNum}/screenshots/${id}/download`
      );
      const url = resp?.data?.signed_url;
      if (typeof url === 'string' && url) {
        const a = document.createElement('a');
        a.href = url;
        a.download = '';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        return;
      }
    }
    if (typeof shot.url === 'string' && shot.url) {
      const a = document.createElement('a');
      a.href = shot.url;
      a.download = '';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }
  } catch {
    if (typeof shot.url === 'string' && shot.url) {
      const a = document.createElement('a');
      a.href = shot.url;
      a.download = '';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }
  }
}
