'use client';

import React, { useEffect } from 'react';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import PageTitle from '@/components/common/PageTitle';

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error('DCS/ACS segment error:', error);
  }, [error]);

  return (
    <div className="space-y-6">
      <PageTitle subtitle="We hit a snag while loading audit data">DCS & ACS</PageTitle>
      <Alert variant="destructive" className="border-destructive/40">
        <AlertTitle>Something went wrong</AlertTitle>
        <AlertDescription>
          {error?.message || 'Unexpected error occurred while rendering this page.'}
          {error?.digest && (
            <span className="block text-xs text-muted-foreground mt-1">Ref: {error.digest}</span>
          )}
        </AlertDescription>
      </Alert>
      <div className="flex gap-2">
        <Button onClick={() => reset()} className="bg-primary hover:bg-primary/90">Try again</Button>
        <Button variant="outline" onClick={() => (typeof window !== 'undefined' && window.location.reload())}>
          Reload
        </Button>
      </div>
    </div>
  );
}
