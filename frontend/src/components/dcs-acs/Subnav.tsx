"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

type SubnavItem = { title: string; href: string };

const items: SubnavItem[] = [
  { title: "Audit Dashboard", href: "./audit-dashboard" },
  { title: "Issues", href: "./Issues" },
  { title: "ACS Deep Dive", href: "./acs-deep-dive" },
  { title: "LLM.txt Generator", href: "./llm-txt-generator" },
  { title: "Schema Manager", href: "./schema-manager" },
  { title: "On-Page Checker", href: "./on-page-checker" },
  { title: "Crawled Pages", href: "./crawled-pages" },
  { title: "History & Compare", href: "./history-compare" },
  { title: "AI Summary", href: "./ai-summary" },
  { title: "Visual Health Check", href: "./visual-health-check" },
  { title: "Competitive Snapshot", href: "./competitive-snapshot" },
];

export default function DcsAcsSubnav() {
  const pathname = usePathname();
  return (
    <nav aria-label="DCS & ACS Sub-navigation" className="w-full overflow-x-auto">
      <ul className="flex items-center gap-2 pb-2">
        {items.map((it) => {
          const href = it.href;
          const isActive = typeof pathname === 'string' && pathname.toLowerCase().endsWith(href.replace('./','/').toLowerCase());
          return (
            <li key={href}>
              <Link
                href={href}
                className={[
                  "px-3 py-2 rounded-lg border text-sm whitespace-nowrap",
                  "transition-colors",
                  isActive ? "bg-primary text-primary-foreground border-primary" : "glass-button border-white/10 hover:bg-white/5",
                ].join(" ")}
                aria-current={isActive ? "page" : undefined}
              >
                {it.title}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
