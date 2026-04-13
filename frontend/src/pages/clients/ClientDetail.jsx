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