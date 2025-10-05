import React from "react";
import { AppHeader } from "@/components/layout/AppHeader";
import { Sidebar } from "@/components/layout/Sidebar";
import GlobalAIAssistant from "@/components/global/GlobalAIAssistant";

export default function ProjectLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ projectId: string }>;
}) {
  // Unwrap params Promise (Next.js 15)
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const { projectId } = (React as any).use(params as any);
  return (
    <div className="min-h-screen w-full flex">
      <aside className="hidden md:block border-r">
        <Sidebar projectId={projectId} />
      </aside>
      <div className="flex-1 flex flex-col min-w-0">
        <AppHeader projectId={projectId} />
        <main className="flex-1 p-4 md:p-6 lg:p-8">
          {children}
        </main>
        {/* Global AI Assistant: floating launcher + slide-in panel, available across all project pages */}
        <GlobalAIAssistant />
      </div>
    </div>
  );
}
