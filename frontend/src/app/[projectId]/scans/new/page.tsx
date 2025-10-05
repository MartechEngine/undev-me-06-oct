'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Search, Zap, Globe, FileText } from 'lucide-react';
import { useParams } from 'next/navigation';
import { api } from '@/lib/api';
import { useProjectId } from '@/lib/useRouteParams';
import { useToast } from '@/components/ui/use-toast';
import { useCreditBalance, useDevStatus } from '@/hooks/useApi';
import { usePrimaryDomain } from '@/hooks/useProjects';

const scanTypes = [
  {
    id: 'full_audit',
    name: 'Full Site Audit',
    description: 'Comprehensive analysis of technical SEO, content, and performance',
    icon: Search,
    credits: 50,
    duration: '15-30 minutes',
  },
  {
    id: 'technical_seo',
    name: 'Technical SEO Check',
    description: 'Focus on crawlability, indexability, and technical issues',
    icon: Zap,
    credits: 25,
    duration: '5-10 minutes',
  },
  {
    id: 'content_analysis',
    name: 'Content Analysis',
    description: 'Analyze content quality, keywords, and optimization opportunities',
    icon: FileText,
    credits: 30,
    duration: '10-15 minutes',
  },
  {
    id: 'performance_audit',
    name: 'Performance Audit',
    description: 'Core Web Vitals, page speed, and user experience metrics',
    icon: Globe,
    credits: 20,
    duration: '5-10 minutes',
  },
];

export default function NewScanPage() {
  const [selectedScanType, setSelectedScanType] = useState('');
  const [target, setTarget] = useState('');
  const [notes, setNotes] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const router = useRouter();
  const { projectId } = useParams<{ projectId: string }>();
  const pidNum = useProjectId() || Number(projectId) || 0;
  const { toast } = useToast();
  const creditBalance = useCreditBalance();
  const dev = useDevStatus();
  const primaryDomain = usePrimaryDomain(pidNum);

  // Prefill target with primary domain when available
  useEffect(() => {
    if (!target && primaryDomain) {
      // Prefer a URL-like prefill for clarity
      const urlish = primaryDomain.startsWith('http') ? primaryDomain : `https://${primaryDomain}`;
      setTarget(urlish);
    }
  }, [primaryDomain, target]);

  const selectedType = scanTypes.find(type => type.id === selectedScanType);

  const handleStartScan = async () => {
    if (!selectedScanType || !target) return;

    setIsLoading(true);
    try {
      // Map FE scan types to backend ScanType enum values
      const mapScanTypeToBackend = (id: string): string => {
        switch (id) {
          case 'full_audit':
            return 'complete_scan';
          case 'performance_audit':
            return 'pagespeed';
          case 'technical_seo':
            return 'crawl';
          case 'content_analysis':
            return 'serp';
          default:
            return 'complete_scan';
        }
      };

      const pid = pidNum;
      const scan_type = mapScanTypeToBackend(selectedScanType);
      const res = await api.scans.create(pid, scan_type, target);
      const scanId = res.data.scan_id;
      // Notify and redirect to scan detail page to show progress
      toast({ title: 'Scan started', description: `Scan ID: ${scanId}` });
      router.push(`/${projectId}/scans/${scanId}`);
    } catch (error) {
      console.error('Failed to start scan:', error);
      const message = error instanceof Error ? error.message : 'Failed to start scan';
      toast({ title: 'Error', description: message, variant: 'destructive' });
      setIsLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">New Scan</h1>
        <p className="text-muted-foreground">
          Start a comprehensive SEO analysis of your website
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Scan Configuration */}
        <div className="lg:col-span-2 space-y-6">
          {/* Scan Type Selection */}
          <Card>
            <CardHeader>
              <CardTitle>Select Scan Type</CardTitle>
              <CardDescription>
                Choose the type of analysis you want to perform
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {scanTypes.map((type) => {
                const Icon = type.icon;
                const isSelected = selectedScanType === type.id;
                
                return (
                  <div
                    key={type.id}
                    className={`p-4 rounded-lg border cursor-pointer transition-colors ${
                      isSelected ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'
                    }`}
                    onClick={() => setSelectedScanType(type.id)}
                  >
                    <div className="flex items-start space-x-3">
                      <Icon className={`h-5 w-5 mt-1 ${isSelected ? 'text-primary' : 'text-muted-foreground'}`} />
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <h3 className="font-medium">{type.name}</h3>
                          <div className="flex items-center space-x-2">
                            <Badge variant="secondary">{type.credits} credits</Badge>
                            <Badge variant="outline">{type.duration}</Badge>
                          </div>
                        </div>
                        <p className="text-sm text-muted-foreground mt-1">
                          {type.description}
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </CardContent>
          </Card>

          {/* Target Configuration */}
          <Card>
            <CardHeader>
              <CardTitle>Target Configuration</CardTitle>
              <CardDescription>
                Specify what you want to analyze
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="target">Website URL or Domain</Label>
                <Input
                  id="target"
                  placeholder="https://example.com"
                  value={target}
                  onChange={(e) => setTarget(e.target.value)}
                />
                <div className="text-xs text-muted-foreground">
                  Need to change your project domains?{' '}
                  <Link href={`/${projectId}/settings/project-settings#domains`} className="underline text-primary">
                    Manage domains
                  </Link>
                </div>
              </div>
              
              <div className="space-y-2">
                <Label htmlFor="notes">Notes (Optional)</Label>
                <Textarea
                  id="notes"
                  placeholder="Add any specific notes or areas of focus for this scan..."
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  rows={3}
                />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Scan Summary */}
        <div>
          <Card>
            <CardHeader>
              <CardTitle>Scan Summary</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {selectedType ? (
                <>
                  <div className="flex items-center space-x-2">
                    <selectedType.icon className="h-4 w-4 text-primary" />
                    <span className="font-medium">{selectedType.name}</span>
                  </div>
                  
                  <Separator />
                  
                  <div className="space-y-3 text-sm">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Credits Required:</span>
                      <Badge variant="secondary">{selectedType.credits}</Badge>
                    </div>
                    <p className="text-xs text-muted-foreground -mt-1">
                      Estimate pending: final credits are computed by the orchestrator at runtime.
                    </p>
                    
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Estimated Duration:</span>
                      <span>{selectedType.duration}</span>
                    </div>

                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Available Credits:</span>
                      <Badge variant="outline">{creditBalance.data?.balance ?? '—'}</Badge>
                    </div>
                    {typeof creditBalance.data?.balance === 'number' && creditBalance.data.balance < (selectedType.credits || 0) && (
                      <p className="text-xs text-muted-foreground">
                        Insufficient credits for this run. {dev.data?.environment?.dev_mode ? 'DEV mode is enabled; scans may proceed without credits in development.' : 'Please add credits to proceed.'}
                      </p>
                    )}
                    
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Target:</span>
                      <span className="truncate ml-2">{target || 'Not specified'}</span>
                    </div>
                  </div>
                  
                  <Separator />
                  
                  <Button 
                    className="w-full" 
                    onClick={handleStartScan}
                    disabled={!target || isLoading}
                  >
                    {isLoading ? 'Starting Scan...' : 'Start Scan'}
                  </Button>
                </>
              ) : (
                <div className="text-center py-8">
                  <Search className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                  <p className="text-muted-foreground">
                    Select a scan type to see the summary
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
