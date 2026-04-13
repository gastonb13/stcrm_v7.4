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