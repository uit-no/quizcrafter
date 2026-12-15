import { AuthService, type UserPublic, UsersService } from "@/client"
import { clearAuthToken, isAuthenticated } from "@/lib/api/client"
import { queryKeys } from "@/lib/queryConfig"
import { useQuery } from "@tanstack/react-query"
import { useNavigate } from "@tanstack/react-router"

export function useAuth() {
  const navigate = useNavigate()

  const {
    data: user,
    isLoading,
    error,
  } = useQuery<UserPublic | null, Error>({
    queryKey: queryKeys.user(),
    queryFn: async () => (await UsersService.readUserMe()).data,
    enabled: isAuthenticated(),
  })

  const initiateCanvasLogin = () => {
    window.location.href = `${import.meta.env.VITE_API_URL}/auth/login/canvas`
  }

  const logout = async () => {
    try {
      await AuthService.logoutCanvas()
    } catch (error) {
      console.error("Logout error:", error)
    } finally {
      clearAuthToken()
      navigate({ to: "/login", search: { error: undefined } })
    }
  }

  return {
    user,
    isLoading,
    error,
    isAuthenticated: isAuthenticated(),
    initiateCanvasLogin,
    logout,
  }
}

// Export alias for backward compatibility
export const isLoggedIn = isAuthenticated
