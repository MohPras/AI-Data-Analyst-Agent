import {
  BarChart3,
  Bot,
  Database,
  FileText,
  History,
  LayoutDashboard,
  Settings,
} from "lucide-react";

export const navigationItems = [
  { label: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { label: "AI Workflow", href: "/workflow-editor", icon: Bot },
  { label: "Datasets", href: "/datasets", icon: Database },
  { label: "Dashboards", href: "/dashboards", icon: BarChart3 },
  { label: "Reports", href: "/reports", icon: FileText },
  { label: "Execution History", href: "/history", icon: History },
  { label: "Settings", href: "/settings", icon: Settings },
] as const;
