'use client';

import { usePathname } from 'next/navigation';
import Link from 'next/link';
import React from 'react';
import { 
  Zap,
  ChevronRight,
  HelpCircle
} from 'lucide-react';
import { cn } from '@/lib/utils';
import Image from 'next/image';
import logo from '@/app/logo.png';
import colLogo from '@/app/col-logo.png';
import { navigationItems } from '@/components/layout/navigation';

interface SidebarProps {
  projectId?: string;
}

// navigationItems imported from centralized config

export function Sidebar({ projectId }: SidebarProps) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = React.useState(false);
  const [openMenus, setOpenMenus] = React.useState<Record<string, boolean>>({});
  const toggleMenu = (key: string) => setOpenMenus((s) => ({ ...s, [key]: !s[key] }));

  const resolveHref = React.useCallback(
    (href: string, scoped?: boolean) => {
      if (scoped) {
        if (projectId) return `/${projectId}${href}`.replace(/\/+/g, '/');
        return '/projects';
      }
      return href;
    },
    [projectId],
  );

  // Auto-open active section
  React.useEffect(() => {
    const defaults: Record<string, boolean> = {};
    navigationItems.forEach((item) => {
      const baseHref = resolveHref(item.href, item.projectScoped);
      if (pathname.startsWith(baseHref)) defaults[item.href] = true;
    });
    setOpenMenus((s) => ({ ...s, ...defaults }));
  }, [pathname, projectId, resolveHref]);

  // Persist collapse preference
  React.useEffect(() => {
    try {
      const saved = localStorage.getItem('sidebar:collapsed');
      if (saved !== null) setCollapsed(saved === '1');
    } catch {}
  }, []);

  React.useEffect(() => {
    try {
      localStorage.setItem('sidebar:collapsed', collapsed ? '1' : '0');
    } catch {}
  }, [collapsed]);

  // Persist open menus
  React.useEffect(() => {
    try {
      const raw = localStorage.getItem('sidebar:openMenus');
      if (raw) {
        const parsed = JSON.parse(raw) as Record<string, boolean>;
        setOpenMenus((s) => ({ ...parsed, ...s }));
      }
    } catch {}
  }, []);

  React.useEffect(() => {
    try {
      localStorage.setItem('sidebar:openMenus', JSON.stringify(openMenus));
    } catch {}
  }, [openMenus]);

  return (
    <div
      className={cn(
        'border-r h-screen sticky top-0 flex flex-col backdrop-blur-xl bg-transparent transition-all duration-300 ease-in-out',
        collapsed ? 'w-[78px]' : 'w-[280px]'
      )}
    >
      {/* Logo + Collapse toggle */}
      <div className={cn('flex items-center justify-between px-3 py-3')}>
        <div className={cn('flex items-center', collapsed ? 'justify-center w-full' : 'justify-center w-full')}>
          <Image
            src={collapsed ? colLogo : logo}
            alt="Martech Engine Logo"
            className={cn(
              'transition-all duration-300 ease-in-out',
              collapsed ? 'h-8 w-auto' : 'h-12 w-auto max-w-[180px]'
            )}
            priority
            width={collapsed ? 32 : 192}
            height={collapsed ? 32 : 48}
          />
        </div>
        <button
          aria-label="Toggle Sidebar"
          className="h-6 w-6 rounded-full border border-border bg-transparent hover:bg-primary/15 text-muted-foreground flex items-center justify-center shadow-md transition-all duration-200"
          onClick={() => setCollapsed((v) => !v)}
        >
          <ChevronRight size={14} className={cn('transition-transform duration-200 ease-in-out', collapsed ? '' : 'rotate-180')} />
        </button>
      </div>

      {/* Navigation */}
      <div className="px-2 space-y-1 overflow-y-auto overflow-x-hidden flex-1 scrollbar-thin scrollbar-thumb-border scrollbar-track-transparent">
        {navigationItems.map((item) => {
          const baseHref = resolveHref(item.href, item.projectScoped);
          const isActive = pathname === baseHref || pathname.startsWith(`${baseHref}/`);
          const open = !!openMenus[item.href];

          return (
            <div key={item.href}>
              <button
                className={cn(
                  'w-full flex items-center rounded-md px-3 py-2.5 text-sm transition duration-200 border-l-2',
                  isActive && !item.children?.length
                    ? 'bg-primary/10 text-primary border-primary'
                    : 'text-muted-foreground border-transparent hover:bg-accent/50',
                  open && 'bg-accent/50',
                  collapsed && 'justify-center'
                )}
                onClick={() => {
                  if (item.children?.length) toggleMenu(item.href);
                  else if (!item.projectScoped || projectId) {
                    void window.location.assign(resolveHref(item.href, item.projectScoped));
                  }
                }}
              >
                {item.icon ? (
                  // Use createElement to avoid JSX on union type (LucideIcon | undefined)
                  React.createElement(item.icon, { className: cn('mr-2 h-4 w-4', isActive && !item.children?.length ? 'text-primary' : 'text-muted-foreground') })
                ) : null}
                {!collapsed && (
                  <span className={cn('flex-1 text-left tracking-tight whitespace-nowrap', isActive && !item.children?.length ? 'text-primary' : '')}>{item.title}</span>
                )}
                {!collapsed && item.children?.length ? (
                  <ChevronRight size={14} className={cn('transition-transform duration-200', open && 'rotate-90')} />
                ) : null}
                {/* No badge in this version */}
              </button>

              {/* Removed redundant 'Open' sub-link for items without children */}

              {/* Children */}
              {item.children && open && !collapsed && (
                <div className="ml-6 mt-1 space-y-1">
                  {item.children.map((child) => {
                    const childHref = resolveHref(child.href, child.projectScoped ?? item.projectScoped);
                    const isChildActive = pathname === childHref;
                    return (
                      <Link
                        key={child.href}
                        href={childHref}
                        className={cn(
                          'flex items-center rounded-md px-3 py-2 text-sm transition duration-200 ml-0',
                          'hover:bg-accent/30',
                          isChildActive
                            ? 'bg-primary/10 text-primary border-l-2 border-primary'
                            : 'text-muted-foreground border-l-2 border-transparent'
                        )}
                      >
                        {child.title}
                      </Link>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Quick Actions */}
      <div className={cn('px-3 py-2', collapsed && 'hidden')}>
        <h3 className="mb-2 px-3 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
          Quick Actions
        </h3>
        <div className="space-y-1">
          <Link
            href={resolveHref('/dcs-acs/audit-dashboard', true)}
            className="flex items-center rounded-md px-3 py-2 text-sm font-medium text-muted-foreground hover:bg-accent/50 hover:text-accent-foreground transition-colors"
          >
            <Zap className="mr-2 h-4 w-4" />
            New Scan
          </Link>
        </div>
      </div>

      {/* Help and Support */}
      <div className={cn('mt-auto p-3', collapsed && 'hidden')}>
        <Link href={resolveHref('/help', true)} className="w-full">
          <div className="w-full">
            <div className="flex items-center justify-center gap-2 glass-button rounded-md border px-3 py-2 text-sm hover:bg-accent/30 transition duration-200">
              <HelpCircle size={16} />
              Help and Support
            </div>
          </div>
        </Link>
      </div>
    </div>
  );
}

