// Print the origin (scheme://host:port) of the API URL baked into the build, for
// the nginx Content-Security-Policy. Resolves VITE_API_URL exactly like `vite build`
// does: a VITE_API_URL environment variable wins over the .env.production file.
import { loadEnv } from "vite"

const { VITE_API_URL } = loadEnv("production", process.cwd(), "VITE_")
try {
  console.log(new URL(VITE_API_URL).origin)
} catch {
  console.log("")
}
