import { useEffect, useRef, useState } from 'react'
import { Menu, PanelLeftClose, PanelLeftOpen, X } from 'lucide-react'
import { Outlet, useLocation } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Footer } from '@/components/layout/Footer'
import { Sidebar } from '@/components/layout/Sidebar'
import { cn } from '@/lib/utils'

export function AppLayout() {
  const [collapsed, setCollapsed] = useState(false)
  const dialog = useRef<HTMLDialogElement>(null)
  const main = useRef<HTMLElement>(null)
  const { pathname } = useLocation()

  useEffect(() => {
    main.current?.scrollTo({ top: 0 })
    main.current?.focus()
  }, [pathname])

  useEffect(() => {
    const desktop = window.matchMedia('(min-width: 768px)')
    const closeOnDesktop = () => { if (desktop.matches) dialog.current?.close() }
    desktop.addEventListener('change', closeOnDesktop)
    return () => desktop.removeEventListener('change', closeOnDesktop)
  }, [])

  return (
    <div className="h-dvh overflow-hidden bg-background text-foreground">
      <a href="#main-content" className="focus-ring fixed left-4 top-4 z-50 -translate-y-24 rounded-lg bg-card p-3 focus:translate-y-0">Skip to content</a>
      <aside className={cn('fixed inset-y-0 left-0 hidden border-r md:flex md:flex-col', collapsed ? 'w-20' : 'w-60')}>
        <div className="min-h-0 flex-1 overflow-y-auto">
          <Sidebar collapsed={collapsed} navigationControl={
            <Button className={cn('shrink-0', collapsed ? 'size-11' : 'ml-auto size-9')} variant="ghost" size="icon" onClick={() => setCollapsed(!collapsed)}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-expanded={!collapsed}>
              {collapsed ? <PanelLeftOpen className="size-6" /> : <PanelLeftClose className="size-5" />}
            </Button>
          } />
        </div>
      </aside>
      <div className={cn('flex h-full flex-col', collapsed ? 'md:pl-20' : 'md:pl-60')}>
        <div className="flex items-center gap-3 border-b bg-sidebar p-3 md:hidden">
          <Button variant="ghost" size="icon" aria-label="Open navigation" aria-haspopup="dialog"
            onClick={() => dialog.current?.showModal()}><Menu /></Button>
          <span className="font-semibold">IncidentIQ</span>
        </div>
        <main id="main-content" ref={main} tabIndex={-1} className="min-h-0 flex-1 overflow-y-auto focus:outline-none">
          <div className="mx-auto min-h-full max-w-7xl px-5 py-8 md:px-8"><Outlet /></div>
          <Footer />
        </main>
      </div>
      <dialog ref={dialog} aria-label="Navigation" className="fixed inset-y-0 left-0 m-0 h-dvh max-h-none w-72 max-w-[85vw] border-r bg-sidebar text-foreground backdrop:bg-black/60"
        onClick={(event) => { if (event.target === event.currentTarget) dialog.current?.close() }}>
        <div className="flex justify-end p-2">
          <Button variant="ghost" size="icon" aria-label="Close navigation" onClick={() => dialog.current?.close()}><X /></Button>
        </div>
        <Sidebar onNavigate={() => dialog.current?.close()} />
      </dialog>
    </div>
  )
}
