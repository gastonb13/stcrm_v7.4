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