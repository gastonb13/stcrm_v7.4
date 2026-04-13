import os

base = "frontend/src"

files = {}

files["utils/helpers.js"] = '''
export const formatDate = (d) => {
  if (!d) return "—"
  return new Date(d).toLocaleDateString("fr-FR", { day: "2-digit", month: "2-digit", year: "numeric" })
}
export const formatDateTime = (d) => {
  if (!d) return "—"
  return new Date(d).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" })
}
export const formatMoney = (a) => {
  if (a === null || a === undefined) return "—"
  return new Intl.NumberFormat("fr-TN", { minimumFractionDigits: 3, maximumFractionDigits: 3 }).format(a) + " TND"
}
export const getStatutBadge = (s) => {
  const m = { brouillon:"gray", envoyee:"info", payee:"success", partiellement_payee:"warning", annulee:"danger", ouvert:"info", en_cours:"warning", resolu:"success", ferme:"gray", disponible:"success", transfere:"warning", injecte:"info" }
  return m[s] || "gray"
}
export const getStatutLabel = (s) => {
  const m = {
    brouillon:"Brouillon", envoyee:"Envoyee", payee:"Payee", partiellement_payee:"Partiel", annulee:"Annulee",
    ouvert:"Ouvert", en_cours:"En cours", resolu:"Resolu", ferme:"Ferme",
    disponible:"Disponible", transfere:"Transfere", injecte:"Injecte",
    faible:"Faible", normale:"Normale", haute:"Haute", urgente:"Urgente",
    particulier:"Particulier", pos:"POS", especes:"Especes", virement:"Virement", cheque:"Cheque", autre:"Autre",
    facture_creee:"Facture creee", facture_modifiee:"Facture modifiee", facture_annulee:"Facture annulee",
    paiement_recu:"Paiement recu", paiement_supprime:"Paiement supprime",
    ticket_ouvert:"Ticket ouvert", ticket_resolu:"Ticket resolu", ticket_ferme:"Ticket ferme",
    document_ajoute:"Document ajoute", document_supprime:"Document supprime",
    serie_transferee:"Serie transferee", serie_injectee:"Serie injectee",
    facture:"Facture", devis:"Devis"
  }
  return m[s] || s
}
'''

files["store/authStore.js"] = '''
import { create } from "zustand"
const useAuthStore = create((set) => ({
  token: localStorage.getItem("token") || null,
  user: JSON.parse(localStorage.getItem("user") || "null"),
  login: (token, user) => {
    localStorage.setItem("token", token)
    localStorage.setItem("user", JSON.stringify(user))
    set({ token, user })
  },
  logout: () => {
    localStorage.removeItem("token")
    localStorage.removeItem("user")
    set({ token: null, user: null })
  },
}))
export default useAuthStore
'''

files["api/index.js"] = '''
import axios from "axios"
const API = axios.create({
  baseURL: "http://127.0.0.1:8800",
  headers: { "Content-Type": "application/json" },
})
API.interceptors.request.use((config) => {
  const token = localStorage.getItem("token")
  if (token) config.headers.Authorization = "Bearer " + token
  return config
})
API.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("token")
      localStorage.removeItem("user")
      window.location.href = "/login"
    }
    return Promise.reject(error)
  }
)
export default API
'''

files["components/ui/Badge.jsx"] = '''
import { getStatutLabel } from "../../utils/helpers"
const variants = {
  success: "bg-green-100 dark:bg-green-900/30 text-green-800 dark:text-green-300",
  warning: "bg-yellow-100 dark:bg-yellow-900/30 text-yellow-800 dark:text-yellow-300",
  danger: "bg-red-100 dark:bg-red-900/30 text-red-800 dark:text-red-300",
  info: "bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300",
  gray: "bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-300",
}
export default function Badge({ statut, label, variant }) {
  const v = variant || "gray"
  const text = label || getStatutLabel(statut) || statut
  return <span className={"inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium " + variants[v]}>{text}</span>
}
'''

files["components/ui/StatCard.jsx"] = '''
export default function StatCard({ title, value, subtitle, icon, color = "blue" }) {
  const colors = {
    blue: "bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400",
    green: "bg-green-50 dark:bg-green-900/20 text-green-600 dark:text-green-400",
    yellow: "bg-yellow-50 dark:bg-yellow-900/20 text-yellow-600 dark:text-yellow-400",
    red: "bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400",
    purple: "bg-purple-50 dark:bg-purple-900/20 text-purple-600 dark:text-purple-400",
  }
  return (
    <div className="card flex items-center gap-4">
      {icon && <div className={"p-3 rounded-xl " + colors[color]}><span className="text-2xl">{icon}</span></div>}
      <div className="flex-1 min-w-0">
        <p className="text-sm text-gray-500 dark:text-gray-400 font-medium">{title}</p>
        <p className="text-2xl font-bold text-gray-900 dark:text-white mt-0.5">{value}</p>
        {subtitle && <p className="text-xs text-gray-400 dark:text-gray-500 mt-0.5">{subtitle}</p>}
      </div>
    </div>
  )
}
'''

files["components/ui/SearchBar.jsx"] = '''
export default function SearchBar({ value, onChange, placeholder = "Rechercher..." }) {
  return (
    <div className="relative">
      <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
        <svg className="h-4 w-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
      </div>
      <input type="text" value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} className="input pl-10" />
    </div>
  )
}
'''

files["components/ui/Pagination.jsx"] = '''
export default function Pagination({ page, pageSize, total, onPageChange }) {
  const totalPages = Math.ceil(total / pageSize)
  if (totalPages <= 1) return null
  return (
    <div className="flex items-center justify-between mt-4">
      <p className="text-sm text-gray-500 dark:text-gray-400">
        {(page - 1) * pageSize + 1}-{Math.min(page * pageSize, total)} sur {total}
      </p>
      <div className="flex gap-2">
        <button onClick={() => onPageChange(page - 1)} disabled={page === 1} className="btn-secondary px-3 py-1.5 text-sm disabled:opacity-40">Precedent</button>
        <span className="flex items-center px-3 text-sm text-gray-600 dark:text-gray-300">{page} / {totalPages}</span>
        <button onClick={() => onPageChange(page + 1)} disabled={page === totalPages} className="btn-secondary px-3 py-1.5 text-sm disabled:opacity-40">Suivant</button>
      </div>
    </div>
  )
}
'''

files["components/ui/Modal.jsx"] = '''
import { useEffect } from "react"
export default function Modal({ isOpen, onClose, title, children, size = "md" }) {
  useEffect(() => {
    if (isOpen) document.body.style.overflow = "hidden"
    else document.body.style.overflow = ""
    return () => { document.body.style.overflow = "" }
  }, [isOpen])
  if (!isOpen) return null
  const sizes = { sm: "max-w-md", md: "max-w-xl", lg: "max-w-3xl", xl: "max-w-5xl" }
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={onClose} />
      <div className={"relative w-full " + sizes[size] + " bg-white dark:bg-gray-900 rounded-2xl shadow-2xl border border-gray-200 dark:border-gray-800 max-h-[90vh] flex flex-col"}>
        <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-800">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">{title}</h2>
          <button onClick={onClose} className="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg">
            <svg className="w-5 h-5 text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <div className="overflow-y-auto flex-1 p-6">{children}</div>
      </div>
    </div>
  )
}
'''

files["components/layout/Sidebar.jsx"] = '''
import { NavLink } from "react-router-dom"
import useAuthStore from "../../store/authStore"
const nav = [
  { to: "/", label: "Dashboard", icon: "D" },
  { to: "/clients", label: "Clients", icon: "C" },
  { to: "/inventaire", label: "Inventaire", icon: "I" },
  { to: "/factures", label: "Factures", icon: "F" },
  { to: "/tickets", label: "Tickets", icon: "T" },
  { to: "/documents", label: "Documents", icon: "D" },
  { to: "/transactions", label: "Transactions", icon: "H" },
]
export default function Sidebar({ isOpen, onClose }) {
  const { user, logout } = useAuthStore()
  return (
    <>
      {isOpen && <div className="fixed inset-0 bg-black/50 z-20 lg:hidden" onClick={onClose} />}
      <aside className={"fixed top-0 left-0 h-full w-64 bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800 flex flex-col z-30 transition-transform duration-300 " + (isOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0")}>
        <div className="p-6 border-b border-gray-200 dark:border-gray-800">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-blue-600 rounded-xl flex items-center justify-center">
              <span className="text-white font-bold text-sm">ST</span>
            </div>
            <div>
              <h1 className="font-bold text-gray-900 dark:text-white text-sm">STCRM</h1>
              <p className="text-xs text-gray-500">v1.0</p>
            </div>
          </div>
        </div>
        <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
          {nav.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.to === "/"} onClick={onClose}
              className={({ isActive }) => "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors " + (isActive ? "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-400" : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800")}>
              <span className="w-6 h-6 flex items-center justify-center text-xs font-bold">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="p-4 border-t border-gray-200 dark:border-gray-800">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-8 h-8 bg-gray-200 dark:bg-gray-700 rounded-full flex items-center justify-center">
              <span className="text-xs font-bold">{user?.full_name?.charAt(0).toUpperCase() || "U"}</span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-gray-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-xs text-gray-500">{user?.is_admin ? "Admin" : "Utilisateur"}</p>
            </div>
          </div>
          <button onClick={logout} className="w-full btn-secondary text-sm py-2">Deconnexion</button>
        </div>
      </aside>
    </>
  )
}
'''

files["components/layout/Header.jsx"] = '''
import { useEffect, useState } from "react"
export default function Header({ onMenuToggle }) {
  const [dark, setDark] = useState(() => localStorage.getItem("theme") === "dark")
  useEffect(() => {
    if (dark) { document.documentElement.classList.add("dark"); localStorage.setItem("theme", "dark") }
    else { document.documentElement.classList.remove("dark"); localStorage.setItem("theme", "light") }
  }, [dark])
  return (
    <header className="h-16 bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800 flex items-center justify-between px-6 sticky top-0 z-10">
      <button onClick={onMenuToggle} className="lg:hidden p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg">
        <svg className="w-5 h-5 text-gray-600 dark:text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>
      <div className="flex-1" />
      <button onClick={() => setDark(!dark)} className="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg" title="Toggle theme">
        <span className="text-lg">{dark ? "☀️" : "🌙"}</span>
      </button>
    </header>
  )
}
'''

files["components/layout/Layout.jsx"] = '''
import { useState } from "react"
import { Outlet } from "react-router-dom"
import Sidebar from "./Sidebar"
import Header from "./Header"
export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="lg:ml-64 flex flex-col min-h-screen">
        <Header onMenuToggle={() => setSidebarOpen(!sidebarOpen)} />
        <main className="flex-1 p-6"><Outlet /></main>
      </div>
    </div>
  )
}
'''

files["pages/Login.jsx"] = '''
import { useState } from "react"
import { useNavigate } from "react-router-dom"
import API from "../api"
import useAuthStore from "../store/authStore"
export default function Login() {
  const navigate = useNavigate()
  const login = useAuthStore((s) => s.login)
  const [form, setForm] = useState({ email: "", password: "" })
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)
  const handleSubmit = async (e) => {
    e.preventDefault(); setLoading(true); setError("")
    try {
      const params = new URLSearchParams()
      params.append("username", form.email)
      params.append("password", form.password)
      const { data } = await API.post("/auth/login", params, { headers: { "Content-Type": "application/x-www-form-urlencoded" } })
      login(data.access_token, data.user)
      navigate("/")
    } catch { setError("Email ou mot de passe incorrect") }
    finally { setLoading(false) }
  }
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="w-14 h-14 bg-blue-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <span className="text-white font-bold text-xl">ST</span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">STCRM</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Connectez-vous a votre espace</p>
        </div>
        <div className="card">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 rounded-lg"><p className="text-sm text-red-600">{error}</p></div>}
            <div>
              <label className="label">Email</label>
              <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="votre@email.com" className="input" />
            </div>
            <div>
              <label className="label">Mot de passe</label>
              <input type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="..." className="input" />
            </div>
            <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">{loading ? "Connexion..." : "Se connecter"}</button>
          </form>
        </div>
      </div>
    </div>
  )
}
'''

files["pages/Dashboard.jsx"] = '''
import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import API from "../api"
import StatCard from "../components/ui/StatCard"
import { formatMoney } from "../utils/helpers"
import { PieChart, Pie, Cell, Legend, Tooltip, ResponsiveContainer } from "recharts"
export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()
  useEffect(() => {
    API.get("/clients/stats/global").then(({ data }) => setStats(data)).finally(() => setLoading(false))
  }, [])
  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" /></div>
  const pieData = stats ? [{ name: "Paye", value: stats.total_paye }, { name: "Solde restant", value: stats.solde_restant }] : []
  const COLORS = ["#0284c7", "#f59e0b"]
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
        <p className="text-gray-500 dark:text-gray-400 mt-1">Vue globale du systeme</p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard title="Total Clients" value={stats?.total_clients ?? 0} icon="C" color="blue" />
        <StatCard title="Total Facture" value={formatMoney(stats?.total_ttc)} icon="F" color="purple" subtitle={stats?.total_factures + " factures"} />
        <StatCard title="Total Encaisse" value={formatMoney(stats?.total_paye)} icon="P" color="green" />
        <StatCard title="Solde Restant" value={formatMoney(stats?.solde_restant)} icon="S" color="yellow" />
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard title="Tickets Ouverts" value={stats?.tickets_ouverts ?? 0} icon="T" color="red" />
        <StatCard title="Series Disponibles" value={stats?.series_disponibles ?? 0} icon="I" color="blue" />
        <StatCard title="Documents" value={stats?.total_documents ?? 0} icon="D" color="purple" />
        <StatCard title="Taux Recouvrement" value={stats?.total_ttc > 0 ? Math.round((stats.total_paye / stats.total_ttc) * 100) + "%" : "0%"} icon="R" color="green" />
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="card">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4">Repartition Financiere</h2>
          {stats?.total_ttc > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={70} outerRadius={100} paddingAngle={4} dataKey="value">
                  {pieData.map((_, index) => <Cell key={index} fill={COLORS[index]} />)}
                </Pie>
                <Tooltip formatter={(value) => formatMoney(value)} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : <div className="h-64 flex items-center justify-center text-gray-400">Aucune donnee financiere</div>}
        </div>
        <div className="card">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4">Acces Rapide</h2>
          <div className="grid grid-cols-2 gap-3">
            {[
              { label: "Clients", path: "/clients", color: "bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300" },
              { label: "Factures", path: "/factures", color: "bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-300" },
              { label: "Tickets", path: "/tickets", color: "bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300" },
              { label: "Inventaire", path: "/inventaire", color: "bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-300" },
              { label: "Documents", path: "/documents", color: "bg-yellow-50 dark:bg-yellow-900/20 text-yellow-700 dark:text-yellow-300" },
              { label: "Transactions", path: "/transactions", color: "bg-gray-50 dark:bg-gray-800 text-gray-700 dark:text-gray-300" },
            ].map((item) => (
              <button key={item.path} onClick={() => navigate(item.path)} className={"flex items-center justify-center p-4 rounded-xl transition-colors text-sm font-medium " + item.color}>
                {item.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
'''

files["pages/clients/ClientsList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate } from "../../utils/helpers"
const emptyForm = { type: "particulier", nom: "", prenom: "", code_pos: "", nom_pos: "", telephone: "", email: "", zone: "", secteur: "", adresse: "", responsable: "", cin_responsable: "", rne: "", matricule_fiscale: "", date_creation: "", date_suspension: "" }
export default function ClientsList() {
  const navigate = useNavigate()
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [typeFilter, setTypeFilter] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editClient, setEditClient] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)
  const fetchClients = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (search) params.search = search
      if (typeFilter) params.type = typeFilter
      const { data } = await API.get("/clients/", { params })
      setClients(data.results); setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, search, typeFilter])
  useEffect(() => { fetchClients() }, [fetchClients])
  useEffect(() => { setPage(1) }, [search, typeFilter])
  const openCreate = () => { setEditClient(null); setForm(emptyForm); setModalOpen(true) }
  const openEdit = (c, e) => {
    e.stopPropagation(); setEditClient(c)
    setForm({ type: c.type, nom: c.nom || "", prenom: c.prenom || "", code_pos: c.code_pos || "", nom_pos: c.nom_pos || "", telephone: c.telephone || "", email: c.email || "", zone: c.zone || "", secteur: c.secteur || "", adresse: c.adresse || "", responsable: c.responsable || "", cin_responsable: c.cin_responsable || "", rne: c.rne || "", matricule_fiscale: c.matricule_fiscale || "", date_creation: c.date_creation || "", date_suspension: c.date_suspension || "" })
    setModalOpen(true)
  }
  const handleSave = async () => {
    setSaving(true)
    try {
      const payload = { ...form }
      if (!payload.date_creation) delete payload.date_creation
      if (!payload.date_suspension) delete payload.date_suspension
      if (editClient) await API.put("/clients/" + editClient.id, payload)
      else await API.post("/clients/", payload)
      setModalOpen(false); fetchClients()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") }
    finally { setSaving(false) }
  }
  const handleDelete = async (id, e) => {
    e.stopPropagation()
    if (!window.confirm("Supprimer ce client ?")) return
    await API.delete("/clients/" + id); fetchClients()
  }
  const clientName = (c) => c.type === "pos" ? (c.nom_pos || "POS") : ((c.prenom || "") + " " + (c.nom || "")).trim() || "—"
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Clients</h1><p className="text-gray-500 mt-1">{total} client(s)</p></div>
        <button onClick={openCreate} className="btn-primary">+ Nouveau Client</button>
      </div>
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..." /></div>
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="input w-auto min-w-[150px]">
          <option value="">Tous les types</option>
          <option value="particulier">Particulier</option>
          <option value="pos">POS</option>
        </select>
      </div>
      <div className="card p-0 overflow-hidden">
        <div className="table-container">
          <table className="table">
            <thead><tr><th>Client</th><th>Type</th><th>Telephone</th><th>Zone</th><th>Date creation</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={6} className="text-center py-12 text-gray-400">Chargement...</td></tr>
                : clients.length === 0 ? <tr><td colSpan={6} className="text-center py-12 text-gray-400">Aucun client</td></tr>
                : clients.map((c) => (
                  <tr key={c.id} onClick={() => navigate("/clients/" + c.id)} className="cursor-pointer">
                    <td><div className="font-medium text-gray-900 dark:text-white">{clientName(c)}</div>{c.email && <div className="text-xs text-gray-400">{c.email}</div>}</td>
                    <td><Badge statut={c.type} variant={c.type === "pos" ? "info" : "gray"} /></td>
                    <td className="text-gray-600 dark:text-gray-400">{c.telephone || "—"}</td>
                    <td className="text-gray-600 dark:text-gray-400">{[c.zone, c.secteur].filter(Boolean).join(" / ") || "—"}</td>
                    <td className="text-gray-600 dark:text-gray-400">{formatDate(c.date_creation)}</td>
                    <td>
                      <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                        <button onClick={(e) => openEdit(c, e)} className="btn-secondary px-3 py-1.5 text-xs">Modifier</button>
                        <button onClick={(e) => handleDelete(c.id, e)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
                      </div>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>
      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title={editClient ? "Modifier le client" : "Nouveau client"} size="lg">
        <div className="space-y-4">
          <div><label className="label">Type</label><select className="input" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}><option value="particulier">Particulier</option><option value="pos">POS</option></select></div>
          {form.type === "pos" ? (
            <div className="grid grid-cols-2 gap-4">
              <div><label className="label">Code POS</label><input className="input" value={form.code_pos} onChange={(e) => setForm({ ...form, code_pos: e.target.value })} /></div>
              <div><label className="label">Nom POS</label><input className="input" value={form.nom_pos} onChange={(e) => setForm({ ...form, nom_pos: e.target.value })} /></div>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-4">
              <div><label className="label">Prenom</label><input className="input" value={form.prenom} onChange={(e) => setForm({ ...form, prenom: e.target.value })} /></div>
              <div><label className="label">Nom</label><input className="input" value={form.nom} onChange={(e) => setForm({ ...form, nom: e.target.value })} /></div>
            </div>
          )}
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Telephone</label><input className="input" value={form.telephone} onChange={(e) => setForm({ ...form, telephone: e.target.value })} /></div>
            <div><label className="label">Email</label><input className="input" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Zone</label><input className="input" value={form.zone} onChange={(e) => setForm({ ...form, zone: e.target.value })} /></div>
            <div><label className="label">Secteur</label><input className="input" value={form.secteur} onChange={(e) => setForm({ ...form, secteur: e.target.value })} /></div>
          </div>
          <div><label className="label">Adresse</label><input className="input" value={form.adresse} onChange={(e) => setForm({ ...form, adresse: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Responsable</label><input className="input" value={form.responsable} onChange={(e) => setForm({ ...form, responsable: e.target.value })} /></div>
            <div><label className="label">CIN</label><input className="input" value={form.cin_responsable} onChange={(e) => setForm({ ...form, cin_responsable: e.target.value })} /></div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">RNE</label><input className="input" value={form.rne} onChange={(e) => setForm({ ...form, rne: e.target.value })} /></div>
            <div><label className="label">Matricule Fiscale</label><input className="input" value={form.matricule_fiscale} onChange={(e) => setForm({ ...form, matricule_fiscale: e.target.value })} /></div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Date creation</label><input className="input" type="date" value={form.date_creation} onChange={(e) => setForm({ ...form, date_creation: e.target.value })} /></div>
            <div><label className="label">Date suspension</label><input className="input" type="date" value={form.date_suspension} onChange={(e) => setForm({ ...form, date_suspension: e.target.value })} /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving} className="btn-primary">{saving ? "Enregistrement..." : editClient ? "Modifier" : "Creer"}</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

files["pages/clients/ClientDetail.jsx"] = '''
import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import API from "../../api"
import Badge from "../../components/ui/Badge"
import StatCard from "../../components/ui/StatCard"
import { formatDate, formatDateTime, formatMoney, getStatutBadge, getStatutLabel } from "../../utils/helpers"
export default function ClientDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState("overview")
  useEffect(() => {
    API.get("/clients/" + id + "/overview").then(({ data }) => setData(data)).finally(() => setLoading(false))
  }, [id])
  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" /></div>
  if (!data) return <div className="text-center py-12 text-gray-400">Client introuvable</div>
  const { client, stats_financier, stats_tickets, dernieres_factures, derniers_paiements, derniers_tickets, derniers_documents, dernieres_transactions } = data
  const clientName = client.type === "pos" ? (client.nom_pos || "POS") : ((client.prenom || "") + " " + (client.nom || "")).trim() || "Client"
  const tabs = [
    { key: "overview", label: "Vue globale" },
    { key: "factures", label: "Factures" },
    { key: "paiements", label: "Paiements" },
    { key: "tickets", label: "Tickets" },
    { key: "documents", label: "Documents" },
    { key: "transactions", label: "Transactions" },
  ]
  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate("/clients")} className="btn-secondary px-3 py-2">Retour</button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{clientName}</h1>
            <div className="flex items-center gap-2 mt-1">
              <Badge statut={client.type} variant={client.type === "pos" ? "info" : "gray"} />
              {client.telephone && <span className="text-sm text-gray-500">{client.telephone}</span>}
            </div>
          </div>
        </div>
      </div>
      <div className="card">
        <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Informations</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          {[
            { label: "Email", value: client.email },
            { label: "Zone", value: client.zone },
            { label: "Secteur", value: client.secteur },
            { label: "Adresse", value: client.adresse },
            { label: "Responsable", value: client.responsable },
            { label: "CIN", value: client.cin_responsable },
            { label: "RNE", value: client.rne },
            { label: "Matricule Fiscale", value: client.matricule_fiscale },
            { label: "Date creation", value: formatDate(client.date_creation) },
            { label: "Date suspension", value: formatDate(client.date_suspension) },
          ].map(({ label, value }) => (
            <div key={label}>
              <p className="text-gray-400 text-xs">{label}</p>
              <p className="font-medium text-gray-800 dark:text-gray-200 mt-0.5">{value || "—"}</p>
            </div>
          ))}
        </div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard title="Total Facture" value={formatMoney(stats_financier.total_ttc)} icon="F" color="purple" />
        <StatCard title="Total Paye" value={formatMoney(stats_financier.total_paye)} icon="P" color="green" />
        <StatCard title="Solde Restant" value={formatMoney(stats_financier.solde_restant)} icon="S" color="yellow" />
        <StatCard title="Tickets Ouverts" value={stats_tickets.ouverts + stats_tickets.en_cours} icon="T" color="red" />
      </div>
      <div className="border-b border-gray-200 dark:border-gray-800">
        <div className="flex gap-1 overflow-x-auto">
          {tabs.map((t) => (
            <button key={t.key} onClick={() => setTab(t.key)} className={"px-4 py-2.5 text-sm font-medium whitespace-nowrap border-b-2 transition-colors " + (tab === t.key ? "border-blue-600 text-blue-600" : "border-transparent text-gray-500 hover:text-gray-700")}>
              {t.label}
            </button>
          ))}
        </div>
      </div>
      {tab === "overview" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="card">
            <h3 className="font-semibold text-gray-900 dark:text-white mb-3">Dernieres factures</h3>
            <div className="space-y-2">
              {dernieres_factures.length === 0 ? <p className="text-gray-400 text-sm">Aucune facture</p> : dernieres_factures.map((f) => (
                <div key={f.id} className="flex items-center justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                  <div><p className="text-sm font-medium">{f.numero}</p><p className="text-xs text-gray-400">{formatDate(f.date_emission)}</p></div>
                  <div className="text-right"><Badge statut={f.statut} variant={getStatutBadge(f.statut)} /><p className="text-xs text-gray-500 mt-1">{formatMoney(f.total_ttc)}</p></div>
                </div>
              ))}
            </div>
          </div>
          <div className="card">
            <h3 className="font-semibold text-gray-900 dark:text-white mb-3">Derniers tickets</h3>
            <div className="space-y-2">
              {derniers_tickets.length === 0 ? <p className="text-gray-400 text-sm">Aucun ticket</p> : derniers_tickets.map((t) => (
                <div key={t.id} className="flex items-center justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
                  <div><p className="text-sm font-medium">{t.titre}</p><p className="text-xs text-gray-400">{t.numero}</p></div>
                  <Badge statut={t.statut} variant={getStatutBadge(t.statut)} />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
      {tab === "factures" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Statut</th><th>Total TTC</th><th>Paye</th><th>Solde</th><th>Date</th></tr></thead>
            <tbody>
              {dernieres_factures.length === 0 ? <tr><td colSpan={6} className="text-center py-8 text-gray-400">Aucune facture</td></tr>
                : dernieres_factures.map((f) => (
                  <tr key={f.id}>
                    <td className="font-medium">{f.numero}</td>
                    <td><Badge statut={f.statut} variant={getStatutBadge(f.statut)} /></td>
                    <td>{formatMoney(f.total_ttc)}</td>
                    <td className="text-green-600">{formatMoney(f.total_paye ?? 0)}</td>
                    <td className="text-yellow-600">{formatMoney(f.solde_restant)}</td>
                    <td>{formatDate(f.date_emission)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
      {tab === "paiements" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Montant</th><th>Mode</th><th>Date</th></tr></thead>
            <tbody>
              {derniers_paiements.length === 0 ? <tr><td colSpan={4} className="text-center py-8 text-gray-400">Aucun paiement</td></tr>
                : derniers_paiements.map((p) => (
                  <tr key={p.id}>
                    <td className="font-medium">{p.numero}</td>
                    <td className="text-green-600 font-medium">{formatMoney(p.montant)}</td>
                    <td><Badge statut={p.mode} variant="info" /></td>
                    <td>{formatDate(p.date_paiement)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
      {tab === "tickets" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Titre</th><th>Priorite</th><th>Statut</th><th>Date</th></tr></thead>
            <tbody>
              {derniers_tickets.length === 0 ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Aucun ticket</td></tr>
                : derniers_tickets.map((t) => (
                  <tr key={t.id} onClick={() => navigate("/tickets/" + t.id)} className="cursor-pointer">
                    <td className="font-medium">{t.numero}</td>
                    <td>{t.titre}</td>
                    <td><Badge statut={t.priorite} variant={t.priorite === "urgente" ? "danger" : t.priorite === "haute" ? "warning" : "gray"} /></td>
                    <td><Badge statut={t.statut} variant={getStatutBadge(t.statut)} /></td>
                    <td>{formatDate(t.date_ouverture)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
      {tab === "documents" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Nom</th><th>Type</th><th>Fichier</th><th>Date</th><th>Action</th></tr></thead>
            <tbody>
              {derniers_documents.length === 0 ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Aucun document</td></tr>
                : derniers_documents.map((d) => (
                  <tr key={d.id}>
                    <td className="font-medium">{d.nom}</td>
                    <td><Badge statut={d.type} variant="info" /></td>
                    <td className="text-gray-400 text-xs">{d.fichier_nom_original}</td>
                    <td>{formatDateTime(d.created_at)}</td>
                    <td><a href={"http://127.0.0.1:8800/documents/" + d.id + "/telecharger"} target="_blank" rel="noreferrer" className="btn-secondary px-3 py-1 text-xs">Telecharger</a></td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
      {tab === "transactions" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Type</th><th>Description</th><th>Montant</th><th>Date</th></tr></thead>
            <tbody>
              {dernieres_transactions.length === 0 ? <tr><td colSpan={4} className="text-center py-8 text-gray-400">Aucune transaction</td></tr>
                : dernieres_transactions.map((t) => (
                  <tr key={t.id}>
                    <td><Badge statut={t.type} variant="info" label={getStatutLabel(t.type)} /></td>
                    <td className="text-gray-600 dark:text-gray-400 text-sm">{t.description}</td>
                    <td className={t.montant ? "font-medium text-green-600" : "text-gray-400"}>{t.montant ? formatMoney(t.montant) : "—"}</td>
                    <td>{formatDateTime(t.created_at)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
'''

files["pages/inventory/InventoryList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, getStatutBadge } from "../../utils/helpers"
export default function InventoryList() {
  const [tab, setTab] = useState("produits")
  const [produits, setProduits] = useState([])
  const [lots, setLots] = useState([])
  const [series, setSeries] = useState([])
  const [categories, setCategories] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [modalType, setModalType] = useState("")
  const [saving, setSaving] = useState(false)
  const [produitForm, setProduitForm] = useState({ nom: "", description: "", reference: "", prix_unitaire: "", categorie_id: "" })
  const [lotForm, setLotForm] = useState({ produit_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" })
  const [categorieForm, setCategorieForm] = useState({ nom: "", description: "" })
  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const { data: cats } = await API.get("/inventaire/categories")
      setCategories(cats)
      if (tab === "produits") {
        const params = { page, page_size: 20 }
        if (search) params.search = search
        const { data } = await API.get("/inventaire/produits", { params })
        setProduits(data.results); setTotal(data.total)
      } else if (tab === "lots") {
        const { data } = await API.get("/inventaire/lots")
        setLots(data); setTotal(data.length)
      } else {
        const params = { page, page_size: 50 }
        if (search) params.search = search
        const { data } = await API.get("/inventaire/series", { params })
        setSeries(data.results); setTotal(data.total)
      }
    } finally { setLoading(false) }
  }, [tab, page, search])
  useEffect(() => { fetchData() }, [fetchData])
  useEffect(() => { setPage(1) }, [tab, search])
  const quantite = lotForm.kit_debut && lotForm.kit_fin ? Math.max(0, parseInt(lotForm.kit_fin) - parseInt(lotForm.kit_debut) + 1) : 0
  const handleSaveProduit = async () => {
    setSaving(true)
    try {
      const payload = { ...produitForm }
      if (!payload.prix_unitaire) delete payload.prix_unitaire
      if (!payload.categorie_id) delete payload.categorie_id
      await API.post("/inventaire/produits", payload)
      setModalOpen(false); setProduitForm({ nom: "", description: "", reference: "", prix_unitaire: "", categorie_id: "" }); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") } finally { setSaving(false) }
  }
  const handleSaveLot = async () => {
    setSaving(true)
    try {
      await API.post("/inventaire/lots", { ...lotForm, produit_id: parseInt(lotForm.produit_id) })
      setModalOpen(false); setLotForm({ produit_id: "", kit_debut: "", kit_fin: "", date_lot: "", notes: "" }); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") } finally { setSaving(false) }
  }
  const handleSaveCategorie = async () => {
    setSaving(true)
    try {
      await API.post("/inventaire/categories", categorieForm)
      setModalOpen(false); setCategorieForm({ nom: "", description: "" }); fetchData()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") } finally { setSaving(false) }
  }
  const handleDeleteProduit = async (id) => { if (!window.confirm("Supprimer ?")) return; await API.delete("/inventaire/produits/" + id); fetchData() }
  const handleDeleteLot = async (id) => { if (!window.confirm("Supprimer ce lot et toutes ses series ?")) return; await API.delete("/inventaire/lots/" + id); fetchData() }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Inventaire</h1><p className="text-gray-500 mt-1">{total} element(s)</p></div>
        <div className="flex gap-2">
          <button onClick={() => { setModalType("categorie"); setModalOpen(true) }} className="btn-secondary text-sm">+ Categorie</button>
          <button onClick={() => { setModalType("produit"); setModalOpen(true) }} className="btn-secondary text-sm">+ Produit</button>
          <button onClick={() => { setModalType("lot"); setModalOpen(true) }} className="btn-primary text-sm">+ Lot</button>
        </div>
      </div>
      <div className="flex gap-1 border-b border-gray-200 dark:border-gray-800">
        {["produits", "lots", "series"].map((t) => (
          <button key={t} onClick={() => setTab(t)} className={"px-4 py-2.5 text-sm font-medium capitalize border-b-2 transition-colors " + (tab === t ? "border-blue-600 text-blue-600" : "border-transparent text-gray-500 hover:text-gray-700")}>
            {t}
          </button>
        ))}
      </div>
      {(tab === "produits" || tab === "series") && <SearchBar value={search} onChange={setSearch} placeholder={"Rechercher un " + (tab === "produits" ? "produit" : "numero")} />}
      {tab === "produits" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Reference</th><th>Categorie</th><th>Prix</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Chargement...</td></tr>
                : produits.length === 0 ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Aucun produit</td></tr>
                : produits.map((p) => (
                  <tr key={p.id}>
                    <td><div className="font-medium">{p.nom}</div>{p.description && <div className="text-xs text-gray-400">{p.description}</div>}</td>
                    <td className="text-gray-500">{p.reference || "—"}</td>
                    <td>{categories.find((c) => c.id === p.categorie_id)?.nom || "—"}</td>
                    <td>{p.prix_unitaire ? p.prix_unitaire + " TND" : "—"}</td>
                    <td><button onClick={() => handleDeleteProduit(p.id)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button></td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage} /></div>
        </div>
      )}
      {tab === "lots" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Produit</th><th>Kit debut</th><th>Kit fin</th><th>Qte</th><th>Disponible</th><th>Transfere</th><th>Injecte</th><th>Date</th><th>Actions</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={9} className="text-center py-8 text-gray-400">Chargement...</td></tr>
                : lots.length === 0 ? <tr><td colSpan={9} className="text-center py-8 text-gray-400">Aucun lot</td></tr>
                : lots.map((l) => (
                  <tr key={l.id}>
                    <td className="font-medium">{produits.find((p) => p.id === l.produit_id)?.nom || "Produit #" + l.produit_id}</td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_debut}</code></td>
                    <td><code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{l.kit_fin}</code></td>
                    <td className="font-bold">{l.quantite}</td>
                    <td className="text-green-600 font-medium">{l.total_disponible}</td>
                    <td className="text-yellow-600 font-medium">{l.total_transfere}</td>
                    <td className="text-blue-600 font-medium">{l.total_injecte}</td>
                    <td>{formatDate(l.date_lot)}</td>
                    <td><button onClick={() => handleDeleteLot(l.id)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button></td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
      {tab === "series" && (
        <div className="card p-0 overflow-hidden">
          <table className="table">
            <thead><tr><th>Numero</th><th>Statut</th><th>Destination</th><th>Date transfert</th><th>Date injection</th></tr></thead>
            <tbody>
              {loading ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Chargement...</td></tr>
                : series.length === 0 ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Aucune serie</td></tr>
                : series.map((s) => (
                  <tr key={s.id}>
                    <td><code className="text-sm font-mono">{s.numero}</code></td>
                    <td><Badge statut={s.statut} variant={getStatutBadge(s.statut)} /></td>
                    <td className="text-gray-500">{s.destination_injection || "—"}</td>
                    <td>{formatDate(s.date_transfert)}</td>
                    <td>{formatDate(s.date_injection)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
          <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={50} total={total} onPageChange={setPage} /></div>
        </div>
      )}
      <Modal isOpen={modalOpen && modalType === "produit"} onClose={() => setModalOpen(false)} title="Nouveau produit">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={produitForm.nom} onChange={(e) => setProduitForm({ ...produitForm, nom: e.target.value })} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={produitForm.description} onChange={(e) => setProduitForm({ ...produitForm, description: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Reference</label><input className="input" value={produitForm.reference} onChange={(e) => setProduitForm({ ...produitForm, reference: e.target.value })} /></div>
            <div><label className="label">Prix (TND)</label><input className="input" type="number" value={produitForm.prix_unitaire} onChange={(e) => setProduitForm({ ...produitForm, prix_unitaire: e.target.value })} /></div>
          </div>
          <div><label className="label">Categorie</label><select className="input" value={produitForm.categorie_id} onChange={(e) => setProduitForm({ ...produitForm, categorie_id: e.target.value })}><option value="">Sans categorie</option>{categories.map((c) => <option key={c.id} value={c.id}>{c.nom}</option>)}</select></div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveProduit} disabled={saving || !produitForm.nom} className="btn-primary">{saving ? "Enregistrement..." : "Creer"}</button>
          </div>
        </div>
      </Modal>
      <Modal isOpen={modalOpen && modalType === "lot"} onClose={() => setModalOpen(false)} title="Nouveau lot">
        <div className="space-y-4">
          <div><label className="label">Produit *</label><select className="input" value={lotForm.produit_id} onChange={(e) => setLotForm({ ...lotForm, produit_id: e.target.value })}><option value="">Selectionner un produit</option>{produits.map((p) => <option key={p.id} value={p.id}>{p.nom}</option>)}</select></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Kit debut *</label><input className="input" type="number" value={lotForm.kit_debut} onChange={(e) => setLotForm({ ...lotForm, kit_debut: e.target.value })} placeholder="001" /></div>
            <div><label className="label">Kit fin *</label><input className="input" type="number" value={lotForm.kit_fin} onChange={(e) => setLotForm({ ...lotForm, kit_fin: e.target.value })} placeholder="010" /></div>
          </div>
          {quantite > 0 && <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg"><p className="text-sm text-blue-700 dark:text-blue-300">{quantite} series seront generees</p></div>}
          <div><label className="label">Date du lot</label><input className="input" type="date" value={lotForm.date_lot} onChange={(e) => setLotForm({ ...lotForm, date_lot: e.target.value })} /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={lotForm.notes} onChange={(e) => setLotForm({ ...lotForm, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveLot} disabled={saving || !lotForm.produit_id || !lotForm.kit_debut || !lotForm.kit_fin} className="btn-primary">{saving ? "Generation..." : "Creer (" + quantite + " series)"}</button>
          </div>
        </div>
      </Modal>
      <Modal isOpen={modalOpen && modalType === "categorie"} onClose={() => setModalOpen(false)} title="Nouvelle categorie">
        <div className="space-y-4">
          <div><label className="label">Nom *</label><input className="input" value={categorieForm.nom} onChange={(e) => setCategorieForm({ ...categorieForm, nom: e.target.value })} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={2} value={categorieForm.description} onChange={(e) => setCategorieForm({ ...categorieForm, description: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSaveCategorie} disabled={saving || !categorieForm.nom} className="btn-primary">{saving ? "Enregistrement..." : "Creer"}</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

files["pages/invoices/InvoicesList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney, getStatutBadge } from "../../utils/helpers"
const emptyForm = { type: "facture", client_id: "", date_emission: new Date().toISOString().split("T")[0], date_echeance: "", tva_taux: 19, notes: "", lignes: [{ designation: "", quantite: 1, prix_unitaire: 0 }] }
export default function InvoicesList() {
  const navigate = useNavigate()
  const [invoices, setInvoices] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [statutFilter, setStatutFilter] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)
  const fetchInvoices = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (search) params.search = search
      if (statutFilter) params.statut = statutFilter
      const { data } = await API.get("/factures/", { params })
      setInvoices(data.results); setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, search, statutFilter])
  useEffect(() => { fetchInvoices() }, [fetchInvoices])
  useEffect(() => { API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results)) }, [])
  useEffect(() => { setPage(1) }, [search, statutFilter])
  const addLigne = () => setForm({ ...form, lignes: [...form.lignes, { designation: "", quantite: 1, prix_unitaire: 0 }] })
  const removeLigne = (i) => setForm({ ...form, lignes: form.lignes.filter((_, idx) => idx !== i) })
  const updateLigne = (i, key, val) => { const lignes = [...form.lignes]; lignes[i] = { ...lignes[i], [key]: val }; setForm({ ...form, lignes }) }
  const sousTotal = form.lignes.reduce((acc, l) => acc + (parseFloat(l.quantite) || 0) * (parseFloat(l.prix_unitaire) || 0), 0)
  const tva = sousTotal * (parseFloat(form.tva_taux) || 0) / 100
  const totalTTC = sousTotal + tva
  const handleSave = async () => {
    setSaving(true)
    try {
      const payload = { ...form, client_id: parseInt(form.client_id), tva_taux: parseFloat(form.tva_taux), lignes: form.lignes.map((l) => ({ designation: l.designation, quantite: parseFloat(l.quantite), prix_unitaire: parseFloat(l.prix_unitaire) })) }
      if (!payload.date_echeance) delete payload.date_echeance
      await API.post("/factures/", payload)
      setModalOpen(false); setForm(emptyForm); fetchInvoices()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") } finally { setSaving(false) }
  }
  const clientName = (id) => { const c = clients.find((c) => c.id === id); return c ? (c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()) : "Client #" + id }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Factures</h1><p className="text-gray-500 mt-1">{total} facture(s)</p></div>
        <button onClick={() => { setForm(emptyForm); setModalOpen(true) }} className="btn-primary">+ Nouvelle Facture</button>
      </div>
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher par numero..." /></div>
        <select value={statutFilter} onChange={(e) => setStatutFilter(e.target.value)} className="input w-auto min-w-[160px]">
          <option value="">Tous les statuts</option>
          <option value="brouillon">Brouillon</option>
          <option value="envoyee">Envoyee</option>
          <option value="payee">Payee</option>
          <option value="partiellement_payee">Partiel</option>
          <option value="annulee">Annulee</option>
        </select>
      </div>
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>Numero</th><th>Client</th><th>Type</th><th>Statut</th><th>Total TTC</th><th>Solde</th><th>Date</th></tr></thead>
          <tbody>
            {loading ? <tr><td colSpan={7} className="text-center py-8 text-gray-400">Chargement...</td></tr>
              : invoices.length === 0 ? <tr><td colSpan={7} className="text-center py-8 text-gray-400">Aucune facture</td></tr>
              : invoices.map((inv) => (
                <tr key={inv.id} onClick={() => navigate("/factures/" + inv.id)} className="cursor-pointer">
                  <td className="font-medium text-blue-600">{inv.numero}</td>
                  <td>{clientName(inv.client_id)}</td>
                  <td><Badge statut={inv.type} variant="gray" /></td>
                  <td><Badge statut={inv.statut} variant={getStatutBadge(inv.statut)} /></td>
                  <td className="font-medium">{formatMoney(inv.total_ttc)}</td>
                  <td className={inv.solde_restant > 0 ? "text-yellow-600 font-medium" : "text-green-600"}>{formatMoney(inv.solde_restant)}</td>
                  <td>{formatDate(inv.date_emission)}</td>
                </tr>
              ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage} /></div>
      </div>
      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title="Nouvelle facture" size="xl">
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Type</label><select className="input" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}><option value="facture">Facture</option><option value="devis">Devis</option></select></div>
            <div><label className="label">Client *</label><select className="input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })}><option value="">Selectionner</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()}</option>)}</select></div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div><label className="label">Date emission</label><input className="input" type="date" value={form.date_emission} onChange={(e) => setForm({ ...form, date_emission: e.target.value })} /></div>
            <div><label className="label">Date echeance</label><input className="input" type="date" value={form.date_echeance} onChange={(e) => setForm({ ...form, date_echeance: e.target.value })} /></div>
            <div><label className="label">TVA (%)</label><input className="input" type="number" value={form.tva_taux} onChange={(e) => setForm({ ...form, tva_taux: e.target.value })} /></div>
          </div>
          <div>
            <div className="flex items-center justify-between mb-2"><label className="label mb-0">Lignes</label><button onClick={addLigne} className="btn-secondary text-xs px-3 py-1">+ Ajouter</button></div>
            <div className="space-y-2">
              {form.lignes.map((ligne, i) => (
                <div key={i} className="grid grid-cols-12 gap-2 items-center">
                  <div className="col-span-6"><input className="input text-sm" placeholder="Designation" value={ligne.designation} onChange={(e) => updateLigne(i, "designation", e.target.value)} /></div>
                  <div className="col-span-2"><input className="input text-sm" type="number" placeholder="Qte" value={ligne.quantite} onChange={(e) => updateLigne(i, "quantite", e.target.value)} /></div>
                  <div className="col-span-3"><input className="input text-sm" type="number" placeholder="Prix" value={ligne.prix_unitaire} onChange={(e) => updateLigne(i, "prix_unitaire", e.target.value)} /></div>
                  <div className="col-span-1 flex justify-center">{form.lignes.length > 1 && <button onClick={() => removeLigne(i)} className="text-red-500 text-lg font-bold">x</button>}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="bg-gray-50 dark:bg-gray-800 rounded-xl p-4 space-y-1.5">
            <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400"><span>Sous-total HT</span><span>{sousTotal.toFixed(3)} TND</span></div>
            <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400"><span>TVA ({form.tva_taux}%)</span><span>{tva.toFixed(3)} TND</span></div>
            <div className="flex justify-between font-bold text-gray-900 dark:text-white border-t border-gray-200 dark:border-gray-700 pt-1.5"><span>Total TTC</span><span>{totalTTC.toFixed(3)} TND</span></div>
          </div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving || !form.client_id || form.lignes.some((l) => !l.designation)} className="btn-primary">{saving ? "Enregistrement..." : "Creer la facture"}</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

files["pages/invoices/InvoiceDetail.jsx"] = '''
import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import API from "../../api"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatMoney, getStatutBadge } from "../../utils/helpers"
export default function InvoiceDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [invoice, setInvoice] = useState(null)
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(true)
  const [payModal, setPayModal] = useState(false)
  const [payForm, setPayForm] = useState({ montant: "", mode: "especes", date_paiement: new Date().toISOString().split("T")[0], reference: "", notes: "" })
  const [saving, setSaving] = useState(false)
  const fetchInvoice = () => { API.get("/factures/" + id).then(({ data }) => setInvoice(data)).finally(() => setLoading(false)) }
  useEffect(() => { fetchInvoice(); API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results)) }, [id])
  const handlePay = async () => {
    setSaving(true)
    try {
      await API.post("/factures/paiements/", { invoice_id: parseInt(id), client_id: invoice.client_id, montant: parseFloat(payForm.montant), mode: payForm.mode, date_paiement: payForm.date_paiement, reference: payForm.reference || undefined, notes: payForm.notes || undefined })
      setPayModal(false); fetchInvoice()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") } finally { setSaving(false) }
  }
  const handleAnnuler = async () => { if (!window.confirm("Annuler cette facture ?")) return; await API.put("/factures/" + id, { statut: "annulee" }); fetchInvoice() }
  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" /></div>
  if (!invoice) return <div className="text-center py-12 text-gray-400">Facture introuvable</div>
  const client = clients.find((c) => c.id === invoice.client_id)
  const clientName = client ? (client.type === "pos" ? client.nom_pos : ((client.prenom || "") + " " + (client.nom || "")).trim()) : "Client #" + invoice.client_id
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate("/factures")} className="btn-secondary px-3 py-2">Retour</button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{invoice.numero}</h1>
            <div className="flex items-center gap-2 mt-1"><Badge statut={invoice.statut} variant={getStatutBadge(invoice.statut)} /><Badge statut={invoice.type} variant="gray" /></div>
          </div>
        </div>
        <div className="flex gap-2">
          {invoice.statut !== "annulee" && invoice.statut !== "payee" && <button onClick={() => setPayModal(true)} className="btn-primary">Enregistrer paiement</button>}
          {invoice.statut !== "annulee" && <button onClick={handleAnnuler} className="btn-danger">Annuler</button>}
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Informations</h2>
          <div className="space-y-2 text-sm">
            {[{ label: "Client", value: clientName }, { label: "Date emission", value: formatDate(invoice.date_emission) }, { label: "Date echeance", value: formatDate(invoice.date_echeance) }, { label: "Notes", value: invoice.notes }].map(({ label, value }) => (
              <div key={label} className="flex justify-between"><span className="text-gray-400">{label}</span><span className="font-medium">{value || "—"}</span></div>
            ))}
          </div>
        </div>
        <div className="card">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Recapitulatif</h2>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between"><span className="text-gray-400">Sous-total HT</span><span>{formatMoney(invoice.sous_total)}</span></div>
            <div className="flex justify-between"><span className="text-gray-400">TVA ({invoice.tva_taux}%)</span><span>{formatMoney(invoice.tva)}</span></div>
            <div className="flex justify-between font-bold text-base border-t border-gray-200 dark:border-gray-700 pt-2 mt-2"><span>Total TTC</span><span>{formatMoney(invoice.total_ttc)}</span></div>
            <div className="flex justify-between text-green-600"><span>Total paye</span><span className="font-medium">{formatMoney(invoice.total_paye)}</span></div>
            <div className="flex justify-between text-yellow-600 font-bold"><span>Solde restant</span><span>{formatMoney(invoice.solde_restant)}</span></div>
          </div>
        </div>
      </div>
      <div className="card p-0 overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-800"><h2 className="font-semibold text-gray-900 dark:text-white">Lignes de facturation</h2></div>
        <table className="table">
          <thead><tr><th>Designation</th><th>Quantite</th><th>Prix unitaire</th><th>Total</th></tr></thead>
          <tbody>
            {invoice.lignes.map((l) => (
              <tr key={l.id}><td className="font-medium">{l.designation}</td><td>{l.quantite}</td><td>{formatMoney(l.prix_unitaire)}</td><td className="font-medium">{formatMoney(l.total)}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <Modal isOpen={payModal} onClose={() => setPayModal(false)} title="Enregistrer un paiement">
        <div className="space-y-4">
          <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg text-sm text-blue-700 dark:text-blue-300">Solde restant : <strong>{formatMoney(invoice.solde_restant)}</strong></div>
          <div><label className="label">Montant (TND) *</label><input className="input" type="number" step="0.001" value={payForm.montant} onChange={(e) => setPayForm({ ...payForm, montant: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Mode</label><select className="input" value={payForm.mode} onChange={(e) => setPayForm({ ...payForm, mode: e.target.value })}><option value="especes">Especes</option><option value="virement">Virement</option><option value="cheque">Cheque</option><option value="autre">Autre</option></select></div>
            <div><label className="label">Date</label><input className="input" type="date" value={payForm.date_paiement} onChange={(e) => setPayForm({ ...payForm, date_paiement: e.target.value })} /></div>
          </div>
          <div><label className="label">Reference</label><input className="input" value={payForm.reference} onChange={(e) => setPayForm({ ...payForm, reference: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setPayModal(false)} className="btn-secondary">Annuler</button>
            <button onClick={handlePay} disabled={saving || !payForm.montant} className="btn-primary">{saving ? "Enregistrement..." : "Confirmer paiement"}</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

files["pages/tickets/TicketsList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import { useNavigate } from "react-router-dom"
import API from "../../api"
import SearchBar from "../../components/ui/SearchBar"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, getStatutBadge } from "../../utils/helpers"
const emptyForm = { client_id: "", titre: "", description: "", priorite: "normale", date_ouverture: new Date().toISOString().split("T")[0] }
export default function TicketsList() {
  const navigate = useNavigate()
  const [tickets, setTickets] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const [statutFilter, setStatutFilter] = useState("")
  const [prioriteFilter, setPrioriteFilter] = useState("")
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const [saving, setSaving] = useState(false)
  const fetchTickets = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (search) params.search = search
      if (statutFilter) params.statut = statutFilter
      if (prioriteFilter) params.priorite = prioriteFilter
      const { data } = await API.get("/tickets/", { params })
      setTickets(data.results); setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, search, statutFilter, prioriteFilter])
  useEffect(() => { fetchTickets() }, [fetchTickets])
  useEffect(() => { API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results)) }, [])
  useEffect(() => { setPage(1) }, [search, statutFilter, prioriteFilter])
  const handleSave = async () => {
    setSaving(true)
    try {
      await API.post("/tickets/", { ...form, client_id: parseInt(form.client_id) })
      setModalOpen(false); setForm(emptyForm); fetchTickets()
    } catch (err) { alert(err.response?.data?.detail || "Erreur") } finally { setSaving(false) }
  }
  const prioriteBadge = (p) => ({ urgente: "danger", haute: "warning", normale: "info", faible: "gray" }[p] || "gray")
  const clientName = (id) => { const c = clients.find((c) => c.id === id); return c ? (c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()) : "#" + id }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Tickets</h1><p className="text-gray-500 mt-1">{total} ticket(s)</p></div>
        <button onClick={() => { setForm(emptyForm); setModalOpen(true) }} className="btn-primary">+ Nouveau Ticket</button>
      </div>
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="flex-1"><SearchBar value={search} onChange={setSearch} placeholder="Rechercher..." /></div>
        <select value={statutFilter} onChange={(e) => setStatutFilter(e.target.value)} className="input w-auto min-w-[140px]">
          <option value="">Tous statuts</option>
          <option value="ouvert">Ouvert</option>
          <option value="en_cours">En cours</option>
          <option value="resolu">Resolu</option>
          <option value="ferme">Ferme</option>
        </select>
        <select value={prioriteFilter} onChange={(e) => setPrioriteFilter(e.target.value)} className="input w-auto min-w-[140px]">
          <option value="">Toutes priorites</option>
          <option value="urgente">Urgente</option>
          <option value="haute">Haute</option>
          <option value="normale">Normale</option>
          <option value="faible">Faible</option>
        </select>
      </div>
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>Numero</th><th>Titre</th><th>Client</th><th>Priorite</th><th>Statut</th><th>Date</th></tr></thead>
          <tbody>
            {loading ? <tr><td colSpan={6} className="text-center py-8 text-gray-400">Chargement...</td></tr>
              : tickets.length === 0 ? <tr><td colSpan={6} className="text-center py-8 text-gray-400">Aucun ticket</td></tr>
              : tickets.map((t) => (
                <tr key={t.id} onClick={() => navigate("/tickets/" + t.id)} className="cursor-pointer">
                  <td className="font-medium text-blue-600">{t.numero}</td>
                  <td className="font-medium">{t.titre}</td>
                  <td>{clientName(t.client_id)}</td>
                  <td><Badge statut={t.priorite} variant={prioriteBadge(t.priorite)} /></td>
                  <td><Badge statut={t.statut} variant={getStatutBadge(t.statut)} /></td>
                  <td>{formatDate(t.date_ouverture)}</td>
                </tr>
              ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage} /></div>
      </div>
      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title="Nouveau ticket" size="lg">
        <div className="space-y-4">
          <div><label className="label">Client *</label><select className="input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })}><option value="">Selectionner</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()}</option>)}</select></div>
          <div><label className="label">Titre *</label><input className="input" value={form.titre} onChange={(e) => setForm({ ...form, titre: e.target.value })} /></div>
          <div><label className="label">Description</label><textarea className="input" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Priorite</label><select className="input" value={form.priorite} onChange={(e) => setForm({ ...form, priorite: e.target.value })}><option value="faible">Faible</option><option value="normale">Normale</option><option value="haute">Haute</option><option value="urgente">Urgente</option></select></div>
            <div><label className="label">Date ouverture</label><input className="input" type="date" value={form.date_ouverture} onChange={(e) => setForm({ ...form, date_ouverture: e.target.value })} /></div>
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleSave} disabled={saving || !form.client_id || !form.titre} className="btn-primary">{saving ? "Enregistrement..." : "Creer"}</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

files["pages/tickets/TicketDetail.jsx"] = '''
import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import API from "../../api"
import Badge from "../../components/ui/Badge"
import { formatDate, formatDateTime, getStatutBadge } from "../../utils/helpers"
export default function TicketDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [ticket, setTicket] = useState(null)
  const [loading, setLoading] = useState(true)
  const [commentaire, setCommentaire] = useState("")
  const [sending, setSending] = useState(false)
  const fetchTicket = () => { API.get("/tickets/" + id).then(({ data }) => setTicket(data)).finally(() => setLoading(false)) }
  useEffect(() => { fetchTicket() }, [id])
  const handleStatut = async (statut) => { await API.put("/tickets/" + id, { statut }); fetchTicket() }
  const handleCommentaire = async () => {
    if (!commentaire.trim()) return
    setSending(true)
    try { await API.post("/tickets/" + id + "/commentaires", { contenu: commentaire }); setCommentaire(""); fetchTicket() }
    finally { setSending(false) }
  }
  const prioriteBadge = (p) => ({ urgente: "danger", haute: "warning", normale: "info", faible: "gray" }[p] || "gray")
  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" /></div>
  if (!ticket) return <div className="text-center py-12 text-gray-400">Ticket introuvable</div>
  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate("/tickets")} className="btn-secondary px-3 py-2">Retour</button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{ticket.titre}</h1>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-sm text-gray-400">{ticket.numero}</span>
              <Badge statut={ticket.statut} variant={getStatutBadge(ticket.statut)} />
              <Badge statut={ticket.priorite} variant={prioriteBadge(ticket.priorite)} />
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          {ticket.statut === "ouvert" && <button onClick={() => handleStatut("en_cours")} className="btn-secondary text-sm">En cours</button>}
          {ticket.statut === "en_cours" && <button onClick={() => handleStatut("resolu")} className="btn-primary text-sm">Resoudre</button>}
          {(ticket.statut === "resolu" || ticket.statut === "en_cours") && <button onClick={() => handleStatut("ferme")} className="btn-secondary text-sm">Fermer</button>}
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2 space-y-6">
          <div className="card">
            <h2 className="font-semibold text-gray-900 dark:text-white mb-3">Description</h2>
            <p className="text-gray-600 dark:text-gray-400 text-sm whitespace-pre-wrap">{ticket.description || "Aucune description"}</p>
          </div>
          <div className="card">
            <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Commentaires ({ticket.commentaires?.length || 0})</h2>
            <div className="space-y-3 mb-4">
              {ticket.commentaires?.length === 0 ? <p className="text-gray-400 text-sm">Aucun commentaire</p>
                : ticket.commentaires?.map((c) => (
                  <div key={c.id} className="bg-gray-50 dark:bg-gray-800 rounded-xl p-4">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-medium text-gray-500">Utilisateur #{c.user_id}</span>
                      <span className="text-xs text-gray-400">{formatDateTime(c.created_at)}</span>
                    </div>
                    <p className="text-sm text-gray-700 dark:text-gray-300">{c.contenu}</p>
                  </div>
                ))}
            </div>
            <div className="flex gap-3">
              <textarea value={commentaire} onChange={(e) => setCommentaire(e.target.value)} placeholder="Ajouter un commentaire..." className="input flex-1 resize-none" rows={2} />
              <button onClick={handleCommentaire} disabled={sending || !commentaire.trim()} className="btn-primary px-4 self-end">{sending ? "..." : "Envoyer"}</button>
            </div>
          </div>
        </div>
        <div className="card">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Informations</h2>
          <div className="space-y-3 text-sm">
            {[{ label: "Numero", value: ticket.numero }, { label: "Date ouverture", value: formatDate(ticket.date_ouverture) }, { label: "Date resolution", value: formatDate(ticket.date_resolution) }, { label: "Client", value: "Client #" + ticket.client_id }].map(({ label, value }) => (
              <div key={label}><p className="text-gray-400 text-xs">{label}</p><p className="font-medium text-gray-800 dark:text-gray-200 mt-0.5">{value || "—"}</p></div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
'''

files["pages/documents/DocumentsList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDateTime } from "../../utils/helpers"
export default function DocumentsList() {
  const [documents, setDocuments] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [clientFilter, setClientFilter] = useState("")
  const [form, setForm] = useState({ client_id: "", nom: "", type: "autre", notes: "" })
  const [fichier, setFichier] = useState(null)
  const [saving, setSaving] = useState(false)
  const fetchDocuments = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (clientFilter) params.client_id = clientFilter
      const { data } = await API.get("/documents/", { params })
      setDocuments(data.results); setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, clientFilter])
  useEffect(() => { fetchDocuments() }, [fetchDocuments])
  useEffect(() => { API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results)) }, [])
  const handleUpload = async () => {
    if (!fichier || !form.client_id || !form.nom) return
    setSaving(true)
    try {
      const fd = new FormData()
      fd.append("client_id", form.client_id)
      fd.append("nom", form.nom)
      fd.append("type", form.type)
      fd.append("notes", form.notes || "")
      fd.append("fichier", fichier)
      await API.post("/documents/", fd, { headers: { "Content-Type": "multipart/form-data" } })
      setModalOpen(false); setForm({ client_id: "", nom: "", type: "autre", notes: "" }); setFichier(null); fetchDocuments()
    } catch (err) { alert(err.response?.data?.detail || "Erreur upload") } finally { setSaving(false) }
  }
  const handleDelete = async (id) => { if (!window.confirm("Supprimer ce document ?")) return; await API.delete("/documents/" + id); fetchDocuments() }
  const clientName = (id) => { const c = clients.find((c) => c.id === id); return c ? (c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()) : "#" + id }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Documents</h1><p className="text-gray-500 mt-1">{total} document(s)</p></div>
        <button onClick={() => setModalOpen(true)} className="btn-primary">+ Uploader Document</button>
      </div>
      <select value={clientFilter} onChange={(e) => setClientFilter(e.target.value)} className="input w-auto min-w-[200px]">
        <option value="">Tous les clients</option>
        {clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()}</option>)}
      </select>
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>Nom</th><th>Client</th><th>Type</th><th>Fichier</th><th>Date</th><th>Actions</th></tr></thead>
          <tbody>
            {loading ? <tr><td colSpan={6} className="text-center py-8 text-gray-400">Chargement...</td></tr>
              : documents.length === 0 ? <tr><td colSpan={6} className="text-center py-8 text-gray-400">Aucun document</td></tr>
              : documents.map((d) => (
                <tr key={d.id}>
                  <td className="font-medium">{d.nom}</td>
                  <td>{clientName(d.client_id)}</td>
                  <td><Badge statut={d.type} variant="info" /></td>
                  <td className="text-xs text-gray-400">{d.fichier_nom_original}</td>
                  <td>{formatDateTime(d.created_at)}</td>
                  <td>
                    <div className="flex gap-2">
                      <a href={"http://127.0.0.1:8800/documents/" + d.id + "/telecharger"} target="_blank" rel="noreferrer" className="btn-secondary px-3 py-1.5 text-xs">Telecharger</a>
                      <button onClick={() => handleDelete(d.id)} className="btn-danger px-3 py-1.5 text-xs">Supprimer</button>
                    </div>
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage} /></div>
      </div>
      <Modal isOpen={modalOpen} onClose={() => setModalOpen(false)} title="Uploader un document">
        <div className="space-y-4">
          <div><label className="label">Client *</label><select className="input" value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })}><option value="">Selectionner</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()}</option>)}</select></div>
          <div><label className="label">Nom *</label><input className="input" value={form.nom} onChange={(e) => setForm({ ...form, nom: e.target.value })} /></div>
          <div><label className="label">Type</label><select className="input" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}><option value="contrat">Contrat</option><option value="cin">CIN</option><option value="rne">RNE</option><option value="facture">Facture</option><option value="autre">Autre</option></select></div>
          <div><label className="label">Fichier * (PDF, JPG, PNG, DOC, DOCX)</label><input type="file" accept=".pdf,.jpg,.jpeg,.png,.doc,.docx" onChange={(e) => setFichier(e.target.files[0])} className="input py-1.5" /></div>
          <div><label className="label">Notes</label><textarea className="input" rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></div>
          <div className="flex justify-end gap-3 pt-2">
            <button onClick={() => setModalOpen(false)} className="btn-secondary">Annuler</button>
            <button onClick={handleUpload} disabled={saving || !form.client_id || !form.nom || !fichier} className="btn-primary">{saving ? "Upload..." : "Uploader"}</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
'''

files["pages/transactions/TransactionsList.jsx"] = '''
import { useEffect, useState, useCallback } from "react"
import API from "../../api"
import Pagination from "../../components/ui/Pagination"
import Badge from "../../components/ui/Badge"
import { formatDateTime, formatMoney, getStatutLabel } from "../../utils/helpers"
export default function TransactionsList() {
  const [transactions, setTransactions] = useState([])
  const [clients, setClients] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [clientFilter, setClientFilter] = useState("")
  const fetchTransactions = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: 20 }
      if (clientFilter) params.client_id = clientFilter
      const { data } = await API.get("/transactions/", { params })
      setTransactions(data.results); setTotal(data.total)
    } finally { setLoading(false) }
  }, [page, clientFilter])
  useEffect(() => { fetchTransactions() }, [fetchTransactions])
  useEffect(() => { API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results)) }, [])
  const clientName = (id) => { const c = clients.find((c) => c.id === id); return c ? (c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()) : "#" + id }
  const typeBadge = (type) => { if (type.includes("paiement")) return "success"; if (type.includes("facture")) return "info"; if (type.includes("ticket")) return "warning"; return "gray" }
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div><h1 className="text-2xl font-bold text-gray-900 dark:text-white">Transactions</h1><p className="text-gray-500 mt-1">{total} transaction(s)</p></div>
      </div>
      <select value={clientFilter} onChange={(e) => setClientFilter(e.target.value)} className="input w-auto min-w-[200px]">
        <option value="">Tous les clients</option>
        {clients.map((c) => <option key={c.id} value={c.id}>{c.type === "pos" ? c.nom_pos : ((c.prenom || "") + " " + (c.nom || "")).trim()}</option>)}
      </select>
      <div className="card p-0 overflow-hidden">
        <table className="table">
          <thead><tr><th>Type</th><th>Client</th><th>Description</th><th>Montant</th><th>Date</th></tr></thead>
          <tbody>
            {loading ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Chargement...</td></tr>
              : transactions.length === 0 ? <tr><td colSpan={5} className="text-center py-8 text-gray-400">Aucune transaction</td></tr>
              : transactions.map((t) => (
                <tr key={t.id}>
                  <td><Badge statut={t.type} variant={typeBadge(t.type)} label={getStatutLabel(t.type)} /></td>
                  <td>{clientName(t.client_id)}</td>
                  <td className="text-gray-600 dark:text-gray-400 text-sm max-w-xs truncate">{t.description}</td>
                  <td className={t.montant ? "font-medium text-green-600" : "text-gray-400"}>{t.montant ? formatMoney(t.montant) : "—"}</td>
                  <td className="text-gray-500 text-sm">{formatDateTime(t.created_at)}</td>
                </tr>
              ))}
          </tbody>
        </table>
        <div className="px-6 py-4 border-t border-gray-100 dark:border-gray-800"><Pagination page={page} pageSize={20} total={total} onPageChange={setPage} /></div>
      </div>
    </div>
  )
}
'''

# Create all files
for path, content in files.items():
    full_path = os.path.join(base, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content.strip())
    print(f"Created: {full_path}")

print("\nDone! All files created.")