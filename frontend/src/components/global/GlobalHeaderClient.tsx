"use client";

import React from "react";
import GlobalHeader from "./GlobalHeader";

// Prevents SSR rendering by waiting until after mount
export default function GlobalHeaderClient() {
  const [mounted, setMounted] = React.useState(false);
  React.useEffect(() => setMounted(true), []);
  if (!mounted) return null;
  return <GlobalHeader />;
}
