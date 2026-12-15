import { defineConfig } from "@hey-api/openapi-ts"

export default defineConfig({
  input: "./openapi.json",
  output: "./src/client",
  plugins: [
    {
      name: "@hey-api/client-axios",
      // Calls return the axios response and throw on HTTP errors; an
      // interceptor in src/lib/api/client.ts turns those into ApiError.
      throwOnError: true,
    },
    {
      name: "@hey-api/sdk",
      operations: {
        strategy: "byTags",
        containerName: "{{name}}Service",
        methods: "static",
        // operationIds are "<tag>-<route_name>" (see custom_generate_unique_id
        // in backend/src/main.py): keep only the route name, e.g. getQuiz.
        methodName: (name: string) => name.slice(name.lastIndexOf("-") + 1),
      },
    },
  ],
})
