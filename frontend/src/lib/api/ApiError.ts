import type { AxiosError } from "axios"

/**
 * Error thrown for API responses with an error status.
 *
 * The generated client throws axios errors; the response interceptor in
 * ./client.ts converts them to ApiError so error handling can rely on
 * status, url and the parsed response body.
 */
export class ApiError extends Error {
  public readonly url: string
  public readonly status: number
  public readonly statusText: string
  public readonly body: unknown

  constructor({
    url,
    status,
    statusText,
    body,
    message,
  }: {
    url: string
    status: number
    statusText: string
    body: unknown
    message: string
  }) {
    super(message)

    this.name = "ApiError"
    this.url = url
    this.status = status
    this.statusText = statusText
    this.body = body
  }

  static fromAxiosError(error: AxiosError): ApiError {
    const response = error.response
    return new ApiError({
      url: error.config?.url ?? "",
      status: response?.status ?? 0,
      statusText: response?.statusText ?? "",
      body: response?.data,
      message: error.message,
    })
  }
}
