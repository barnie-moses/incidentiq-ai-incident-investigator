import type { ReactNode } from 'react'
import { Database, History, House, Layers, Search, Zap } from 'lucide-react'
import { NavLink, useLocation } from 'react-router-dom'
import { cn } from '@/lib/utils'

const items = [
  { to: '/', label: 'Overview', icon: House },
  { to: '/investigate', label: 'Investigate', icon: Search },
  { to: '/history', label: 'History', icon: History },
  { to: '/datasets', label: 'Datasets', icon: Database },
  { to: '/architecture', label: 'Architecture', icon: Layers },
]

export function Sidebar({ collapsed = false, onNavigate, navigationControl }: { collapsed?: boolean; onNavigate?: () => void; navigationControl?: ReactNode }) {
  const { pathname } = useLocation()
  return (
    <div className="flex h-full flex-col bg-sidebar text-sidebar-foreground">
      <div className={cn('flex h-20 shrink-0 items-center', collapsed ? 'justify-center' : navigationControl ? 'gap-2 px-3' : 'gap-3 px-5')}>
        {!collapsed && <>
          <Zap className="size-8 shrink-0 rounded-lg bg-primary p-1.5 text-primary-foreground" aria-hidden="true" />
          <span className="text-xl font-semibold tracking-tight">IncidentIQ</span>
        </>}
        {navigationControl}
      </div>
      <nav aria-label="Main navigation" className="space-y-2 px-3 py-4">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} end={to === '/'} onClick={onNavigate}
            title={collapsed ? label : undefined}
            aria-label={collapsed ? label : undefined}
            className={({ isActive }) => cn(
              'focus-ring flex min-h-11 items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium',
              (isActive || (to === '/investigate' && pathname.startsWith('/investigations/')))
                ? 'bg-sidebar-accent text-sidebar-accent-foreground'
                : 'text-muted-foreground hover:bg-sidebar-accent hover:text-foreground',
              collapsed && 'justify-center',
            )}>
            <Icon className="size-5 shrink-0" aria-hidden="true" />
            {!collapsed && label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
