import Modal from "./Modal"
import Badge from "./Badge"
import { formatDate, formatDateTime, formatMoney, getStatutBadge, getStatutLabel } from "../../utils/helpers"

export default function DetailModal({ isOpen, onClose, type, data, onAction }) {
  if (!data) return null

  const Row = ({ label, value, className = "" }) => (
    <div className="flex justify-between items-start py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
      <span className="text-sm text-gray-500 dark:text-gray-400 flex-shrink-0 mr-4">{label}</span>
      <span className={"text-sm font-medium text-gray-900 dark:text-white text-right " + className}>{value || "—"}</span>
    </div>
  )

  const titles = {
    facture: "Facture / Devis",
    transaction: "Detail transaction",
    ticket: "Detail ticket",
    paiement: "Detail paiement",
    transfert: "Detail transfert",
    serie: "Detail serie",
  }

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={titles[type] || "Detail"} size="lg">
      <div className="space-y-4">

        {type === "facture" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <div className="flex-1">
                <p className="text-xl font-bold text-gray-900 dark:text-white">{data.numero}</p>
                <div className="flex gap-2 mt-1">
                  <Badge statut={data.statut} variant={getStatutBadge(data.statut)} />
                  <Badge statut={data.type} variant="gray" />
                </div>
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold text-blue-600">{formatMoney(data.total_ttc)}</p>
                {data.solde_restant > 0 && <p className="text-sm text-yellow-600">Reste: {formatMoney(data.solde_restant)}</p>}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-1">
              <Row label="Date emission" value={formatDate(data.date_emission)} />
              <Row label="Date echeance" value={formatDate(data.date_echeance)} />
              <Row label="Sous-total HT" value={formatMoney(data.sous_total)} />
              <Row label={"TVA " + data.tva_taux + "%"} value={formatMoney(data.tva)} />
              <Row label="Total TTC" value={formatMoney(data.total_ttc)} className="text-blue-600 font-bold" />
              <Row label="Total paye" value={formatMoney(data.total_paye)} className="text-green-600" />
            </div>
            {data.lignes && data.lignes.length > 0 && (
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Lignes ({data.lignes.length})</p>
                <div className="space-y-1">
                  {data.lignes.map((l, i) => (
                    <div key={i} className="flex justify-between items-center p-2 bg-gray-50 dark:bg-gray-800 rounded-lg text-sm">
                      <span className="text-gray-700 dark:text-gray-300 flex-1">{l.designation}</span>
                      <span className="text-gray-500 mx-3">x{l.quantite}</span>
                      <span className="font-medium">{formatMoney(l.total)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {data.notes && <div className="p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg"><p className="text-sm text-yellow-700 dark:text-yellow-300 italic">{data.notes}</p></div>}
            <div className="flex gap-2 pt-2">
              {onAction && (
                <>
                  <button onClick={() => onAction("view_pdf", data)} className="btn-secondary flex-1 text-sm">Apercu PDF</button>
                  <button onClick={() => onAction("print", data)} className="btn-secondary flex-1 text-sm">Imprimer</button>
                  <button onClick={() => onAction("download", data)} className="btn-primary flex-1 text-sm">Telecharger</button>
                </>
              )}
            </div>
          </>
        )}

        {type === "transaction" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <div className="w-12 h-12 rounded-xl bg-blue-100 dark:bg-blue-900/30 flex items-center justify-center text-xl">
                {data.type?.includes("paiement") ? "💰" : data.type?.includes("facture") ? "🧾" : data.type?.includes("ticket") ? "🎫" : "📋"}
              </div>
              <div className="flex-1">
                <Badge statut={data.type} variant="info" label={getStatutLabel(data.type)} />
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">{data.description}</p>
              </div>
              {data.montant && <p className="text-xl font-bold text-green-600">{formatMoney(data.montant)}</p>}
            </div>
            <div>
              <Row label="Date" value={formatDateTime(data.created_at)} />
              <Row label="Reference" value={data.reference_type ? data.reference_type + " #" + data.reference_id : null} />
              <Row label="Utilisateur" value={data.user_id ? "Utilisateur #" + data.user_id : "Systeme"} />
            </div>
          </>
        )}

        {type === "ticket" && (
          <>
            <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <p className="text-xs text-gray-400 mb-1">{data.numero}</p>
              <p className="text-lg font-bold text-gray-900 dark:text-white">{data.titre}</p>
              <div className="flex gap-2 mt-2">
                <Badge statut={data.statut} variant={getStatutBadge(data.statut)} />
                <Badge statut={data.priorite} variant={data.priorite === "urgente" ? "danger" : data.priorite === "haute" ? "warning" : "gray"} />
              </div>
            </div>
            <div>
              <Row label="Date ouverture" value={formatDate(data.date_ouverture)} />
              <Row label="Date resolution" value={formatDate(data.date_resolution)} />
            </div>
            {data.description && (
              <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-xl">
                <p className="text-xs text-gray-400 mb-1">Description</p>
                <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">{data.description}</p>
              </div>
            )}
            {data.commentaires && data.commentaires.length > 0 && (
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Commentaires ({data.commentaires.length})</p>
                <div className="space-y-2 max-h-40 overflow-y-auto">
                  {data.commentaires.map((c) => (
                    <div key={c.id} className="p-2 bg-gray-50 dark:bg-gray-800 rounded-lg">
                      <p className="text-xs text-gray-400">{formatDateTime(c.created_at)}</p>
                      <p className="text-sm text-gray-700 dark:text-gray-300">{c.contenu}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {type === "paiement" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-green-50 dark:bg-green-900/20 rounded-xl">
              <div className="text-3xl">💰</div>
              <div className="flex-1">
                <p className="text-xl font-bold text-green-700 dark:text-green-300">{formatMoney(data.montant)}</p>
                <p className="text-sm text-green-600 dark:text-green-400">{data.numero}</p>
              </div>
              <Badge statut={data.mode} variant="info" />
            </div>
            <div>
              <Row label="Date paiement" value={formatDate(data.date_paiement)} />
              <Row label="Reference" value={data.reference} />
              <Row label="Facture" value={data.invoice_id ? "Facture #" + data.invoice_id : null} />
              <Row label="Notes" value={data.notes} />
            </div>
          </>
        )}

        {type === "transfert" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl">
              <div className="text-3xl">🔄</div>
              <div className="flex-1">
                <p className="font-bold text-gray-900 dark:text-white">{data.numero}</p>
                <Badge statut={data.sens} variant="info" label={data.sens === "entrepot_commercial" ? "Entrepot → Commercial" : "Commercial → POS"} />
              </div>
              <div className="text-right">
                <p className="text-2xl font-bold text-blue-600">{data.quantite}</p>
                <p className="text-xs text-gray-400">series</p>
              </div>
            </div>
            <div>
              <Row label="Date transfert" value={formatDate(data.date_transfert)} />
              <Row label="Expediteur" value={"Utilisateur #" + data.expediteur_id} />
              {data.destinataire_commercial_id && <Row label="Commercial" value={"Commercial #" + data.destinataire_commercial_id} />}
              {data.destinataire_client_id && <Row label="POS Client" value={"Client #" + data.destinataire_client_id} />}
              <Row label="Statut" value={getStatutLabel(data.statut)} />
              <Row label="Notes" value={data.notes} />
            </div>
            {data.series && (
              <div>
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Series transferees</p>
                <div className="flex flex-wrap gap-1 max-h-32 overflow-y-auto">
                  {JSON.parse(data.series).map((s, i) => (
                    <code key={i} className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">{s}</code>
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {type === "serie" && (
          <>
            <div className="flex items-center gap-3 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
              <code className="text-2xl font-bold text-gray-900 dark:text-white">{data.numero}</code>
              <Badge statut={data.statut} variant={getStatutBadge(data.statut)} />
            </div>
            <div>
              <Row label="Statut" value={getStatutLabel(data.statut)} />
              <Row label="Date transfert" value={formatDate(data.date_transfert)} />
              <Row label="Date injection" value={formatDate(data.date_injection)} />
              <Row label="Destination" value={data.destination_injection} />
              <Row label="Notes" value={data.notes} />
            </div>
          </>
        )}

      </div>
    </Modal>
  )
}