// Lightweight localStorage helper for evidence selections
// Keys example: report:evidence:<reportId>, template:evidence:<templateId>

export function getIds(key: string): string[] {
  try {
    const raw = localStorage.getItem(key) || "[]";
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function setIds(key: string, ids: string[]): void {
  try {
    localStorage.setItem(key, JSON.stringify(ids));
  } catch {
    // no-op
  }
}

export function clearIds(key: string): void {
  try {
    localStorage.removeItem(key);
  } catch {
    // no-op
  }
}
