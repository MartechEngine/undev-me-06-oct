'use client';

import React, { useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Bell, Search, Settings, User, LogOut, CreditCard, Gem, Paperclip, Sun, Moon } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { useAuth } from '@/hooks/useAuth';
import { useProjects, useCreditBalance, useUnreadNotificationsCount, useNotificationsList, useMarkAllNotificationsRead, useMarkNotificationsRead } from '@/hooks/useApi';
import { useDashboardEvents } from '@/lib/sse';
import { useQueryClient } from '@tanstack/react-query';
import { useTheme } from 'next-themes';
import CommandPalette from '@/components/command/CommandPalette';
import ProjectSwitcher from '@/components/layout/ProjectSwitcher';
import CreditMiniLedger from '@/components/credits/CreditMiniLedger';

interface AppHeaderProps {
  projectId?: string;
}

export function AppHeader({ projectId }: AppHeaderProps) {
  const { user, logout } = useAuth();
  const router = useRouter();
  // Command bar not yet implemented
  const { theme, setTheme } = useTheme();
  const [isCmdOpen, setIsCmdOpen] = useState(false);
  const queryClient = useQueryClient();
  type ProjectListItem = { id: string | number; name?: string; domains_tracked?: number };
  const { data: projectList } = useProjects(false);
  const projects: ProjectListItem[] = Array.isArray(projectList) ? projectList as ProjectListItem[] : [];
  const projectUsage = `${Math.min(projects.length, 10)}/10`;

  // Live credit balance for header chip
  const { data: creditBalance } = useCreditBalance();
  const credits = typeof creditBalance?.balance === 'number' ? creditBalance.balance : 0;
  const numericProjectId = projectId ? Number(projectId) : undefined;
  const { data: unread } = useUnreadNotificationsCount(numericProjectId, { refetchIntervalMs: 60000 });
  const { data: notifList } = useNotificationsList({ project_id: numericProjectId, limit: 10, offset: 0 }, { refetchIntervalMs: 60000 });
  const markAll = useMarkAllNotificationsRead();
  const markRead = useMarkNotificationsRead();

  // Budget/Credits SSE: update balance in near real-time
  const [sseConnection, setSseConnection] = useState<'idle' | 'connecting' | 'open' | 'error'>('idle');
  const creditQueryKey = useMemo(() => ['credits', 'balance'], []);

  useEffect(() => {
    if (projectId) {
      setSseConnection((status) => (status === 'open' ? 'open' : 'connecting'));
    } else {
      setSseConnection('idle');
    }
  }, [projectId]);

  useDashboardEvents(projectId ?? '', {
    autoConnect: Boolean(projectId),
    onOpen: () => setSseConnection('open'),
    onError: () => setSseConnection('error'),
    onMessage: (evt) => {
      setSseConnection('open');
      const type = (evt.event || '').toLowerCase();
      let data: unknown = evt.data;
      if (typeof data === 'string') {
        try {
          data = JSON.parse(data);
        } catch {
          // Ignore JSON parse errors; fallback to raw string
        }
      }
      if (data && typeof data === 'object' && 'data' in (data as Record<string, unknown>)) {
        data = (data as { data?: unknown }).data;
      }
      if (type.includes('budget') || type.includes('balance') || type.includes('credit_')) {
        if (data && typeof data === 'object' && 'balance' in (data as Record<string, unknown>)) {
          const maybeBalance = (data as { balance?: unknown }).balance;
          if (typeof maybeBalance === 'number') {
            queryClient.setQueryData(creditQueryKey, { balance: maybeBalance });
            return;
          }
        }
        queryClient.invalidateQueries({ queryKey: creditQueryKey });
      }
    },
  });

  const handleLogout = () => {
    logout();
  };

  const userInitials = user?.name
    ? user.name.split(' ').map((n: string) => n[0]).join('').toUpperCase()
    : user?.email?.charAt(0).toUpperCase() || 'U';

  // CreditMiniLedger extracted to '@/components/credits/CreditMiniLedger'

  return (
    <>
      <header className="glass-nav border-b border-white/5 py-3 px-6 md:px-8 sticky top-0 z-[1000] pointer-events-auto">
        <div className="flex items-center justify-between overflow-visible whitespace-nowrap">
          {/* Left: Project Selector + Usage */}
          <div className="flex items-center gap-3">
            <ProjectSwitcher projectId={projectId} />
            <div className="flex items-center gap-2">
              <Badge variant="secondary" className="text-xs px-2 py-1 glass-card">{projectUsage}</Badge>
              {projectId && (
                <Badge
                  variant={sseConnection === 'open' ? 'outline' : sseConnection === 'error' ? 'destructive' : 'secondary'}
                  className={`text-[10px] uppercase tracking-wide ${sseConnection === 'open' ? 'border-emerald-400/60 text-emerald-300' : sseConnection === 'error' ? 'border-red-400/60 text-red-300' : 'text-muted-foreground'}`}
                  aria-live="polite"
                >
                  {sseConnection === 'open' ? 'Live' : sseConnection === 'error' ? 'Offline' : 'Connecting'}
                </Badge>
              )}
            </div>
          </div>
          {/* Center: Global Search with kbd hint */}
          <div className="mx-8 flex-[0_0_auto] max-w-md w-full">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search pages, projects, keywords, and actions..."
                className="pl-10 glass-button border-white/10"
                readOnly
                onClick={() => setIsCmdOpen(true)}
                aria-label="Open Command Palette"
              />
              <div className="absolute right-3 top-1/2 -translate-y-1/2">
                <kbd className="inline-flex items-center rounded border border-white/20 px-1.5 py-0.5 text-xs font-mono text-muted-foreground">⌘K</kbd>
              </div>
            </div>
          </div>
          {/* Right side: Evidence, Credits, Notifications, User, Theme */}
          <div className="flex items-center space-x-2 md:space-x-3 flex-shrink-0">
            {/* Evidence */}
            <Button
              variant="outline"
              size="sm"
              className="glass-button"
              onClick={() => router.push(projectId ? `/${projectId}/reporting/my-reports` : '/projects')}
            >
              <Paperclip className="h-4 w-4 mr-2" /> Evidence
            </Button>

            {/* Credits chip */}
            <Popover>
              <PopoverTrigger asChild>
                <button className="glass-card px-3 py-1.5 rounded-lg cursor-pointer">
                  <div className="flex items-center gap-2 text-sm">
                    <Gem size={16} className="text-primary" />
                    <span>Credits: {credits.toLocaleString?.() ?? credits}</span>
                  </div>
                </button>
              </PopoverTrigger>
              <PopoverContent align="end" className="z-[60] w-80">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">Recent Activity</span>
                    <Badge variant="secondary" className="text-xs">Last 5</Badge>
                  </div>
                  <CreditMiniLedger />
                  <Button className="w-full" onClick={() => router.push(projectId ? `/${projectId}/settings/billing-credits` : '/projects')}>
                    Top Up Credits
                  </Button>
                </div>
              </PopoverContent>
            </Popover>

            {/* Theme Toggle (moved between Credits and Notifications) */}
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}
              className="glass-button"
            >
              {theme === 'light' ? <Moon size={18} /> : <Sun size={18} />}
            </Button>

            {/* Notifications */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="relative" size="icon">
                  <Bell className="h-4 w-4" />
                  {typeof unread?.unread_count === 'number' && unread.unread_count > 0 ? (
                    <span className="absolute -top-0.5 -right-0.5 h-4 min-w-4 px-1 rounded-full bg-primary text-white text-[10px] leading-4 text-center">
                      {unread.unread_count > 9 ? '9+' : unread.unread_count}
                    </span>
                  ) : (
                    <span className="absolute top-1 right-1 h-2.5 w-2.5 rounded-full bg-primary/60" />
                  )}
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="z-[60] bg-popover border p-2 rounded-xl shadow-md w-80">
                <DropdownMenuLabel className="flex items-center justify-between">
                  Notifications
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-xs"
                    onClick={async () => {
                      await markAll.mutateAsync({ project_id: numericProjectId });
                    }}
                  >
                    Mark all as read
                  </Button>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                {(notifList?.notifications || []).length === 0 && (
                  <div className="px-2 py-4 text-sm text-muted-foreground">No notifications</div>
                )}
                {(notifList?.notifications || []).map((n) => (
                  <DropdownMenuItem
                    key={n.id}
                    className="rounded-lg mb-1 cursor-pointer hover:bg-muted"
                    onClick={async () => {
                      try {
                        if (!n.is_read) await markRead.mutateAsync([n.id]);
                        if (n.link_url) router.push(n.link_url);
                      } catch {}
                    }}
                  >
                    <div className="flex flex-col space-y-1 w-full">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium truncate pr-2">{n.title}</span>
                        {!n.is_read && <span className="h-2 w-2 rounded-full bg-primary" />}
                      </div>
                      <span className="text-xs text-muted-foreground line-clamp-2">{n.content}</span>
                      <span className="text-[11px] text-muted-foreground">{new Date(n.created_at).toLocaleString()}</span>
                    </div>
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>

            {/* User Menu */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="relative p-0" size="icon">
                  <Avatar className="h-8 w-8 glass-card">
                    <AvatarImage src="/avatars/01.png" alt={user?.name || user?.email} />
                    <AvatarFallback>{userInitials}</AvatarFallback>
                  </Avatar>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent className="w-56" align="end" forceMount>
                <DropdownMenuLabel className="font-normal">
                  <div className="flex flex-col space-y-1">
                    <p className="text-sm font-medium leading-none">{user?.name || 'User'}</p>
                    <p className="text-xs leading-none text-muted-foreground">{user?.email}</p>
                  </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={() => router.push(projectId ? `/${projectId}/settings/profile` : '/projects')}>
                  <User className="mr-2 h-4 w-4" />
                  <span>Profile</span>
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => router.push(projectId ? `/${projectId}/settings/billing-credits` : '/projects')}>
                  <CreditCard className="mr-2 h-4 w-4" />
                  <span>Billing</span>
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => router.push(projectId ? `/${projectId}/settings` : '/projects')}>
                  <Settings className="mr-2 h-4 w-4" />
                  <span>Settings</span>
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={handleLogout}>
                  <LogOut className="mr-2 h-4 w-4" />
                  <span>Log out</span>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </header>
      <CommandPalette open={isCmdOpen} onOpenChange={setIsCmdOpen} projectId={projectId} />
    </>
  );
}
