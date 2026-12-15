import { QuizService } from "@/client"
import { useQuizStatusPolling, useUserQuizzesPolling } from "@/hooks/common"
import { queryKeys } from "@/lib/queryConfig"
import { useQuery } from "@tanstack/react-query"

export function useUserQuizzes() {
  return useQuery({
    queryKey: queryKeys.userQuizzes(),
    queryFn: async () => (await QuizService.getUserQuizzesEndpoint()).data,
    refetchInterval: useUserQuizzesPolling(), // Optimized polling for quiz arrays
    refetchIntervalInBackground: false, // Only poll when tab is active
  })
}

export function useQuizDetail(quizId: string) {
  return useQuery({
    queryKey: queryKeys.quiz(quizId),
    queryFn: async () =>
      (await QuizService.getQuiz({ path: { quiz_id: quizId } })).data,
    enabled: !!quizId,
    refetchInterval: useQuizStatusPolling(),
    refetchIntervalInBackground: false, // Only poll when tab is active
  })
}
