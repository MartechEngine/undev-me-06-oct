import React, { Suspense } from "react";
import PageTitle from "@/components/common/PageTitle";
import ModuleGridClient from "./ModuleGridClient";

export default function DCSACSIndex({ params }: { params: Promise<{ projectId: string }> }) {
  return (
    <Suspense fallback={<div className="p-6">Loading modules…</div>}>
      <PageContent params={params} />
    </Suspense>
  );
}

function PageContent({ params }: { params: Promise<{ projectId: string }> }) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const { projectId } = (React as any).use(params as any);

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-6 rounded-xl">
        <PageTitle subtitle="Digital Command Score and AI Citation Score tools">DCS & ACS</PageTitle>
      </div>
      <ModuleGridClient projectId={projectId} />
    </div>
  );
}
