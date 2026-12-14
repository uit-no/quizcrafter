import { UtilsService } from "@/client"
import { queryKeys } from "@/lib/queryConfig"
import { useQuery } from "@tanstack/react-query"

/**
 * Which LLM provider the backend uses for question generation.
 * mock_fallback_active is only ever true in the local dev environment.
 */
export function useLlmStatus() {
  return useQuery({
    queryKey: queryKeys.llmStatus(),
    queryFn: UtilsService.llmStatus,
    staleTime: 5 * 60 * 1000,
  })
}
