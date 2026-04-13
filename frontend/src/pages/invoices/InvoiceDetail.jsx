import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import API from "../../api"
import Badge from "../../components/ui/Badge"
import Modal from "../../components/ui/Modal"
import { formatDate, formatDateTime, formatMoney, getStatutBadge } from "../../utils/helpers"

export default function InvoiceDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [invoice, setInvoice] = useState(null)
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(true)
  const [payModal, setPayModal] = useState(false)
  const [pdfLoading, setPdfLoading] = useState(false)
  const [pdfUrl, setPdfUrl] = useState(null)
  const [pdfModal, setPdfModal] = useState(false)
  const [payForm, setPayForm] = useState({
    montant: "", mode: "especes",
    date_paiement: new Date().toISOString().split("T")[0],
    reference: "", notes: ""
  })
  const [saving, setSaving] = useState(false)

  const fetchInvoice = () => {
    API.get("/factures/" + id).then(({ data }) => setInvoice(data)).finally(() => setLoading(false))
  }

  useEffect(() => {
    fetchInvoice()
    API.get("/clients/", { params: { page_size: 100 } }).then(({ data }) => setClients(data.results))
  }, [id])

  const handlePay = async () => {
    setSaving(true)
    try {
      await API.post("/factures/paiements/", {
        invoice_id: parseInt(id),
        client_id: invoice.client_id,
        montant: parseFloat(payForm.montant),
        mode: payForm.mode,
        date_paiement: payForm.date_paiement,
        reference: payForm.reference || undefined,
        notes: payForm.notes || undefined,
      })
      setPayModal(false)
      setPayForm({ montant: "", mode: "especes", date_paiement: new Date().toISOString().split("T")[0], reference: "", notes: "" })
      fetchInvoice()
    } catch (err) {
      alert(err.response?.data?.detail || "Erreur")
    } finally {
      setSaving(false)
    }
  }

  const handleAnnuler = async () => {
    if (!window.confirm("Annuler cette facture ?")) return
    await API.put("/factures/" + id, { statut: "annulee" })
    fetchInvoice()
  }

  const handleViewPdf = async () => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const response = await fetch("http://127.0.0.1:8800/factures/" + id + "/pdf", {
        headers: { Authorization: "Bearer " + token }
      })
      if (!response.ok) throw new Error("Erreur generation PDF")
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      setPdfUrl(url)
      setPdfModal(true)
    } catch (err) {
      alert("Erreur lors de la generation du PDF")
    } finally {
      setPdfLoading(false)
    }
  }

  const handlePrint = async () => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const response = await fetch("http://127.0.0.1:8800/factures/" + id + "/pdf", {
        headers: { Authorization: "Bearer " + token }
      })
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const win = window.open(url)
      win.onload = () => win.print()
    } catch (err) {
      alert("Erreur impression")
    } finally {
      setPdfLoading(false)
    }
  }

  const handleDownload = async () => {
    setPdfLoading(true)
    try {
      const token = localStorage.getItem("token")
      const response = await fetch("http://127.0.0.1:8800/factures/" + id + "/pdf", {
        headers: { Authorization: "Bearer " + token }
      })
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = invoice.numero + ".pdf"
      a.click()
    } catch (err) {
      alert("Erreur telechargement")
    } finally {
      setPdfLoading(false)
    }
  }

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" />
    </div>
  )
  if (!invoice) return <div className="text-center py-12 text-gray-400">Facture introuvable</div>

  const client = clients.find((c) => c.id === invoice.client_id)
  const clientName = client
    ? (client.type === "pos" ? client.nom_pos : (client.prenom || "") + " " + (client.nom || "")).trim()
    : "Client #" + invoice.client_id

  const progressPct = invoice.total_ttc > 0 ? Math.min(100, Math.round((invoice.total_paye / invoice.total_ttc) * 100)) : 0

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate("/factures")} className="btn-secondary px-3 py-2">Retour</button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">{invoice.numero}</h1>
            <div className="flex items-center gap-2 mt-1">
              <Badge statut={invoice.statut} variant={getStatutBadge(invoice.statut)} />
              <Badge statut={invoice.type} variant="gray" />
            </div>
          </div>
        </div>
        <div className="flex gap-2 flex-wrap">
          <button onClick={handleViewPdf} disabled={pdfLoading} className="btn-secondary flex items-center gap-2">
            <span>👁</span> Apercu PDF
          </button>
          <button onClick={handlePrint} disabled={pdfLoading} className="btn-secondary flex items-center gap-2">
            <span>🖨</span> Imprimer
          </button>
          <button onClick={handleDownload} disabled={pdfLoading} className="btn-secondary flex items-center gap-2">
            <span>⬇</span> Telecharger
          </button>
          {invoice.statut !== "annulee" && invoice.statut !== "payee" && (
            <button onClick={() => setPayModal(true)} className="btn-primary flex items-center gap-2">
              <span>💰</span> Paiement
            </button>
          )}
          {invoice.statut !== "annulee" && (
            <button onClick={handleAnnuler} className="btn-danger">Annuler</button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card">
          <p className="text-xs text-gray-400 mb-1">Client</p>
          <p className="font-semibold text-gray-900 dark:text-white">{clientName}</p>
          {client?.telephone && <p className="text-sm text-gray-500">{client.telephone}</p>}
          {client?.email && <p className="text-sm text-gray-500">{client.email}</p>}
        </div>
        <div className="card">
          <p className="text-xs text-gray-400 mb-1">Dates</p>
          <p className="text-sm"><span className="text-gray-500">Emission :</span> <span className="font-medium">{formatDate(invoice.date_emission)}</span></p>
          {invoice.date_echeance && <p className="text-sm"><span className="text-gray-500">Echeance :</span> <span className="font-medium">{formatDate(invoice.date_echeance)}</span></p>}
          {invoice.notes && <p className="text-sm mt-2 text-gray-500 italic">{invoice.notes}</p>}
        </div>
        <div className="card">
          <p className="text-xs text-gray-400 mb-2">Avancement paiement</p>
          <div className="flex items-center justify-between mb-1">
            <span className="text-sm text-gray-600 dark:text-gray-400">{progressPct}% paye</span>
            <span className="text-sm font-bold text-gray-900 dark:text-white">{formatMoney(invoice.total_ttc)}</span>
          </div>
          <div className="w-full bg-gray-100 dark:bg-gray-800 rounded-full h-2.5">
            <div
              className={"h-2.5 rounded-full transition-all " + (progressPct >= 100 ? "bg-green-500" : progressPct > 0 ? "bg-yellow-500" : "bg-gray-300")}
              style={{ width: progressPct + "%" }}
            />
          </div>
          <div className="flex justify-between mt-2 text-xs">
            <span className="text-green-600">Paye: {formatMoney(invoice.total_paye)}</span>
            <span className="text-yellow-600">Reste: {formatMoney(invoice.solde_restant)}</span>
          </div>
        </div>
      </div>

      <div className="card p-0 overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-100 dark:border-gray-800 flex items-center justify-between">
          <h2 className="font-semibold text-gray-900 dark:text-white">Lignes de facturation</h2>
          <span className="text-sm text-gray-500">TVA : {invoice.tva_taux}%</span>
        </div>
        <table className="table">
          <thead>
            <tr>
              <th>Designation</th>
              <th className="text-center">Quantite</th>
              <th className="text-right">Prix unitaire</th>
              <th className="text-right">Total HT</th>
            </tr>
          </thead>
          <tbody>
            {invoice.lignes.map((l) => (
              <tr key={l.id}>
                <td className="font-medium">{l.designation}</td>
                <td className="text-center">{l.quantite}</td>
                <td className="text-right">{formatMoney(l.prix_unitaire)}</td>
                <td className="text-right font-medium">{formatMoney(l.total)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t-2 border-gray-200 dark:border-gray-700">
              <td colSpan={3} className="text-right text-sm text-gray-500 pr-4 py-2">Sous-total HT</td>
              <td className="text-right font-medium px-6 py-2">{formatMoney(invoice.sous_total)}</td>
            </tr>
            <tr>
              <td colSpan={3} className="text-right text-sm text-gray-500 pr-4 py-2">TVA ({invoice.tva_taux}%)</td>
              <td className="text-right font-medium px-6 py-2">{formatMoney(invoice.tva)}</td>
            </tr>
            <tr className="bg-blue-50 dark:bg-blue-900/20">
              <td colSpan={3} className="text-right font-bold text-blue-700 dark:text-blue-300 pr-4 py-3">Total TTC</td>
              <td className="text-right font-bold text-blue-700 dark:text-blue-300 px-6 py-3 text-lg">{formatMoney(invoice.total_ttc)}</td>
            </tr>
            {invoice.total_paye > 0 && (
              <>
                <tr>
                  <td colSpan={3} className="text-right text-sm text-green-600 pr-4 py-2">Deja paye</td>
                  <td className="text-right text-green-600 font-medium px-6 py-2">{formatMoney(invoice.total_paye)}</td>
                </tr>
                <tr>
                  <td colSpan={3} className="text-right font-bold text-yellow-600 pr-4 py-2">Solde restant</td>
                  <td className="text-right font-bold text-yellow-600 px-6 py-2">{formatMoney(invoice.solde_restant)}</td>
                </tr>
              </>
            )}
          </tfoot>
        </table>
      </div>

      <Modal isOpen={payModal} onClose={() => setPayModal(false)} title="Enregistrer un paiement">
        <div className="space-y-4">
          <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-200 dark:border-blue-800">
            <div className="flex justify-between items-center">
              <span className="text-sm text-blue-700 dark:text-blue-300">Solde restant</span>
              <span className="text-lg font-bold text-blue-700 dark:text-blue-300">{formatMoney(invoice.solde_restant)}</span>
            </div>
          </div>
          <div>
            <label className="label">Montant (TND) *</label>
            <input className="input text-lg font-medium" type="number" step="0.001"
              value={payForm.montant}
              onChange={(e) => setPayForm({ ...payForm, montant: e.target.value })}
              placeholder={invoice.solde_restant}
            />
            <button onClick={() => setPayForm({ ...payForm, montant: invoice.solde_restant })} className="text-xs text-blue-600 hover:underline mt-1">
              Payer le solde complet ({formatMoney(invoice.solde_restant)})
            </button>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Mode de paiement</label>
              <select className="input" value={payForm.mode} onChange={(e) => setPayForm({ ...payForm, mode: e.target.value })}>
                <option value="especes">Especes</option>
                <option value="virement">Virement</option>
                <option value="cheque">Cheque</option>
                <option value="autre">Autre</option>
              </select>
            </div>
            <div>
              <label className="label">Date de paiement</label>
              <input className="input" type="date" value={payForm.date_paiement} onChange={(e) => setPayForm({ ...payForm, date_paiement: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="label">Reference (cheque, virement...)</label>
            <input className="input" value={payForm.reference} onChange={(e) => setPayForm({ ...payForm, reference: e.target.value })} placeholder="N° cheque, reference virement..." />
          </div>
          <div>
            <label className="label">Notes</label>
            <textarea className="input" rows={2} value={payForm.notes} onChange={(e) => setPayForm({ ...payForm, notes: e.target.value })} />
          </div>
          <div className="flex justify-end gap-3 pt-2 border-t border-gray-100 dark:border-gray-800">
            <button onClick={() => setPayModal(false)} className="btn-secondary">Annuler</button>
            <button onClick={handlePay} disabled={saving || !payForm.montant} className="btn-primary min-w-[160px]">
              {saving ? "Enregistrement..." : "Confirmer le paiement"}
            </button>
          </div>
        </div>
      </Modal>

      {pdfModal && pdfUrl && (
        <div className="fixed inset-0 z-50 flex flex-col bg-black/80">
          <div className="flex items-center justify-between px-6 py-3 bg-gray-900">
            <span className="text-white font-medium">{invoice.numero}</span>
            <div className="flex gap-3">
              <button onClick={handlePrint} className="btn-secondary text-sm">Imprimer</button>
              <button onClick={handleDownload} className="btn-primary text-sm">Telecharger</button>
              <button onClick={() => { setPdfModal(false); URL.revokeObjectURL(pdfUrl); setPdfUrl(null) }} className="text-white hover:text-gray-300 text-xl px-2">x</button>
            </div>
          </div>
          <iframe src={pdfUrl} className="flex-1 w-full border-0" title="Apercu PDF" />
        </div>
      )}
    </div>
  )
}