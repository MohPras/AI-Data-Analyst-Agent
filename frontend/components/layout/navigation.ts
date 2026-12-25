import {
  BarChart3,
  Database,
  FileText,
  History,
  LayoutDashboard,
  MessagesSquare,
  Settings,
} from "lucide-react";

export const navigationItems = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "AI Chat", href: "/chat", icon: MessagesSquare },
  { label: "My Datasets", href: "/datasets", icon: Database },
  { label: "Analysis Workspace", href: "/workspace", icon: BarChart3 },
  { label: "Reports", href: "/reports", icon: FileText },
  { label: "History", href: "/history", icon: History },
  { label: "Settings", href: "/settings", icon: Settings },
] as const;
