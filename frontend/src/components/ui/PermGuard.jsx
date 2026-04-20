import useAuthStore from "../../store/authStore"

/**
 * Affiche les enfants uniquement si l'utilisateur a la permission.
 * <PermGuard module="finance">...</PermGuard>
 */
export default function PermGuard({ module, children, fallback = null }) {
  const hasPerm = useAuthStore(s => s.hasPerm)
  return hasPerm(module) ? children : fallback
}
