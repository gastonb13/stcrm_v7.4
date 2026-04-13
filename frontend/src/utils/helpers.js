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