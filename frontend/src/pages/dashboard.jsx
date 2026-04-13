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