'use client';

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useParams } from "next/navigation";
import {
  ChevronDown,
  ChevronRight,
  HelpCircle,
} from "lucide-react";
import { cn } from "../../lib/utils";
import { Button } from "../ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "../ui/collapsible";
import { navigationItems as appNavItems } from "../layout/navigation";

interface MenuItem {
  name: string;
  path: string;
  icon: React.ReactNode;
  submenu?: { name: string; path: string; icon?: React.ReactNode }[];
}

const navigationItems: MenuItem[] = appNavItems.map((i) => ({
  name: i.title,
  path: i.href,
  icon: i.icon ? React.createElement(i.icon, { size: 20 }) : null,
  submenu: (i.children || []).map((c) => ({ name: c.title, path: c.href })),
}));

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
}

const Sidebar: React.FC<SidebarProps> = ({ collapsed, onToggleCollapse }) => {
  const [openMenus, setOpenMenus] = useState<{ [key: string]: boolean }>({});
  const pathname = usePathname();
  const params = useParams();
  const projectId = params?.projectId as string;

  const toggleMenu = (path: string) => {
    setOpenMenus(prev => ({ ...prev, [path]: !prev[path] }));
  };

  const isMenuOpen = (path: string) => openMenus[path] || false;

  // Check if current path matches menu item
  const isActive = (path: string) => {
    if (path === "/dashboard") {
      return pathname === `/${projectId}/dashboard`;
    }
    return pathname.startsWith(`/${projectId}${path}`);
  };

  // Check if current path matches submenu item
  const isSubmenuActive = (path: string) => {
    return pathname === `/${projectId}${path}`;
  };

  // Persist and restore open menus
  useEffect(() => {
    try {
      const raw = localStorage.getItem('sidebar:openMenus');
      if (raw) {
        const parsed = JSON.parse(raw) as Record<string, boolean>;
        setOpenMenus((s) => ({ ...parsed, ...s }));
      }
    } catch {}
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem('sidebar:openMenus', JSON.stringify(openMenus));
    } catch {}
  }, [openMenus]);

  // Auto-open active parent section on route change
  useEffect(() => {
    try {
      setOpenMenus((prev) => {
        const next: Record<string, boolean> = { ...prev };
        navigationItems.forEach((item) => {
          // Inline active check without relying on isActive
          let active = false;
          if (item.path === '/dashboard') {
            active = pathname === `/${projectId}/dashboard`;
          } else {
            active = pathname.startsWith(`/${projectId}${item.path}`);
          }
          if (active && item.submenu && item.submenu.length > 0) {
            next[item.path] = true;
          }
        });
        // Avoid unnecessary state updates
        const same = Object.keys(next).length === Object.keys(prev).length && Object.keys(next).every((k) => next[k] === prev[k]);
        return same ? prev : next;
      });
    } catch {}
  }, [pathname, projectId]);

  return (
    <div
      className={cn(
        "fixed left-0 top-0 h-screen backdrop-blur-xl bg-transparent border-r border-border transition-all duration-300 ease-in-out flex flex-col z-40",
        collapsed ? "w-[78px]" : "w-[280px]"
      )}
    >
      <div className="py-6 px-3 flex flex-col h-full">
        {/* Logo Section */}
        <div className={cn("flex items-center flex-shrink-0", collapsed ? "justify-center" : "px-3")}>
          {!collapsed ? (
            <div className="animate-fade-in flex items-center justify-center w-full">
              <div className="h-14 w-14 bg-primary rounded-xl flex items-center justify-center">
                <span className="text-white font-bold text-lg">SE</span>
              </div>
            </div>
          ) : (
            <div className="flex justify-center w-full animate-fade-in">
              <div className="h-10 w-10 bg-primary rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-sm">SE</span>
              </div>
            </div>
          )}
        </div>

        {/* Collapse Toggle Button */}
        <Button
          variant="ghost"
          size="icon"
          onClick={onToggleCollapse}
          className="absolute -right-3 top-8 h-6 w-6 rounded-full border border-border bg-transparent shadow-md hover:bg-primary/15 transition-all duration-300 z-10"
        >
          {collapsed ? <ChevronRight size={12} /> : <ChevronRight size={12} className="rotate-180" />}
        </Button>

        {/* Navigation Menu with Scroll */}
        <div className="mt-12 flex flex-col gap-1 flex-1 overflow-y-auto overflow-x-hidden scrollbar-thin scrollbar-thumb-border scrollbar-track-transparent">
          {navigationItems.map((item) => {
            const hasSubmenu = item.submenu && item.submenu.length > 0;
            const isOpen = isMenuOpen(item.path);
            const active = isActive(item.path);

            if (hasSubmenu) {
              return (
                <Collapsible key={item.path} open={isOpen} onOpenChange={() => toggleMenu(item.path)}>
                  <CollapsibleTrigger asChild>
                    <Button
                      variant="ghost"
                      className={cn(
                        "w-full flex items-center py-2.5 px-3 rounded-md transition duration-200 hover:bg-accent/50",
                        collapsed ? "justify-center" : "justify-between",
                        active && "bg-accent/50"
                      )}
                    >
                      <div className="flex items-center">
                        <div className={cn("transition", active ? "text-primary" : "text-muted-foreground")}>
                          {item.icon}
                        </div>
                        {!collapsed && (
                          <span className={cn(
                            "ml-3 tracking-tight whitespace-nowrap transition",
                            active ? "font-medium text-primary" : "text-muted-foreground"
                          )}>
                            {item.name}
                          </span>
                        )}
                      </div>
                      {!collapsed && (
                        <ChevronDown
                          size={16}
                          className={cn(
                            "transition-transform duration-200",
                            isOpen && "rotate-180"
                          )}
                        />
                      )}
                    </Button>
                  </CollapsibleTrigger>

                  {!collapsed && (
                    <CollapsibleContent className="space-y-1">
                      {item.submenu?.map((subItem) => {
                        const subActive = isSubmenuActive(subItem.path);
                        return (
                          <Link
                            key={subItem.path}
                            href={`/${projectId}${subItem.path}`}
                            className={cn(
                              "flex items-center py-2 px-3 ml-6 rounded-md transition duration-200 text-sm",
                              "hover:bg-accent/30",
                              subActive ? "bg-primary/10 text-primary border-l-2 border-primary" : "text-muted-foreground border-l-2 border-transparent"
                            )}
                          >
                            {subItem.name}
                          </Link>
                        );
                      })}
                    </CollapsibleContent>
                  )}
                </Collapsible>
              );
            } else {
              return (
                <Link
                  key={item.path}
                  href={`/${projectId}${item.path}`}
                  className={cn(
                    "flex items-center py-2.5 px-3 rounded-md transition duration-200",
                    "hover:bg-accent/50",
                    active ? "bg-primary/10 text-primary border-l-2 border-primary" : "text-muted-foreground border-l-2 border-transparent",
                    collapsed && "justify-center"
                  )}
                >
                  <div className={cn("transition", active ? "text-primary" : "text-muted-foreground")}>
                    {item.icon}
                  </div>
                  {!collapsed && (
                    <span className={cn(
                      "ml-3 tracking-tight whitespace-nowrap transition",
                      active ? "font-medium text-primary" : "text-muted-foreground"
                    )}>
                      {item.name}
                    </span>
                  )}
                </Link>
              );
            }
          })}
        </div>

        {/* Help Section */}
        <div className="mt-auto pt-4 flex-shrink-0">
          {!collapsed ? (
            <Link
              href={`/${projectId}/help`}
              className="w-full"
            >
              <Button
                variant="outline"
                className="w-full flex items-center justify-center gap-2"
              >
                <HelpCircle size={16} />
                Help and Support
              </Button>
            </Link>
          ) : (
            <Link
              href={`/${projectId}/help`}
              className="flex justify-center"
            >
              <Button
                variant="outline"
                size="icon"
                className="w-10 h-10"
              >
                <HelpCircle size={16} />
              </Button>
            </Link>
          )}
        </div>
      </div>
    </div>
  );
};

export default Sidebar;
