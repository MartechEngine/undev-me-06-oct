import React from "react";
import Link from "next/link";

export default function ReportingIndex({ params }: { params: Promise<{ projectId: string }> }) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const { projectId } = (React as any).use(params as any);

  const links = [
    { title: "My Reports", href: `/${projectId}/reporting/my-reports` },
    { title: "Report Templates", href: `/${projectId}/reporting/templates` },
    { title: "Scheduler", href: `/${projectId}/reporting/scheduler` },
    { title: "Exports", href: `/${projectId}/reporting/exports` },
    { title: "Import History", href: `/${projectId}/reporting/import-history` },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-6 rounded-xl">
        <h1 className="text-3xl font-bold text-gradient">Reporting</h1>
        <p className="text-muted-foreground">Create, schedule, and export reports</p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {links.map((l) => (
          <Link key={l.href} href={l.href} className="glass-button rounded-lg border px-4 py-3 text-sm">
            {l.title}
          </Link>
        ))}
      </div>
    </div>
  );
}
