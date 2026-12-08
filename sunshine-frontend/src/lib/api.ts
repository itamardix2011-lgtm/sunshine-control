import ky, { KyInstance, Options, HTTPError } from 'ky'
import { getToken, removeToken } from './auth'

const API_URL = import.meta.env.VITE_API_URL || '/api/v1'

async function parseJsonResponse<T>(response: Response): Promise<T> {
  const body = await response.text()
  if (!body.trim()) return undefined as T
  try {
    return JSON.parse(body) as T
  } catch {
    throw new Error('La API devolvió una respuesta que no es JSON válido.')
  }
}

class ApiClient {
  private client: KyInstance
  private multipartClient: KyInstance

  constructor() {
    const hooks = {
      beforeRequest: [
        (request: Request) => {
          const token = getToken()
          if (token) request.headers.set('Authorization', `Bearer ${token}`)
        }
      ],
      afterResponse: [
        async (_request: Request, _options: Options, response: Response) => {
          if (response.status === 401) {
            removeToken()
            window.location.href = '/login'
          }
          return response
        }
      ]
    }
    this.client = ky.create({
      prefixUrl: API_URL,
      headers: {
        'Content-Type': 'application/json'
      },
      timeout: 30000,
      hooks
    })
    this.multipartClient = ky.create({ prefixUrl: API_URL, timeout: 120000, hooks })
  }

  get<T = unknown>(url: string, options?: Options): Promise<T> {
    return this.request<T>('get', url, options)
  }

  post<T = unknown>(url: string, body?: unknown, options?: Options): Promise<T> {
    return this.request<T>('post', url, { ...options, json: body })
  }

  async postForm<T = unknown>(url: string, body: FormData): Promise<T> {
    try {
      const path = url.replace(/^\/+/, '')
      return await parseJsonResponse<T>(await this.multipartClient.post(path, { body }))
    } catch (error) {
      if (error instanceof HTTPError) {
        const errorData = await error.response.json().catch(() => ({}))
        throw new ApiError(error.response.status, errorData.message || errorData.detail || error.message, errorData.code)
      }
      throw error
    }
  }

  put<T = unknown>(url: string, body?: unknown, options?: Options): Promise<T> {
    return this.request<T>('put', url, { ...options, json: body })
  }

  patch<T = unknown>(url: string, body?: unknown, options?: Options): Promise<T> {
    return this.request<T>('patch', url, { ...options, json: body })
  }

  del<T = unknown>(url: string, options?: Options): Promise<T> {
    return this.request<T>('delete', url, options)
  }

  delete<T = unknown>(url: string, options?: Options): Promise<T> {
    return this.request<T>('delete', url, options)
  }

  private async request<T>(method: string, url: string, options?: Options): Promise<T> {
    try {
      let response: Response
      const path = url.replace(/^\/+/, '')
      if (method === 'get') response = await this.client.get(path, options)
      else if (method === 'post') response = await this.client.post(path, options)
      else if (method === 'put') response = await this.client.put(path, options)
      else if (method === 'patch') response = await this.client.patch(path, options)
      else response = await this.client.delete(path, options)
      return await parseJsonResponse<T>(response)
    } catch (error) {
      if (error instanceof HTTPError) {
        const errorData = await error.response.json().catch(() => ({}))
        throw new ApiError(
          error.response.status,
          errorData.message || errorData.detail || error.message,
          errorData.code
        )
      }
      throw error
    }
  }
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public code?: string
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

export const api = new ApiClient()

// Tipos de respuesta
export interface PaginatedResponse<T> {
  data: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}
