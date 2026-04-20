import { useState, useEffect } from "react"
import { Outlet } from "react-router-dom"
import Sidebar from "./Sidebar"
import Header from "./Header"

export default function Layout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const [collapsed,  setCollapsed]  = useState(() => localStorage.getItem("sidebar_collapsed")==="1")

  useEffect(()=>{
    const h = () => { if(window.innerWidth>=1024) setMobileOpen(false) }
    window.addEventListener("resize",h); return ()=>window.removeEventListener("resize",h)
  },[])

  return (
    <div className="flex h-screen bg-gray-50 dark:bg-gray-950 overflow-hidden">
      {/* Mobile overlay */}
      {mobileOpen && <div className="fixed inset-0 z-30 bg-black/40 lg:hidden" onClick={()=>setMobileOpen(false)}/>}

      {/* Desktop sidebar */}
      <div className="hidden lg:flex flex-shrink-0 z-20">
        <Sidebar collapsed={collapsed} onToggle={()=>setCollapsed(c=>!c)} onClose={()=>{}}/>
      </div>

      {/* Mobile sidebar drawer */}
      <div className={["fixed inset-y-0 left-0 z-40 lg:hidden transition-transform duration-300",mobileOpen?"translate-x-0":"-translate-x-full"].join(" ")}>
        <div className="w-60 h-full">
          <Sidebar collapsed={false} onToggle={()=>{}} onClose={()=>setMobileOpen(false)}/>
        </div>
      </div>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header onMenuClick={()=>setMobileOpen(o=>!o)} sidebarCollapsed={collapsed}/>
        <main className="flex-1 overflow-auto p-4 lg:p-6"><Outlet/></main>
      </div>
    </div>
  )
}
