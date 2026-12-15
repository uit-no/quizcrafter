import axios from "axios"

import { client } from "@/client/client.gen"
import { STORAGE_KEYS } from "@/lib/constants"
import { ApiError } from "./ApiError"

export const configureApiClient = () => {
  client.setConfig({
    baseURL: import.meta.env.VITE_API_URL,
    auth: () => localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN) || "",
  })

  // Turn HTTP error responses into ApiError. Network errors (no response)
  // are passed through unchanged.
  client.instance.interceptors.response.use(undefined, (error) => {
    if (axios.isAxiosError(error) && error.response) {
      return Promise.reject(ApiError.fromAxiosError(error))
    }
    return Promise.reject(error)
  })
}

export const isAuthenticated = (): boolean => {
  return localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN) !== null
}

export const clearAuthToken = (): void => {
  localStorage.removeItem(STORAGE_KEYS.ACCESS_TOKEN)
}

export const setAuthToken = (token: string): void => {
  localStorage.setItem(STORAGE_KEYS.ACCESS_TOKEN, token)
}
