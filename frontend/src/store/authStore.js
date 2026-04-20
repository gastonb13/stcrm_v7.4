import { create } from "zustand"
import { persist } from "zustand/middleware"

const ALL_MODULES = [
  "clients","inventaire","factures","paiements","tickets",
  "documents","transactions","finance","employes","ressources","ventes"
]

const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user:  null,
      setAuth: (token, user) => set({ token, user }),
      logout: () => set({ token: null, user: null }),
      // Retourne true si l'user a accès à ce module
      hasPerm: (module) => {
        const { user } = get()
        if (!user) return false
        if (user.is_admin) return true
        const perms = user.permissions || {}
        const val = perms[module]
        if (typeof val === "string") return val.toLowerCase() === "true"
        return Boolean(val)
      },
    }),
    {
      name: "stcrm-auth",
      partialize: (s) => ({ token: s.token, user: s.user }),
    }
  )
)

export default useAuthStore
export { ALL_MODULES }
