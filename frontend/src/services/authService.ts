import api from './api';
import { AuthResponse, LoginCredentials, ProfileUpdate, RegisterData, User } from '../types/auth';

export const authService = {
  // Register a new user
  async register(data: RegisterData): Promise<User> {
    const response = await api.post<User>('/auth/register', data);
    return response.data;
  },

  // Log in with email and password
  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    const response = await api.post<AuthResponse>('/auth/login', credentials);
    return response.data;
  },

  // Fetch current authenticated user's profile
  async getCurrentUser(): Promise<User> {
    const response = await api.get<User>('/auth/me');
    return response.data;
  },

  async changePassword(current_password: string, new_password: string): Promise<void> {
    await api.post('/auth/change-password', { current_password, new_password });
  },

  async updateProfile(data: ProfileUpdate): Promise<User> {
    const response = await api.patch<User>('/auth/me', data);
    return response.data;
  },

  async requestPasswordReset(email: string): Promise<void> {
    await api.post('/auth/forgot-password', { email });
  },

  async resetPassword(token: string, new_password: string): Promise<void> {
    await api.post('/auth/reset-password', { token, new_password });
  },

  async requestEmailVerification(email: string): Promise<void> {
    await api.post('/auth/request-email-verification', { email });
  },

  async verifyEmail(token: string): Promise<void> {
    await api.post('/auth/verify-email', { token });
  },
};
