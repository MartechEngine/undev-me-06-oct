
import React from "react";
import { Mail, Phone, User, Clock } from "lucide-react";
import { cn } from "@/lib/utils";

// Mock data for recent activities
const activities = [
  {
    id: 1,
    agent: "Site Audit",
    action: "Site audit completed - 34 issues found",
    time: "2 hours ago",
    icon: <Phone size={14} />,
    iconClass: "bg-green-500/20 text-green-400",
  },
  {
    id: 2,
    agent: "Keyword Tracker",
    action: "New competitor detected: example.com",
    time: "1 day ago",
    icon: <User size={14} />,
    iconClass: "bg-blue-500/20 text-blue-400",
  },
  {
    id: 3,
    agent: "Content Optimizer",
    action: "Keyword 'digital marketing' moved to position 3",
    time: "2 days ago",
    icon: <Clock size={14} />,
    iconClass: "bg-purple-500/20 text-purple-400",
  },
  {
    id: 4,
    agent: "AI Writer",
    action: "Content published: 'SEO Best Practices'",
    time: "3 days ago",
    icon: <Mail size={14} />,
    iconClass: "bg-amber-500/20 text-amber-400",
  },
];

const ActivityLog = () => {
  return (
    <div className="space-y-4">
      {activities.map((activity) => (
        <div key={activity.id} className="flex gap-3 animate-fade-in" style={{ animationDelay: `${activity.id * 0.1}s` }}>
          <div className={cn("h-8 w-8 rounded-full flex items-center justify-center", activity.iconClass)}>
            {activity.icon}
          </div>
          <div>
            <p className="text-sm font-medium">{activity.agent}</p>
            <p className="text-xs text-muted-foreground">{activity.action}</p>
            <p className="text-xs text-muted-foreground/70 mt-1">{activity.time}</p>
          </div>
        </div>
      ))}
    </div>
  );
};

export default ActivityLog;
