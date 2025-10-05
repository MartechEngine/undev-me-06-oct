'use client';

import React from 'react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { sanitizeEmail, sanitizeName, sanitizePassword } from '@/lib/validation';

interface SanitizedInputProps {
  id: string;
  label: string;
  type: 'email' | 'text' | 'password' | 'name';
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  required?: boolean;
  className?: string;
  error?: string;
  disabled?: boolean;
}

export function SanitizedInput({
  id,
  label,
  type,
  value,
  onChange,
  placeholder,
  required,
  className,
  error,
  disabled
}: SanitizedInputProps) {
  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    // IMPORTANT: Be permissive while typing. Do not hard validate on each keystroke
    // or the field will appear "not typeable" until the whole value is valid.
    let sanitizedValue = e.target.value;

    switch (type) {
      case 'email': {
        // Allow incremental typing: lower-case, trim, and length limit only
        sanitizedValue = String(sanitizedValue).toLowerCase().trim().slice(0, 254);
        break;
      }
      case 'name': {
        // Light cleanup: remove control chars, normalize spaces, length limit
        const str = String(sanitizedValue);
        sanitizedValue = str.replace(/[\u0000-\u001F\u007F]/g, '').replace(/\s+/g, ' ').slice(0, 100);
        break;
      }
      case 'password': {
        // Allow any characters up to 128 while typing; enforce strength/length on submit
        sanitizedValue = String(sanitizedValue).slice(0, 128);
        break;
      }
      default: {
        // Generic text: trim and length limit
        sanitizedValue = String(sanitizedValue).trim().slice(0, 1000);
      }
    }

    onChange(sanitizedValue);
  };

  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        type={type === 'name' ? 'text' : type}
        placeholder={placeholder}
        value={value}
        onChange={handleChange}
        required={required}
        className={className}
        disabled={disabled}
      />
      {error && (
        <div className="text-sm text-destructive">{error}</div>
      )}
    </div>
  );
}

interface SanitizedFormProps {
  children: React.ReactNode;
  onSubmit: (e: React.FormEvent) => void;
  className?: string;
}

export function SanitizedForm({ children, onSubmit, className }: SanitizedFormProps) {
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(e);
  };

  return (
    <form onSubmit={handleSubmit} className={className}>
      {children}
    </form>
  );
}
