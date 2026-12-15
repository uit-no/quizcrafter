import { createFileRoute, redirect } from "@tanstack/react-router"

/**
 * Read the login token from the URL fragment (`#token=...`).
 *
 * The backend puts the token in the fragment rather than the query string,
 * because browsers never send the fragment to a server: it stays out of
 * access logs and Referer headers.
 */
function readTokenFromFragment(): string | undefined {
  const params = new URLSearchParams(window.location.hash.slice(1))
  return params.get("token") || undefined
}

export const Route = createFileRoute("/login/success")({
  beforeLoad: () => {
    const token = readTokenFromFragment()

    // Drop the token from the address bar and the history entry
    window.history.replaceState(
      window.history.state,
      "",
      window.location.pathname,
    )

    if (token) {
      localStorage.setItem("access_token", token)

      // Redirect immediately from beforeLoad
      throw redirect({
        to: "/",
      })
    }
    throw redirect({
      to: "/login",
      search: { error: "No authentication token received" },
    })
  },
  component: () => <div />,
})
