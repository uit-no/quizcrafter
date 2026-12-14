import { Card, HStack, Icon, Text } from "@chakra-ui/react"
import { useTranslation } from "react-i18next"
import { LuTriangleAlert } from "react-icons/lu"

import { useLlmStatus } from "@/hooks/api"

/**
 * Development-only warning card shown when question generation falls back
 * to the mock LLM provider (Azure OpenAI not configured).
 *
 * The backend only reports the fallback when ENVIRONMENT=local, so this
 * renders nothing in staging or production.
 */
export function LlmFallbackNotice() {
  const { t } = useTranslation("common")
  const { data } = useLlmStatus()

  if (!data?.mock_fallback_active) {
    return null
  }

  return (
    <Card.Root
      borderColor="orange.300"
      bg="orange.50"
      data-testid="llm-fallback-notice"
    >
      <Card.Body py={4}>
        <HStack align="start" gap={3}>
          <Icon color="orange.500" boxSize={5} mt={0.5}>
            <LuTriangleAlert />
          </Icon>
          <Text fontWeight="semibold" color="orange.800">
            {t("llmFallback.title")}
          </Text>
        </HStack>
        <Text mt={1} ml={8} fontSize="sm" color="orange.800">
          {t("llmFallback.description")}
        </Text>
      </Card.Body>
    </Card.Root>
  )
}
