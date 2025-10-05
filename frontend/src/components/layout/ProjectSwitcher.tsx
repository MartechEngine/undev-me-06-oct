"use client";

import React, { useMemo, useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from "@/components/ui/command";
import { Badge } from "@/components/ui/badge";
import { useProjects } from "@/hooks/useApi";
import { ChevronsUpDown, Plus, Star } from "lucide-react";

const RECENTS_KEY = "recent_projects";

type ProjectItem = { id: string | number; name?: string };

function useRecentProjects() {
  const [recents, setRecents] = useState<ProjectItem[]>([]);
  useEffect(() => {
    try {
      const raw = localStorage.getItem(RECENTS_KEY);
      if (raw) setRecents(JSON.parse(raw));
    } catch {}
  }, []);
  const addRecent = (p: ProjectItem) => {
    try {
      const current = recents.filter((r) => String(r.id) !== String(p.id));
      const next = [p, ...current].slice(0, 5);
      setRecents(next);
      localStorage.setItem(RECENTS_KEY, JSON.stringify(next));
    } catch {}
  };
  return { recents, addRecent };
}

export default function ProjectSwitcher({ projectId }: { projectId?: string }) {
  const router = useRouter();
  const { data: projects = [], isLoading } = useProjects(false);
  const { recents, addRecent } = useRecentProjects();
  const [open, setOpen] = useState(false);

  const options: ProjectItem[] = useMemo(() => {
    const top = Array.isArray(projects) ? projects.slice(0, 100) : [];
    // ensure current id shows up
    if (projectId && !top.find((p) => String(p.id) === String(projectId))) {
      top.unshift({ id: projectId, name: `Project ${projectId}` });
    }
    return top;
  }, [projects, projectId]);

  const selected = useMemo(() => options.find((p) => String(p.id) === String(projectId)), [options, projectId]);

  const go = (id: string) => {
    setOpen(false);
    const p = options.find((o) => String(o.id) === id) || { id, name: `Project ${id}` };
    addRecent({ id: p.id, name: p.name });
    router.push(`/${id}`);
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button variant="outline" className="min-w-[220px] justify-between glass-button border-white/10 transition-all duration-200 hover:bg-accent/20">
          <div className="truncate text-left">
            <div className="text-sm font-medium leading-5 transition-colors duration-200">
              {selected?.name || (projectId ? `Project ${projectId}` : "Select project")}
            </div>
            <div className="text-[11px] text-muted-foreground transition-all duration-300 ease-in-out">
              {isLoading ? (
                <span className="inline-flex items-center gap-1">
                  <div className="w-3 h-3 border border-current border-t-transparent rounded-full animate-spin"></div>
                  Loading projects…
                </span>
              ) : (
                `${options.length} project${options.length !== 1 ? 's' : ''} available`
              )}
            </div>
          </div>
          <ChevronsUpDown className={`h-4 w-4 opacity-70 transition-transform duration-200 ${open ? 'rotate-180' : ''}`} />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="p-0 w-[360px]" align="start">
        <Command>
          <CommandInput placeholder="Search projects…" />
          <CommandList>
            <CommandEmpty>No projects found.</CommandEmpty>
            {recents.length > 0 && (
              <CommandGroup heading="Recent">
                {recents.map((p) => (
                  <CommandItem key={`r-${p.id}`} onSelect={() => go(String(p.id))}>
                    <Star className="mr-2 h-4 w-4 text-amber-500" />
                    <span className="truncate">{p.name || `Project ${p.id}`}</span>
                    <Badge variant="outline" className="ml-auto">{p.id}</Badge>
                  </CommandItem>
                ))}
              </CommandGroup>
            )}
            <CommandSeparator />
            <CommandGroup heading="Projects">
              {options.map((p) => (
                <CommandItem key={String(p.id)} onSelect={() => go(String(p.id))}>
                  <span className="truncate">{p.name || `Project ${p.id}`}</span>
                  <Badge variant="outline" className="ml-auto">{String(p.id)}</Badge>
                </CommandItem>
              ))}
              <CommandItem onSelect={() => router.push('/projects')}>
                <Plus className="mr-2 h-4 w-4" />
                <span>Create / Manage Projects</span>
              </CommandItem>
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
