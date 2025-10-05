"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from "@/components/ui/command";
import { Badge } from "@/components/ui/badge";
import { navigationItems } from "@/components/layout/navigation";
import {
  Search,
  Activity,
  BarChart3,
  Target,
  FileText,
  Globe,
  Smartphone,
  Sparkles,
  Shield,
  CreditCard,
  Settings,
} from "lucide-react";

interface CommandPaletteProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId?: string;
}

interface CommandAction {
  id: string;
  label: string;
  description?: string;
  href: string;
  icon?: React.ReactNode;
  shortcut?: string;
  category: "navigation" | "action" | "tool" | "quick";
}

export default function CommandPalette({ open, onOpenChange, projectId }: CommandPaletteProps) {
  const router = useRouter();
  const params = useParams();
  const [search, setSearch] = useState("");

  const currentProjectId = projectId || params?.projectId as string;

  // Enhanced command palette with more comprehensive actions
  const allCommands = useMemo((): CommandAction[] => {
    const baseCommands: CommandAction[] = [];

    // Navigation items from the main navigation
    navigationItems.forEach((group) => {
      if (group.children && group.children.length > 0) {
        group.children.forEach((child) => {
          baseCommands.push({
            id: `${group.title.toLowerCase().replace(/\s+/g, '-')}-${child.title.toLowerCase().replace(/\s+/g, '-')}`,
            label: child.title,
            description: `Navigate to ${child.title}`,
            href: currentProjectId ? `/${currentProjectId}${child.href}` : child.href,
            icon: group.icon ? React.createElement(group.icon, { className: "h-4 w-4" }) : undefined,
            category: "navigation",
          });
        });
      } else {
        baseCommands.push({
          id: group.title.toLowerCase().replace(/\s+/g, '-'),
          label: group.title,
          description: `Navigate to ${group.title}`,
          href: currentProjectId ? `/${currentProjectId}${group.href}` : group.href,
          icon: group.icon ? React.createElement(group.icon, { className: "h-4 w-4" }) : undefined,
          category: "navigation",
        });
      }
    });

    // Quick actions
    const quickActions: CommandAction[] = [
      {
        id: "new-scan",
        label: "Run New Site Audit",
        description: "Start a comprehensive site analysis",
        href: currentProjectId ? `/${currentProjectId}/dcs-acs/audit-dashboard` : "/projects",
        icon: <Activity className="h-4 w-4" />,
        shortcut: "⌘A",
        category: "quick",
      },
      {
        id: "keyword-tracker",
        label: "Track Keywords",
        description: "Monitor keyword rankings and performance",
        href: currentProjectId ? `/${currentProjectId}/seo-toolkit/rank-tracker` : "/projects",
        icon: <Target className="h-4 w-4" />,
        shortcut: "⌘K",
        category: "quick",
      },
      {
        id: "ai-writer",
        label: "Create Content",
        description: "Write content with AI assistance",
        href: currentProjectId ? `/${currentProjectId}/content-toolkit/ai-writer` : "/projects",
        icon: <FileText className="h-4 w-4" />,
        shortcut: "⌘W",
        category: "quick",
      },
      {
        id: "competitor-analysis",
        label: "Analyze Competitors",
        description: "Research competitor performance",
        href: currentProjectId ? `/${currentProjectId}/market-research/competitor-research` : "/projects",
        icon: <Globe className="h-4 w-4" />,
        shortcut: "⌘C",
        category: "quick",
      },
      {
        id: "generate-report",
        label: "Generate Report",
        description: "Create a comprehensive report",
        href: currentProjectId ? `/${currentProjectId}/reporting/my-reports` : "/projects",
        icon: <BarChart3 className="h-4 w-4" />,
        shortcut: "⌘R",
        category: "quick",
      },
      {
        id: "add-credits",
        label: "Add Credits",
        description: "Purchase additional credits",
        href: currentProjectId ? `/${currentProjectId}/settings/billing-credits` : "/settings/billing-credits",
        icon: <CreditCard className="h-4 w-4" />,
        shortcut: "⌘+",
        category: "quick",
      },
      {
        id: "settings",
        label: "Settings",
        description: "Manage account and preferences",
        href: currentProjectId ? `/${currentProjectId}/settings` : "/settings",
        icon: <Settings className="h-4 w-4" />,
        category: "quick",
      },
      {
        id: "admin",
        label: "Admin Dashboard",
        description: "Access system administration",
        href: "/admin",
        icon: <Shield className="h-4 w-4" />,
        category: "quick",
      },
    ];

    // Tools and specialized actions
    const toolActions: CommandAction[] = [
      {
        id: "ai-assistant",
        label: "AI Strategy Generator",
        description: "Get AI-powered strategic recommendations",
        href: currentProjectId ? `/${currentProjectId}/ai-assistant/strategy-generator` : "/projects",
        icon: <Sparkles className="h-4 w-4" />,
        category: "tool",
      },
      {
        id: "content-planner",
        label: "Content Planner",
        description: "Plan and schedule content calendar",
        href: currentProjectId ? `/${currentProjectId}/content-toolkit/content-planner` : "/projects",
        icon: <FileText className="h-4 w-4" />,
        category: "tool",
      },
      {
        id: "creative-studio",
        label: "AI Creative Studio",
        description: "Generate images and creative assets",
        href: currentProjectId ? `/${currentProjectId}/social-ads/ai-creative-studio` : "/projects",
        icon: <Smartphone className="h-4 w-4" />,
        category: "tool",
      },
      {
        id: "performance-hub",
        label: "Performance Hub",
        description: "Monitor site performance metrics",
        href: currentProjectId ? `/${currentProjectId}/seo-toolkit/performance-hub` : "/projects",
        icon: <BarChart3 className="h-4 w-4" />,
        category: "tool",
      },
    ];

    return [...baseCommands, ...quickActions, ...toolActions];
  }, [currentProjectId]);

  // Filter commands based on search
  const filteredCommands = useMemo(() => {
    if (!search) return allCommands;

    return allCommands.filter((command) =>
      command.label.toLowerCase().includes(search.toLowerCase()) ||
      (command.description && command.description.toLowerCase().includes(search.toLowerCase()))
    );
  }, [allCommands, search]);

  // Group commands by category
  const groupedCommands = useMemo(() => {
    return filteredCommands.reduce((acc, command) => {
      if (!acc[command.category]) {
        acc[command.category] = [];
      }
      acc[command.category].push(command);
      return acc;
    }, {} as Record<string, CommandAction[]>);
  }, [filteredCommands]);

  const go = (href: string) => {
    onOpenChange(false);
    router.push(href);
  };

  // Keyboard shortcut handler
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if ((e.key === "k" || e.key === "K") && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        onOpenChange(true);
      }
      if (e.key === "Escape") {
        onOpenChange(false);
      }
    };
    document.addEventListener("keydown", down);
    return () => document.removeEventListener("keydown", down);
  }, [onOpenChange]);

  const getCategoryTitle = (category: string) => {
    switch (category) {
      case "navigation":
        return "Pages";
      case "quick":
        return "Quick Actions";
      case "tool":
        return "Tools";
      case "action":
        return "Actions";
      default:
        return category;
    }
  };

  return (
    <CommandDialog open={open} onOpenChange={onOpenChange}>
      <CommandInput
        placeholder="Search pages, tools, and actions..."
        value={search}
        onValueChange={setSearch}
      />
      <CommandList className="max-h-[400px]">
        <CommandEmpty>No results found.</CommandEmpty>

        {Object.entries(groupedCommands).map(([category, commands]) => (
          <CommandGroup key={category} heading={getCategoryTitle(category)}>
            {commands.map((command) => (
              <CommandItem
                key={command.id}
                value={command.label}
                onSelect={() => go(command.href)}
                className="cursor-pointer"
              >
                <div className="flex items-center space-x-3 w-full">
                  <div className="flex-shrink-0 text-muted-foreground">
                    {command.icon || <Search className="h-4 w-4" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="font-medium truncate">{command.label}</div>
                    {command.description && (
                      <div className="text-sm text-muted-foreground truncate">
                        {command.description}
                      </div>
                    )}
                  </div>
                  <div className="flex items-center space-x-2">
                    {command.shortcut && (
                      <Badge variant="outline" className="text-xs">
                        {command.shortcut}
                      </Badge>
                    )}
                  </div>
                </div>
              </CommandItem>
            ))}
          </CommandGroup>
        ))}

        {Object.keys(groupedCommands).length > 1 && <CommandSeparator />}

        <CommandGroup heading="Tips">
          <div className="px-2 py-1.5 text-xs text-muted-foreground">
            <div className="flex items-center space-x-4">
              <span>Use ↑↓ to navigate</span>
              <span>↵ to select</span>
              <span>esc to close</span>
            </div>
            <div className="flex items-center space-x-2 mt-1">
              <kbd className="px-1.5 py-0.5 bg-muted rounded text-xs">⌘</kbd>
              <span>K to open</span>
            </div>
          </div>
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  );
}
