'use client';

import React from 'react';
import { useParams } from 'next/navigation';
import { Clock, Activity, CheckCircle, XCircle, AlertCircle } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useRecentScans } from '@/hooks/useApi';
import type { RecentScanItem } from '@/lib/api';
import Link from 'next/link';

interface ScanStatus {
  status: string;
  icon: React.ReactNode;
  color: string;
}

const getStatusDisplay = (status: string): ScanStatus => {
  switch (status?.toLowerCase()) {
    case 'completed':
      return {
        status: 'Completed',
        icon: <CheckCircle className="h-4 w-4" />,
        color: 'text-green-600'
      };
    case 'failed':
      return {
        status: 'Failed',
        icon: <XCircle className="h-4 w-4" />,
        color: 'text-red-600'
      };
    case 'running':
    case 'running_subtasks':
    case 'aggregating':
      return {
        status: 'Running',
        icon: <Activity className="h-4 w-4 animate-pulse" />,
        color: 'text-blue-600'
      };
    case 'queued':
    case 'reserving_credits':
      return {
        status: 'Queued',
        icon: <Clock className="h-4 w-4" />,
        color: 'text-yellow-600'
      };
    default:
      return {
        status: status || 'Unknown',
        icon: <AlertCircle className="h-4 w-4" />,
        color: 'text-gray-600'
      };
  }
};

const getScanTypeDisplay = (): string => 'Scan';

const formatDate = (dateString: string): string => {
  try {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  } catch {
    return dateString;
  }
};

export default function RecentScansPage() {
  const params = useParams();
  const projectId = parseInt(params.projectId as string);
  
  const { data: scansData, isLoading, error } = useRecentScans(projectId);

  if (isLoading) {
    return (
      <div className="container mx-auto p-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold">Recent Scans</h1>
          <p className="text-muted-foreground">Loading recent scan history...</p>
        </div>
        <div className="grid gap-4">
          {[...Array(3)].map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="p-6">
                <div className="h-4 bg-gray-200 rounded w-1/4 mb-2"></div>
                <div className="h-3 bg-gray-200 rounded w-1/2 mb-4"></div>
                <div className="h-3 bg-gray-200 rounded w-1/3"></div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto p-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold">Recent Scans</h1>
        </div>
        <Card className="border-red-200">
          <CardContent className="p-6">
            <div className="flex items-center gap-2 text-red-600 mb-2">
              <XCircle className="h-5 w-5" />
              <span className="font-medium">Failed to load scans</span>
            </div>
            <p className="text-sm text-muted-foreground">
              {error.message || 'An error occurred while loading recent scans.'}
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const scans: RecentScanItem[] = scansData?.scans || [];

  return (
    <div className="container mx-auto p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold">Recent Scans</h1>
        <p className="text-muted-foreground">
          View and manage your recent scan history
        </p>
      </div>

      {scans.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center">
            <Activity className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
            <h3 className="text-lg font-medium mb-2">No scans yet</h3>
            <p className="text-muted-foreground mb-4">
              Start your first scan to see results here
            </p>
            <Link href={`/${projectId}/dcs-acs/audit-dashboard`}>
              <Button>Start New Scan</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {scans.map((scan: RecentScanItem) => {
            const statusDisplay = getStatusDisplay(scan.status || '');
            const scanTypeDisplay = getScanTypeDisplay();
            
            return (
              <Card key={scan.scan_id} className="hover:shadow-md transition-shadow">
                <CardContent className="p-6">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <h3 className="font-medium text-lg">
                          {scanTypeDisplay}
                        </h3>
                        <div className={`flex items-center gap-1 ${statusDisplay.color}`}>
                          {statusDisplay.icon}
                          <span className="text-sm font-medium">
                            {statusDisplay.status}
                          </span>
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-4 text-sm text-muted-foreground mb-3">
                        <span>ID: {scan.scan_id}</span>
                        {scan.created_at && (
                          <span>Started: {formatDate(scan.created_at)}</span>
                        )}
                        {scan.completed_at && (
                          <span>Completed: {formatDate(scan.completed_at)}</span>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        {typeof scan.dcs_score === 'number' && (
                          <Badge variant="outline">
                            DCS Score: {Math.round(scan.dcs_score)}
                          </Badge>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center gap-2 ml-4">
                      {scan.status === 'completed' && (
                        <Link href={`/${projectId}/dcs-acs/audit-dashboard?scanId=${scan.scan_id}`}>
                          <Button variant="outline" size="sm">
                            View Results
                          </Button>
                        </Link>
                      )}
                      {(scan.status === 'running' || scan.status === 'queued') && (
                        <Link href={`/${projectId}/dcs-acs/audit-dashboard?scanId=${scan.scan_id}`}>
                          <Button variant="outline" size="sm">
                            View Progress
                          </Button>
                        </Link>
                      )}
                      {scan.status === 'failed' && (
                        <Link href={`/${projectId}/dcs-acs/audit-dashboard?scanId=${scan.scan_id}`}>
                          <Button variant="outline" size="sm">
                            View Details
                          </Button>
                        </Link>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      <div className="mt-8 text-center">
        <Link href={`/${projectId}/dcs-acs/audit-dashboard`}>
          <Button>
            <Activity className="h-4 w-4 mr-2" />
            Start New Scan
          </Button>
        </Link>
      </div>
    </div>
  );
}
