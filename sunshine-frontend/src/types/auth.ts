export interface UserInfo {
  id: number
  username: string
  nombre_completo: string
  roles: string[]
  permissions: string[]
  email?: string
}

export interface LoginRequest {
  username: string
  password: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: UserInfo
}

export interface RefreshTokenRequest {
  refresh_token: string
}

export interface ChangePasswordRequest {
  current_password: string
  new_password: string
}

export interface CreateUserRequest {
  username: string
  password: string
  nombre_completo: string
  roles: string[]
  brevete?: string
}