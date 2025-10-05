'use client';

import React from 'react';
import ProjectSettings from '@/components/settings/ProjectSettings';
import { Card, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Building2 } from 'lucide-react';
import ProjectSwitcher from '@/components/layout/ProjectSwitcher';
import { useParams } from 'next/navigation';

export default function ProjectSettingsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  return (
    <div className="space-y-6 animate-fade-in">
      <Card className="glass-card">
        <CardHeader>
          <div className="flex items-center gap-3">
            <Building2 className="h-8 w-8 text-primary" />
            <div>
              <CardTitle className="text-3xl">Project Settings</CardTitle>
              <CardDescription>Manage name, primary domain, and project-specific configuration</CardDescription>
            </div>
            <div className="ml-auto">
              <ProjectSwitcher projectId={projectId} />
            </div>
          </div>
        </CardHeader>
      </Card>

      <ProjectSettings />
    </div>
  );
}
