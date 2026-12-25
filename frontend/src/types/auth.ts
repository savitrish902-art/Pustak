export type UserRole = 'reader' | 'library_owner' | 'delivery_partner' | 'admin';

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  role: UserRole;
  latitude?: number | null;
  longitude?: number | null;
  address?: string | null;
  is_active: boolean;
  created_at: string;
  email_verified_at?: string | null;
  email_verification_required?: boolean;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface ProfileUpdate {
  full_name: string;
  phone: string | null;
  address: string | null;
  latitude: number | null;
  longitude: number | null;
}

export interface RegisterData {
  email: string;
  password: string;
  full_name: string;
  phone?: string;
  role: UserRole;
  address?: string;
  latitude?: number;
  longitude?: number;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}
