import type {
  QuestionBatch,
  QuestionDifficulty,
  QuestionType,
  Quiz,
} from "@/client/types.gen"
import {
  QUESTION_BATCH_DEFAULTS,
  QUESTION_DIFFICULTIES,
  QUESTION_TYPES,
  QUESTION_TYPE_LABELS,
  QUIZ_STATUS,
  VALIDATION_RULES,
} from "@/lib/constants"

/**
 * Quiz utility functions for status handling, filtering, and processing
 */

// =============================================================================
// Quiz Filtering Functions
// =============================================================================

/**
 * Get quizzes that are currently being generated (pending or processing)
 */
export function getQuizzesBeingGenerated(quizzes: Quiz[]): Quiz[] {
  return quizzes.filter((quiz) => {
    return (
      quiz.status === QUIZ_STATUS.CREATED ||
      quiz.status === QUIZ_STATUS.EXTRACTING_CONTENT ||
      quiz.status === QUIZ_STATUS.GENERATING_QUESTIONS
    )
  })
}

/**
 * Get quizzes that need review (questions generated, awaiting approval)
 */
export function getQuizzesNeedingReview(quizzes: Quiz[]): Quiz[] {
  return quizzes.filter((quiz) => {
    return (
      quiz.status === QUIZ_STATUS.READY_FOR_REVIEW ||
      quiz.status === QUIZ_STATUS.READY_FOR_REVIEW_PARTIAL
    )
  })
}

/**
 * Get quizzes that have failed processing
 */
export function getFailedQuizzes(quizzes: Quiz[]): Quiz[] {
  return quizzes.filter(hasQuizFailed)
}

/**
 * Get quizzes that are pending processing
 */
export function getPendingQuizzes(quizzes: Quiz[]): Quiz[] {
  return quizzes.filter((quiz) => {
    return quiz.status === QUIZ_STATUS.CREATED
  })
}

/**
 * Get quizzes that are published to Canvas
 */
export function getPublishedQuizzes(quizzes: Quiz[]): Quiz[] {
  return quizzes.filter((quiz) => {
    return quiz.status === QUIZ_STATUS.PUBLISHED
  })
}

// =============================================================================
// Quiz Status Functions
// =============================================================================

/**
 * Get the status translation key for a quiz.
 * Returns a key that can be used with i18n: t(`quiz:status.${key}`)
 */
export function getQuizStatusKey(quiz: Quiz): string {
  if (!quiz.status) return QUIZ_STATUS.CREATED

  // Verify it's a valid status, otherwise return default
  const validStatuses = Object.values(QUIZ_STATUS)
  if (validStatuses.includes(quiz.status as (typeof validStatuses)[number])) {
    return quiz.status
  }

  return QUIZ_STATUS.CREATED
}

/**
 * Get color scheme for quiz status
 */
export function getQuizStatusColor(quiz: Quiz): string {
  if (!quiz.status) return "gray"

  switch (quiz.status) {
    case QUIZ_STATUS.FAILED:
      return "red"
    case QUIZ_STATUS.READY_FOR_REVIEW:
    case QUIZ_STATUS.READY_FOR_REVIEW_PARTIAL:
      return "purple"
    case QUIZ_STATUS.EXPORTING_TO_CANVAS:
      return "yellow"
    case QUIZ_STATUS.PUBLISHED:
      return "green"
    default:
      return "orange"
  }
}

/**
 * Calculate quiz processing progress percentage
 */
export function getQuizProgressPercentage(quiz: Quiz): number {
  if (!quiz.status) return 0

  switch (quiz.status) {
    case QUIZ_STATUS.CREATED:
      return 0
    case QUIZ_STATUS.EXTRACTING_CONTENT:
      return 25
    case QUIZ_STATUS.GENERATING_QUESTIONS:
      return 50
    case QUIZ_STATUS.READY_FOR_REVIEW:
    case QUIZ_STATUS.READY_FOR_REVIEW_PARTIAL:
      return 75
    case QUIZ_STATUS.EXPORTING_TO_CANVAS:
      return 90
    case QUIZ_STATUS.PUBLISHED:
      return 100
    case QUIZ_STATUS.FAILED:
      return 0
    default:
      return 0
  }
}

// =============================================================================
// Quiz State Checking Functions
// =============================================================================

/**
 * Check if a quiz has failed
 */
export function hasQuizFailed(quiz: Quiz): boolean {
  return quiz.status === QUIZ_STATUS.FAILED
}

/**
 * Check if a quiz is completely done (published to Canvas)
 */
export function isQuizComplete(quiz: Quiz): boolean {
  return quiz.status === QUIZ_STATUS.PUBLISHED
}

/**
 * Check if a quiz is currently being processed
 */
export function isQuizProcessing(quiz: Quiz): boolean {
  return (
    quiz.status === QUIZ_STATUS.EXTRACTING_CONTENT ||
    quiz.status === QUIZ_STATUS.GENERATING_QUESTIONS ||
    quiz.status === QUIZ_STATUS.EXPORTING_TO_CANVAS
  )
}

/**
 * Check if a quiz is pending processing
 */
export function isQuizPending(quiz: Quiz): boolean {
  return quiz.status === QUIZ_STATUS.CREATED
}

/**
 * Check if a quiz is ready for review
 */
export function isQuizReadyForReview(quiz: Quiz): boolean {
  return (
    quiz.status === QUIZ_STATUS.READY_FOR_REVIEW ||
    quiz.status === QUIZ_STATUS.READY_FOR_REVIEW_PARTIAL
  )
}

/**
 * Check if a quiz is ready for export
 */
export function isQuizReadyForExport(quiz: Quiz): boolean {
  return (
    quiz.status === QUIZ_STATUS.READY_FOR_REVIEW ||
    quiz.status === QUIZ_STATUS.READY_FOR_REVIEW_PARTIAL
  )
}

/**
 * Check if a quiz can be retried
 */
export function canQuizBeRetried(quiz: Quiz): boolean {
  return quiz.status === QUIZ_STATUS.FAILED
}

// =============================================================================
// Quiz Data Functions
// =============================================================================

/**
 * Get selected modules count for a quiz
 */
export function getSelectedModulesCount(quiz: Quiz): number {
  const selectedModules = quiz.selected_modules || {}
  return Object.keys(selectedModules).length
}

/**
 * Format quiz title with fallback
 */
export function getQuizDisplayTitle(quiz: Quiz): string {
  return quiz.title || "Untitled Quiz"
}

/**
 * Sort quizzes by creation date (newest first)
 */
export function sortQuizzesByDate(quizzes: Quiz[]): Quiz[] {
  return [...quizzes].sort((a, b) => {
    const dateA = a.created_at ? new Date(a.created_at).getTime() : 0
    const dateB = b.created_at ? new Date(b.created_at).getTime() : 0
    return dateB - dateA
  })
}

/**
 * Sort quizzes by status priority (failed -> processing -> pending -> review -> published)
 */
export function sortQuizzesByStatus(quizzes: Quiz[]): Quiz[] {
  return [...quizzes].sort((a, b) => {
    const getPriority = (quiz: Quiz) => {
      if (!quiz.status) return 99
      switch (quiz.status) {
        case QUIZ_STATUS.FAILED:
          return 0
        case QUIZ_STATUS.EXTRACTING_CONTENT:
          return 1
        case QUIZ_STATUS.GENERATING_QUESTIONS:
          return 2
        case QUIZ_STATUS.EXPORTING_TO_CANVAS:
          return 3
        case QUIZ_STATUS.CREATED:
          return 4
        case QUIZ_STATUS.READY_FOR_REVIEW:
        case QUIZ_STATUS.READY_FOR_REVIEW_PARTIAL:
          return 5
        case QUIZ_STATUS.PUBLISHED:
          return 6
        default:
          return 99
      }
    }

    return getPriority(a) - getPriority(b)
  })
}

// =============================================================================
// Question Batch Functions
// =============================================================================

/**
 * Calculate total questions from question batches across all modules
 */
export function calculateTotalQuestionsFromBatches(
  moduleQuestions: Record<string, QuestionBatch[]>,
): number {
  return Object.values(moduleQuestions).reduce(
    (total, batches) => total + calculateModuleQuestions(batches),
    0,
  )
}

/**
 * Calculate questions for a single module's batches
 */
export function calculateModuleQuestions(batches: QuestionBatch[]): number {
  return batches.reduce((sum, batch) => sum + batch.count, 0)
}

/**
 * Get all unique question types used in a quiz
 */
export function getQuizQuestionTypes(quiz: Quiz): string[] {
  if (!quiz.selected_modules) return []

  const types = new Set<string>()

  for (const module of Object.values(quiz.selected_modules) as any[]) {
    if (module.question_batches) {
      for (const batch of module.question_batches as QuestionBatch[]) {
        types.add(batch.question_type)
      }
    }
  }

  return Array.from(types)
}

/**
 * Get detailed question type breakdown per module
 * Returns: { moduleId: { questionType: count } }
 */
export function getModuleQuestionTypeBreakdown(
  quiz: Quiz,
): Record<string, Record<string, number>> {
  if (!quiz.selected_modules) return {}

  const breakdown: Record<string, Record<string, number>> = {}

  for (const [moduleId, module] of Object.entries(
    quiz.selected_modules,
  ) as Array<[string, any]>) {
    breakdown[moduleId] = {}

    if (module.question_batches) {
      for (const batch of module.question_batches as QuestionBatch[]) {
        breakdown[moduleId][batch.question_type] =
          (breakdown[moduleId][batch.question_type] || 0) + batch.count
      }
    }
  }

  return breakdown
}

/**
 * Get detailed question batch breakdown per module including difficulty
 * Returns: { moduleId: [ { questionType, count, difficulty } ] }
 */
export function getModuleQuestionBatchBreakdown(
  quiz: Quiz,
): Record<
  string,
  Array<{ questionType: string; count: number; difficulty: string }>
> {
  if (!quiz.selected_modules) return {}

  const breakdown: Record<
    string,
    Array<{ questionType: string; count: number; difficulty: string }>
  > = {}

  for (const [moduleId, module] of Object.entries(
    quiz.selected_modules,
  ) as Array<[string, any]>) {
    breakdown[moduleId] = []

    if (module.question_batches) {
      for (const batch of module.question_batches as QuestionBatch[]) {
        breakdown[moduleId].push({
          questionType: batch.question_type,
          count: batch.count,
          difficulty: batch.difficulty || "medium", // Default to medium for backward compatibility
        })
      }
    }
  }

  return breakdown
}

/**
 * Validate question batches for a module
 * Returns array of i18n translation keys (empty if valid)
 * Keys use format "validation:questionBatch.keyName" or "validation:questionBatch.keyName:param" for interpolation
 */
export function validateModuleBatches(batches: QuestionBatch[]): string[] {
  const errors: string[] = []

  // Check batch count limit
  if (batches.length > VALIDATION_RULES.MAX_BATCHES_PER_MODULE) {
    errors.push("validation:questionBatch.maxBatches")
  }

  // Check for duplicate question type + difficulty combinations
  const combinations = batches.map(
    (batch) => `${batch.question_type}_${batch.difficulty || "medium"}`,
  )
  const uniqueCombinations = new Set(combinations)
  if (combinations.length !== uniqueCombinations.size) {
    errors.push("validation:questionBatch.duplicateCombinations")
  }

  // Check individual batch counts
  batches.forEach((batch, index) => {
    if (
      batch.count < VALIDATION_RULES.MIN_QUESTIONS_PER_BATCH ||
      batch.count > VALIDATION_RULES.MAX_QUESTIONS_PER_BATCH
    ) {
      errors.push(`validation:questionBatch.invalidCountWithIndex:${index + 1}`)
    }
  })

  return errors
}

/**
 * Pick the question type and difficulty for a newly added batch: the defaults
 * if no batch in the module uses them yet, otherwise the first combination not
 * used yet (the backend rejects duplicate type + difficulty pairs in a module).
 */
export function nextAvailableBatchCombination(batches: QuestionBatch[]): {
  question_type: QuestionType
  difficulty: QuestionDifficulty
} {
  const used = new Set(
    batches.map(
      (batch) => `${batch.question_type}_${batch.difficulty || "medium"}`,
    ),
  )
  const types: QuestionType[] = [
    QUESTION_BATCH_DEFAULTS.DEFAULT_QUESTION_TYPE,
    ...Object.values(QUESTION_TYPES),
  ]
  const difficulties: QuestionDifficulty[] = [
    QUESTION_BATCH_DEFAULTS.DEFAULT_DIFFICULTY,
    ...Object.values(QUESTION_DIFFICULTIES),
  ]
  for (const question_type of types) {
    for (const difficulty of difficulties) {
      if (!used.has(`${question_type}_${difficulty}`)) {
        return { question_type, difficulty }
      }
    }
  }
  return {
    question_type: QUESTION_BATCH_DEFAULTS.DEFAULT_QUESTION_TYPE,
    difficulty: QUESTION_BATCH_DEFAULTS.DEFAULT_DIFFICULTY,
  }
}

/**
 * Format question type for display
 */
export function formatQuestionTypeDisplay(questionType: string): string {
  return (
    QUESTION_TYPE_LABELS[questionType as keyof typeof QUESTION_TYPE_LABELS] ||
    questionType
  )
}
