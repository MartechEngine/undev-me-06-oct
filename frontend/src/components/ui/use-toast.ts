import * as React from "react";

export type ToastVariant = "default" | "destructive";

export type ToastRecord = {
  id: string;
  title?: string;
  description?: string;
  action?: React.ReactNode;
  variant?: ToastVariant;
  duration?: number;
};

type ToastStore = {
  toasts: ToastRecord[];
  add: (t: Omit<ToastRecord, "id">) => string;
  dismiss: (id?: string) => void;
  subscribe: (cb: (toasts: ToastRecord[]) => void) => () => void;
};

const listeners = new Set<(toasts: ToastRecord[]) => void>();
let memory: ToastRecord[] = [];

const notify = () => {
  for (const l of listeners) l(memory);
};

const store: ToastStore = {
  get toasts() {
    return memory;
  },
  add(t) {
    const id = Math.random().toString(36).slice(2);
    memory = [...memory, { id, ...t }];
    notify();
    if (t.duration && t.duration > 0) {
      setTimeout(() => {
        store.dismiss(id);
      }, t.duration);
    }
    return id;
  },
  dismiss(id) {
    if (id) memory = memory.filter((x) => x.id !== id);
    else memory = [];
    notify();
  },
  subscribe(cb) {
    listeners.add(cb);
    cb(memory);
    return () => listeners.delete(cb);
  },
};

export function useToast() {
  const [toasts, setToasts] = React.useState<ToastRecord[]>(store.toasts);

  React.useEffect(() => store.subscribe(setToasts), []);

  return {
    toasts,
    toast: (t: Omit<ToastRecord, "id">) => store.add(t),
    dismiss: (id?: string) => store.dismiss(id),
  };
}

export const toast = (t: Omit<ToastRecord, "id">) => store.add(t);

