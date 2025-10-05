'use client';

import React from "react";
import Link from "next/link";
import {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import DcsAcsSubnav from "@/components/dcs-acs/Subnav";
import { ScanContextProvider } from "@/app/[projectId]/dcs-acs/ScanContext";
import { ScanSwitcher } from "@/app/[projectId]/dcs-acs/ScanSwitcher";

interface LayoutProps {
  children: React.ReactNode;
  params: Promise<{ projectId: string }>;
}

export default function DcsAcsLayout({ children, params }: LayoutProps) {
  // Next.js 15 pattern: unwrap params Promise via React.use
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const { projectId } = (React as any).use(params as any) as { projectId: string };

  return (
    <ScanContextProvider>
    <div className="space-y-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href="/projects">Projects</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbLink asChild>
              <Link href={`/${projectId}/dashboard`}>Project Dashboard</Link>
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem>
            <BreadcrumbPage>DCS &amp; ACS</BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <div className="glass-card border border-white/10 rounded-xl p-4 flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <DcsAcsSubnav />
        <ScanSwitcher />
      </div>

      <section className="space-y-4">{children}</section>
    </div>
    </ScanContextProvider>
  );
}
