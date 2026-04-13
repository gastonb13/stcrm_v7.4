import os

base = "frontend/src"
files = {}

files["pages/settings/Settings.jsx"] = '''
import { useEffect, useState } from "react"
import API from "../../api"

export default function Settings() {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [logoFile, setLogoFile] = useState(null)
  const [uploadingLogo, setUploadingLogo] = useState(false)
  const [form, setForm] = useState({
    company_name: "",
    company_address: "",
    company_phone: "",
    company_email: "",
    company_website: "",
    tax_number: "",
    rne: "",
    bank_name: "",
    bank_rib: "",
    bank_iban: "",
    invoice_footer: "",
    currency: "TND",
  })

  useEffect(() => {
    API.get("/settings/").then(({ data }) => {
      setSettings(data)
      setForm({
        company_name: data.company_name || "",
        company_address: data.company_address || "",
        company_phone: data.company_phone || "",
        company_email: data.company_email || "",
        company_website: data.company_website || "",
        tax_number: data.tax_number || "",
        rne: data.rne || "",
        bank_name: data.bank_name || "",
        bank_rib: data.bank_rib || "",
        bank_iban: data.bank_iban || "",
        invoice_footer: data.invoice_footer || "",
        currency: data.currency || "TND",
      })
    }).finally(() => setLoading(false))
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      await API.put("/settings/", form)
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      alert(err.response?.data?.detail || "Erreur sauvegarde")
    } finally {
      setSaving(false)
    }
  }

  const handleLogoUpload = async () => {
    if (!logoFile) return
    setUploadingLogo(true)
    try {
      const fd = new FormData()
      fd.append("file", logoFile)
      await API.post("/settings/logo", fd, { headers: { "Content-Type": "multipart/form-data" } })
      alert("Logo uploade avec succes")
      setLogoFile(null)
    } catch (err) {
      alert(err.response?.data?.detail || "Erreur upload logo")
    } finally {
      setUploadingLogo(false)
    }
  }

  const f = (key) => ({
    value: form[key],
    onChange: (e) => setForm({ ...form, [key]: e.target.value })
  })

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-600" />
    </div>
  )

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Parametres</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">Configuration de votre entreprise</p>
        </div>
        <button onClick={handleSave} disabled={saving} className="btn-primary min-w-[140px]">
          {saving ? "Sauvegarde..." : saved ? "Sauvegarde !" : "Sauvegarder"}
        </button>
      </div>

      {saved && (
        <div className="p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-xl">
          <p className="text-green-700 dark:text-green-300 text-sm font-medium">Parametres sauvegardes avec succes</p>
        </div>
      )}

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-blue-100 dark:bg-blue-900/30 rounded-lg flex items-center justify-center text-sm">🏢</span>
          Informations entreprise
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="md:col-span-2">
            <label className="label">Nom de l entreprise *</label>
            <input className="input text-base font-medium" {...f("company_name")} placeholder="Nom de votre entreprise" />
          </div>
          <div className="md:col-span-2">
            <label className="label">Adresse</label>
            <textarea className="input" rows={2} {...f("company_address")} placeholder="Adresse complete" />
          </div>
          <div>
            <label className="label">Telephone</label>
            <input className="input" {...f("company_phone")} placeholder="+216 XX XXX XXX" />
          </div>
          <div>
            <label className="label">Email</label>
            <input className="input" type="email" {...f("company_email")} placeholder="contact@entreprise.tn" />
          </div>
          <div>
            <label className="label">Site web</label>
            <input className="input" {...f("company_website")} placeholder="www.entreprise.tn" />
          </div>
          <div>
            <label className="label">Devise</label>
            <select className="input" {...f("currency")}>
              <option value="TND">TND — Dinar Tunisien</option>
              <option value="EUR">EUR — Euro</option>
              <option value="USD">USD — Dollar</option>
              <option value="MAD">MAD — Dirham</option>
            </select>
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-purple-100 dark:bg-purple-900/30 rounded-lg flex items-center justify-center text-sm">📋</span>
          Informations fiscales
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Matricule fiscale</label>
            <input className="input" {...f("tax_number")} placeholder="XXXXXXX/X/XXX/XXX" />
          </div>
          <div>
            <label className="label">RNE</label>
            <input className="input" {...f("rne")} placeholder="Registre national des entreprises" />
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-green-100 dark:bg-green-900/30 rounded-lg flex items-center justify-center text-sm">🏦</span>
          Informations bancaires
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Banque</label>
            <input className="input" {...f("bank_name")} placeholder="Nom de la banque" />
          </div>
          <div>
            <label className="label">RIB</label>
            <input className="input" {...f("bank_rib")} placeholder="XX XXX XXXXXXXXXXXXXXXX XX" />
          </div>
          <div className="md:col-span-2">
            <label className="label">IBAN</label>
            <input className="input" {...f("bank_iban")} placeholder="TN59 XXXX XXXX XXXX XXXX XXXX" />
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-yellow-100 dark:bg-yellow-900/30 rounded-lg flex items-center justify-center text-sm">🖼️</span>
          Logo entreprise
        </h2>
        <div className="flex items-center gap-4">
          {settings?.company_logo_path && (
            <div className="w-24 h-16 border border-gray-200 dark:border-gray-700 rounded-xl overflow-hidden flex items-center justify-center bg-gray-50 dark:bg-gray-800">
              <img src={"http://127.0.0.1:8800/uploads/logo/" + settings.company_logo_path.split("/").pop()} alt="Logo" className="max-w-full max-h-full object-contain" />
            </div>
          )}
          <div className="flex-1">
            <input type="file" accept=".jpg,.jpeg,.png,.svg" onChange={(e) => setLogoFile(e.target.files[0])} className="input py-1.5 mb-2" />
            {logoFile && (
              <button onClick={handleLogoUpload} disabled={uploadingLogo} className="btn-primary text-sm">
                {uploadingLogo ? "Upload..." : "Uploader le logo"}
              </button>
            )}
            <p className="text-xs text-gray-400 mt-1">JPG, PNG ou SVG. Recommande: 300x150px</p>
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="w-7 h-7 bg-orange-100 dark:bg-orange-900/30 rounded-lg flex items-center justify-center text-sm">🧾</span>
          Parametres factures
        </h2>
        <div>
          <label className="label">Pied de page des factures</label>
          <textarea className="input" rows={3} {...f("invoice_footer")} placeholder="Ex: Merci pour votre confiance. Paiement a 30 jours." />
          <p className="text-xs text-gray-400 mt-1">Ce texte apparait en bas de chaque facture/devis genere</p>
        </div>
      </div>

      <div className="flex justify-end">
        <button onClick={handleSave} disabled={saving} className="btn-primary min-w-[160px] py-3">
          {saving ? "Sauvegarde en cours..." : saved ? "Sauvegarde !" : "Sauvegarder les parametres"}
        </button>
      </div>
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
'''

for path, content in files.items():
    full_path = os.path.join(base, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"Created: {full_path}")

print("\nDone!")