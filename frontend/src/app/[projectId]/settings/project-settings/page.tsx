'use client';

import { useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';

export default function LegacyProjectSettingsRedirect() {
  const { projectId } = useParams<{ projectId: string }>();
  const router = useRouter();

  useEffect(() => {
    if (projectId) {
      router.replace(`/${projectId}/project/settings`);
    }
  }, [projectId, router]);

  return null;
}
