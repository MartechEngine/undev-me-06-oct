// Minimal client-side validation and sanitization helpers with XSS protection

export function sanitizeText(input: unknown, maxLen = 1000): string {
  const str = String(input ?? '').trim();
  // Remove control characters except newlines and tabs
  const cleaned = str.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '');
  return cleaned.slice(0, Math.max(1, maxLen));
}

export function sanitizeHtml(input: unknown, maxLen = 5000): string {
  const str = String(input ?? '').trim();
  // Basic HTML sanitization without external dependencies
  const sanitized = str
    .replace(/<script[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '')
    .replace(/<style[^<]*(?:(?!<\/style>)<[^<]*)*<\/style>/gi, '')
    .replace(/<iframe[^>]*>.*?<\/iframe>/gi, '')
    .replace(/<object[^>]*>.*?<\/object>/gi, '')
    .replace(/<embed[^>]*>/gi, '')
    .replace(/on\w+\s*=\s*["'][^"']*["']/gi, '')
    .replace(/javascript:/gi, '')
    .replace(/vbscript:/gi, '')
    .replace(/data:(?!image\/)/gi, '');
  return sanitized.slice(0, Math.max(1, maxLen));
}

export function escapeHtml(input: unknown): string {
  const str = String(input ?? '');
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#x27;')
    .replace(/\//g, '&#x2F;');
}

export function sanitizeEmail(input: unknown): string {
  const str = String(input ?? '').trim().toLowerCase();
  // Basic email validation regex (RFC 5322 compliant)
  const emailRegex = /^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$/;
  if (!emailRegex.test(str)) {
    throw new Error('Invalid email format');
  }
  return str.slice(0, 254); // RFC 5321 limit
}

export function sanitizePassword(input: unknown): string {
  const str = String(input ?? '');
  if (str.length < 8) {
    throw new Error('Password must be at least 8 characters long');
  }
  if (str.length > 128) {
    throw new Error('Password must be less than 128 characters long');
  }
  return str;
}

export function sanitizeName(input: unknown): string {
  const str = String(input ?? '').trim();
  // Remove control characters and normalize whitespace
  const cleaned = str.replace(/[\u0000-\u001F\u007F]/g, '').replace(/\s+/g, ' ');
  if (cleaned.length === 0) {
    throw new Error('Name cannot be empty');
  }
  if (cleaned.length > 100) {
    throw new Error('Name must be less than 100 characters long');
  }
  return cleaned;
}

export function isNonEmpty(input: unknown): boolean {
  return String(input ?? '').trim().length > 0;
}

export function isValidURL(value: unknown): boolean {
  if (!isNonEmpty(value)) return false;
  try {
    const u = new URL(String(value));
    return Boolean(u.protocol && u.hostname);
  } catch {
    return false;
  }
}

export function clampNumber(n: unknown, min: number, max: number): number {
  const num = Number(n ?? 0);
  if (Number.isNaN(num)) return min;
  return Math.min(max, Math.max(min, num));
}

// Validation helpers
export function validateRequired<T>(value: T, fieldName: string): T {
  if (!isNonEmpty(value)) {
    throw new Error(`${fieldName} is required`);
  }
  return value;
}

export function validateMinLength(value: string, minLen: number, fieldName: string): string {
  if (value.length < minLen) {
    throw new Error(`${fieldName} must be at least ${minLen} characters long`);
  }
  return value;
}

export function validateMaxLength(value: string, maxLen: number, fieldName: string): string {
  if (value.length > maxLen) {
    throw new Error(`${fieldName} must be less than ${maxLen} characters long`);
  }
  return value;
}
