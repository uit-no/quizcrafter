import {
  Box,
  Button,
  Card,
  Container,
  HStack,
  Progress,
  Text,
  VStack,
} from "@chakra-ui/react"
import { createFileRoute, useNavigate } from "@tanstack/react-router"
import { useCallback, useState } from "react"
import { useTranslation } from "react-i18next"

import {
  type QuestionBatch,
  type QuizLanguage,
  QuizService,
  type QuizTone,
} from "@/client"
import { LlmFallbackNotice } from "@/components/Common"
import { CourseSelectionStep } from "@/components/QuizCreation/CourseSelectionStep"
import { ModuleQuestionSelectionStep } from "@/components/QuizCreation/ModuleQuestionSelectionStep"
import { ModuleSelectionStep } from "@/components/QuizCreation/ModuleSelectionStep"
import { QuizSettingsStep } from "@/components/QuizCreation/QuizSettingsStep"
import { useCustomToast, useErrorHandler } from "@/hooks/common"
import { QUIZ_LANGUAGES, QUIZ_TONES } from "@/lib/constants"
import { validateModuleBatches } from "@/lib/utils"

export const Route = createFileRoute("/_layout/create-quiz")({
  component: CreateQuiz,
})

interface ManualModule {
  id: string
  name: string
  contentPreview: string
  fullContent: string // Required - full processed content
  wordCount: number
  processingMetadata?: Record<string, any>
  isManual: true
}

interface QuizFormData {
  selectedCourse?: {
    id: number
    name: string
  }
  selectedModules?: { [id: string]: string }
  manualModules?: ManualModule[]
  moduleQuestions?: { [id: string]: QuestionBatch[] }
  title?: string
  language?: QuizLanguage
  tone?: QuizTone
  customInstructions?: string
}

const TOTAL_STEPS = 4 // Course selection, Module selection, Questions per module, Quiz settings

function CreateQuiz() {
  const navigate = useNavigate()
  const { t } = useTranslation("creation")
  const [currentStep, setCurrentStep] = useState(1)
  const [formData, setFormData] = useState<QuizFormData>({})
  const [isCreating, setIsCreating] = useState(false)
  const { showSuccessToast, showErrorToast } = useCustomToast()
  const { handleError } = useErrorHandler()

  const handleNext = () => {
    if (currentStep < TOTAL_STEPS) {
      setCurrentStep(currentStep + 1)
    }
  }

  const handlePrevious = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1)
    }
  }

  const handleCancel = () => {
    navigate({ to: "/" })
  }

  const updateFormData = useCallback((data: Partial<QuizFormData>) => {
    setFormData((prev) => ({ ...prev, ...data }))
  }, [])

  const handleModuleSelection = useCallback(
    (modules: { [id: string]: string }) => {
      const moduleQuestions = { ...formData.moduleQuestions }

      // Initialize empty arrays for newly selected modules
      for (const moduleId of Object.keys(modules)) {
        if (!moduleQuestions[moduleId]) {
          moduleQuestions[moduleId] = []
        }
      }

      // Remove deselected modules
      for (const moduleId of Object.keys(moduleQuestions)) {
        if (!modules[moduleId]) {
          delete moduleQuestions[moduleId]
        }
      }

      updateFormData({
        selectedModules: modules,
        moduleQuestions,
      })
    },
    [formData.moduleQuestions, updateFormData],
  )

  const handleManualModuleAdd = useCallback(
    (module: ManualModule) => {
      const currentManualModules = formData.manualModules || []
      updateFormData({
        manualModules: [...currentManualModules, module],
      })
    },
    [formData.manualModules, updateFormData],
  )

  const handleModuleQuestionChange = useCallback(
    (moduleId: string, batches: QuestionBatch[]) => {
      updateFormData({
        moduleQuestions: {
          ...formData.moduleQuestions,
          [moduleId]: batches,
        },
      })
    },
    [formData.moduleQuestions, updateFormData],
  )

  const handleCreateQuiz = async () => {
    if (
      !formData.selectedCourse ||
      !formData.selectedModules ||
      !formData.moduleQuestions ||
      !formData.title
    ) {
      showErrorToast(t("errors.missingData"))
      return
    }

    setIsCreating(true)

    try {
      // Transform data to new backend format
      const selectedModulesWithBatches = Object.entries(
        formData.selectedModules,
      ).reduce<Record<string, any>>((acc, [moduleId, moduleName]) => {
        // Check if this is a manual module
        const isManual = moduleId.startsWith("manual_")

        // Base module data
        const moduleData: any = {
          name: moduleName,
          question_batches: formData.moduleQuestions?.[moduleId] || [],
          source_type: isManual ? "manual" : "canvas",
        }

        // For manual modules, add content fields
        if (isManual) {
          const manualModule = formData.manualModules?.find(
            (m) => m.id === moduleId,
          )
          if (manualModule) {
            moduleData.content = manualModule.fullContent
            moduleData.word_count = manualModule.wordCount
            moduleData.processing_metadata =
              manualModule.processingMetadata || {}
            moduleData.content_type = "text" // Default content type
          }
        }

        acc[moduleId] = moduleData
        return acc
      }, {})

      const quizData = {
        canvas_course_id: formData.selectedCourse.id,
        canvas_course_name: formData.selectedCourse.name,
        selected_modules: selectedModulesWithBatches,
        title: formData.title,
        language: formData.language || QUIZ_LANGUAGES.ENGLISH,
        tone: formData.tone || QUIZ_TONES.ACADEMIC,
        custom_instructions: formData.customInstructions || null,
      }

      const { data: response } = await QuizService.createNewQuiz({
        body: quizData,
      })

      if (response) {
        showSuccessToast(t("success.created"))
        navigate({ to: `/quiz/${response.id}`, params: { id: response.id! } })
      } else {
        throw new Error(t("errors.createFailed"))
      }
    } catch (error) {
      handleError(error)
    } finally {
      setIsCreating(false)
    }
  }

  const getStepTitle = () => {
    switch (currentStep) {
      case 1:
        return t("steps.selectCourse")
      case 2:
        return t("steps.selectModules")
      case 3:
        return t("steps.configureQuestions")
      case 4:
        return t("steps.quizConfiguration")
      default:
        return t("title")
    }
  }

  const renderStep = () => {
    switch (currentStep) {
      case 1:
        return (
          <CourseSelectionStep
            selectedCourse={formData.selectedCourse}
            onCourseSelect={(course) =>
              updateFormData({
                selectedCourse: course,
                title: course.name, // Auto-fill title with course name
              })
            }
            title={formData.title}
            onTitleChange={(title) => updateFormData({ title })}
          />
        )
      case 2:
        return (
          <ModuleSelectionStep
            courseId={formData.selectedCourse?.id || 0}
            selectedModules={formData.selectedModules || {}}
            manualModules={formData.manualModules || []}
            onModulesSelect={handleModuleSelection}
            onManualModuleAdd={handleManualModuleAdd}
          />
        )
      case 3:
        return (
          <ModuleQuestionSelectionStep
            selectedModules={Object.fromEntries(
              Object.entries(formData.selectedModules || {}).map(
                ([id, name]) => [id, name],
              ),
            )}
            moduleQuestions={formData.moduleQuestions || {}}
            onModuleQuestionChange={handleModuleQuestionChange}
          />
        )
      case 4:
        return (
          <QuizSettingsStep
            settings={{
              language: formData.language || QUIZ_LANGUAGES.ENGLISH,
              tone: formData.tone || QUIZ_TONES.ACADEMIC,
              customInstructions: formData.customInstructions || "",
            }}
            onSettingsChange={(settings) =>
              updateFormData({
                language: settings.language,
                tone: settings.tone,
                customInstructions: settings.customInstructions,
              })
            }
          />
        )
      default:
        return null
    }
  }

  const isStepValid = () => {
    switch (currentStep) {
      case 1:
        return (
          formData.selectedCourse != null &&
          formData.title != null &&
          formData.title.trim().length > 0
        )
      case 2:
        return (
          formData.selectedModules != null &&
          Object.keys(formData.selectedModules).length > 0
        )
      case 3: {
        // Validate question batches instead of simple counts
        if (!formData.moduleQuestions) return false

        const hasValidBatches = Object.values(formData.moduleQuestions).every(
          (batches) => {
            // Each module must have at least one batch
            if (batches.length === 0) return false

            // Same rules the backend enforces: batch limit, valid counts and
            // no duplicate question type + difficulty combinations
            return validateModuleBatches(batches).length === 0
          },
        )

        return (
          hasValidBatches && Object.keys(formData.moduleQuestions).length > 0
        )
      }
      case 4:
        // Step 4 is always valid since we have default values
        return true
      default:
        return false
    }
  }

  return (
    <Container maxW="4xl" py={8}>
      <VStack gap={6} align="stretch">
        {/* Header */}
        <Box>
          <Text fontSize="3xl" fontWeight="bold">
            {t("title")}
          </Text>
          <Text color="gray.600">
            {t("stepOf", {
              current: currentStep,
              total: TOTAL_STEPS,
              stepName: getStepTitle(),
            })}
          </Text>
        </Box>

        <LlmFallbackNotice />

        {/* Progress Bar */}
        <Progress.Root
          value={(currentStep / TOTAL_STEPS) * 100}
          colorScheme="blue"
          size="lg"
          borderRadius="md"
        >
          <Progress.Track>
            <Progress.Range />
          </Progress.Track>
        </Progress.Root>

        {/* Step Content */}
        <Card.Root>
          <Card.Body p={8}>{renderStep()}</Card.Body>
        </Card.Root>

        {/* Navigation Buttons */}
        <HStack justify="space-between">
          <Button variant="outline" onClick={handleCancel}>
            {t("navigation.cancel")}
          </Button>

          <HStack>
            {currentStep > 1 && (
              <Button variant="outline" onClick={handlePrevious}>
                {t("navigation.previous")}
              </Button>
            )}

            {currentStep < TOTAL_STEPS ? (
              <Button
                colorScheme="blue"
                onClick={handleNext}
                disabled={!isStepValid()}
              >
                {t("navigation.next")}
              </Button>
            ) : (
              <Button
                colorScheme="green"
                disabled={!isStepValid()}
                onClick={handleCreateQuiz}
                loading={isCreating}
              >
                {t("navigation.createQuiz")}
              </Button>
            )}
          </HStack>
        </HStack>
      </VStack>
    </Container>
  )
}
