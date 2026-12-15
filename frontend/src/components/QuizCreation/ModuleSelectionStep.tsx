import { Checkbox } from "@/components/ui/checkbox"
import {
  Alert,
  Box,
  Button,
  Card,
  HStack,
  Text,
  VStack,
} from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import type React from "react"
import { useCallback, useMemo, useState } from "react"
import { useTranslation } from "react-i18next"

import { CanvasService } from "@/client"
import { LoadingSkeleton } from "@/components/Common"
import { analyzeCanvasError } from "@/lib/utils"
import { ManualModuleDialog } from "./ManualModuleDialog"

interface Module {
  id: number
  name: string
}

interface ManualModule {
  id: string
  name: string
  contentPreview: string
  fullContent: string
  wordCount: number
  processingMetadata?: Record<string, any>
  isManual: true
}

interface ModuleSelectionStepProps {
  courseId: number
  selectedModules: { [id: string]: string }
  manualModules?: ManualModule[]
  onModulesSelect: (modules: { [id: string]: string }) => void
  onManualModuleAdd?: (module: ManualModule) => void
}

export function ModuleSelectionStep({
  courseId,
  selectedModules,
  manualModules = [],
  onModulesSelect,
  onManualModuleAdd,
}: ModuleSelectionStepProps) {
  const { t } = useTranslation("creation")
  const [isManualDialogOpen, setIsManualDialogOpen] = useState(false)
  // Show message if no course is selected
  if (!courseId || courseId <= 0) {
    return (
      <Alert.Root status="warning">
        <Alert.Indicator />
        <Alert.Title>{t("moduleSelection.noCourseSelected")}</Alert.Title>
        <Alert.Description>
          {t("moduleSelection.noCourseSelectedDescription")}
        </Alert.Description>
      </Alert.Root>
    )
  }

  const {
    data: modules,
    isLoading,
    error,
    refetch,
    isFetching,
  } = useQuery({
    queryKey: ["canvas-modules", courseId],
    queryFn: async () =>
      (
        await CanvasService.getCourseModules({
          path: { course_id: courseId },
        })
      ).data,
    retry: 1,
    retryDelay: 1000,
    staleTime: 30000,
    enabled: !!courseId && courseId > 0,
  })

  const handleModuleToggle = useCallback(
    (module: Module | ManualModule, checked: boolean) => {
      const newSelectedModules = { ...selectedModules }
      const moduleId = String(module.id)

      if (checked) {
        newSelectedModules[moduleId] = module.name
      } else {
        delete newSelectedModules[moduleId]
      }

      onModulesSelect(newSelectedModules)
    },
    [selectedModules, onModulesSelect],
  )

  const handleManualModuleCreated = useCallback(
    (moduleData: {
      moduleId: string
      name: string
      contentPreview: string
      fullContent: string
      wordCount: number
      processingMetadata?: Record<string, any>
    }) => {
      const manualModule: ManualModule = {
        id: moduleData.moduleId,
        name: moduleData.name,
        contentPreview: moduleData.contentPreview,
        fullContent: moduleData.fullContent,
        wordCount: moduleData.wordCount,
        processingMetadata: moduleData.processingMetadata,
        isManual: true,
      }

      // Add the manual module to the list
      onManualModuleAdd?.(manualModule)

      // Automatically select the new manual module
      const newSelectedModules = { ...selectedModules }
      newSelectedModules[moduleData.moduleId] = moduleData.name
      onModulesSelect(newSelectedModules)
    },
    [selectedModules, onModulesSelect, onManualModuleAdd],
  )

  const selectedCount = useMemo(
    () => Object.keys(selectedModules).length,
    [selectedModules],
  )

  if (isLoading || isFetching) {
    return (
      <VStack gap={4} align="stretch">
        <Text fontSize="lg" fontWeight="semibold">
          {isLoading
            ? t("moduleSelection.loadingModules")
            : t("common.retrying")}
        </Text>
        <LoadingSkeleton height="60px" lines={4} />
      </VStack>
    )
  }

  if (error) {
    const errorInfo = analyzeCanvasError(error)

    return (
      <Alert.Root status="error">
        <Alert.Indicator />
        <Alert.Title>{t("moduleSelection.failedToLoad")}</Alert.Title>
        <Alert.Description>
          <VStack gap={3} align="stretch">
            <Text>{errorInfo.userFriendlyMessage}</Text>
            <Text fontSize="sm" color="gray.600">
              {errorInfo.actionableGuidance}
            </Text>
            <Button
              variant="solid"
              size="sm"
              onClick={() => refetch()}
              disabled={isFetching}
              loading={isFetching}
            >
              {t("common.tryAgain")}
            </Button>
          </VStack>
        </Alert.Description>
      </Alert.Root>
    )
  }

  if (!modules || modules.length === 0) {
    return (
      <Alert.Root status="info">
        <Alert.Indicator />
        <Alert.Title>{t("moduleSelection.noModules")}</Alert.Title>
        <Alert.Description>
          {t("moduleSelection.noModulesDescription")}
        </Alert.Description>
      </Alert.Root>
    )
  }

  return (
    <VStack gap={4} align="stretch">
      <Box>
        <Text fontSize="lg" fontWeight="semibold" mb={2}>
          {t("moduleSelection.title")}
        </Text>
        <Text color="gray.600" fontSize="sm">
          {t("moduleSelection.description")}
        </Text>
        <Text color="gray.600" fontSize="sm">
          {t("moduleSelection.skipHint")}
        </Text>
      </Box>

      {/* Manual Module Creation Card */}
      <Card.Root
        variant="outline"
        cursor="pointer"
        _hover={{ borderColor: "green.300" }}
        borderColor="green.200"
        bg="green.50"
        onClick={() => setIsManualDialogOpen(true)}
        data-testid="add-manual-module-card"
      >
        <Card.Body p={4}>
          <HStack gap={3}>
            <Box fontSize="xl">➕</Box>
            <Box flex={1}>
              <Text fontWeight="medium" fontSize="md" color="green.700">
                {t("moduleSelection.addManualModule")}
              </Text>
              <Text fontSize="sm" color="green.600" mt={1}>
                {t("moduleSelection.addManualModuleDescription")}
              </Text>
            </Box>
            <Button
              size="sm"
              colorScheme="green"
              variant="outline"
              onClick={(e) => {
                e.stopPropagation()
                setIsManualDialogOpen(true)
              }}
            >
              {t("moduleSelection.addModule")}
            </Button>
          </HStack>
        </Card.Body>
      </Card.Root>

      <VStack gap={3} align="stretch">
        {/* Canvas Modules */}
        {modules.map((module) => (
          <Card.Root
            key={module.id}
            variant="outline"
            cursor="pointer"
            _hover={{ borderColor: "blue.300" }}
            borderColor={selectedModules[module.id] ? "blue.500" : "gray.200"}
            bg={selectedModules[module.id] ? "blue.50" : "white"}
            onClick={() => {
              handleModuleToggle(module, !selectedModules[module.id])
            }}
            data-testid={`module-card-${module.id}`}
          >
            <Card.Body p={4}>
              <HStack gap={3}>
                <Checkbox
                  checked={!!selectedModules[module.id]}
                  inputProps={{
                    onChange: (e: React.ChangeEvent<HTMLInputElement>) =>
                      handleModuleToggle(module, e.target.checked),
                    onClick: (e: React.MouseEvent) => e.stopPropagation(),
                  }}
                />
                <Box flex={1}>
                  <Text fontWeight="medium" fontSize="md" lineClamp={2}>
                    {module.name || t("moduleSelection.unnamedModule")}
                  </Text>
                </Box>
              </HStack>
            </Card.Body>
          </Card.Root>
        ))}

        {/* Manual Modules */}
        {manualModules.map((module) => (
          <Card.Root
            key={module.id}
            variant="outline"
            cursor="pointer"
            _hover={{ borderColor: "blue.300" }}
            borderColor={selectedModules[module.id] ? "blue.500" : "gray.200"}
            bg={selectedModules[module.id] ? "blue.50" : "white"}
            onClick={() => {
              handleModuleToggle(module, !selectedModules[module.id])
            }}
            data-testid={`manual-module-card-${module.id}`}
          >
            <Card.Body p={4}>
              <HStack gap={3}>
                <Checkbox
                  checked={!!selectedModules[module.id]}
                  inputProps={{
                    onChange: (e: React.ChangeEvent<HTMLInputElement>) =>
                      handleModuleToggle(module, e.target.checked),
                    onClick: (e: React.MouseEvent) => e.stopPropagation(),
                  }}
                />
                <Box flex={1}>
                  <HStack gap={2} align="center">
                    <Text fontWeight="medium" fontSize="md" lineClamp={2}>
                      {module.name || t("moduleSelection.unnamedModule")}
                    </Text>
                    <Box
                      px={2}
                      py={1}
                      bg="purple.100"
                      color="purple.800"
                      fontSize="xs"
                      fontWeight="medium"
                      borderRadius="md"
                    >
                      {t("moduleSelection.manual")}
                    </Box>
                  </HStack>
                  <Text fontSize="sm" color="gray.600" mt={1}>
                    {module.wordCount.toLocaleString()} {t("common.words")}
                  </Text>
                </Box>
              </HStack>
            </Card.Body>
          </Card.Root>
        ))}
      </VStack>

      {selectedCount > 0 && (
        <Alert.Root status="success">
          <Alert.Indicator />
          <Alert.Description>
            {t("moduleSelection.selectedCount", { count: selectedCount })}
          </Alert.Description>
        </Alert.Root>
      )}

      {/* Manual Module Dialog */}
      <ManualModuleDialog
        isOpen={isManualDialogOpen}
        onOpenChange={setIsManualDialogOpen}
        onModuleCreated={handleManualModuleCreated}
      />
    </VStack>
  )
}
