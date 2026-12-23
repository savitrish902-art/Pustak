import api from './api';
import { DeliveryTask, OTPVerifyPayload } from '../types/delivery';
import { RentalOrder } from '../types/rental';

export const deliveryService = {
  // Get all confirmed orders ready for pickup by delivery partner
  async getAvailableTasks(): Promise<DeliveryTask[]> {
    const response = await api.get<DeliveryTask[]>('/deliveries/available');
    return response.data;
  },

  // Get active run deliveries currently assigned / out for delivery
  async getActiveDeliveries(): Promise<RentalOrder[]> {
    const response = await api.get<RentalOrder[]>('/deliveries/active-run');
    return response.data;
  },

  async getAvailableReturns(): Promise<DeliveryTask[]> {
    const response = await api.get<DeliveryTask[]>('/deliveries/returns/available');
    return response.data;
  },

  async getActiveReturns(): Promise<RentalOrder[]> {
    const response = await api.get<RentalOrder[]>('/deliveries/returns/active-run');
    return response.data;
  },

  async acceptReturn(rentalId: string): Promise<RentalOrder> {
    const response = await api.post<RentalOrder>(`/deliveries/${rentalId}/accept-return`);
    return response.data;
  },

  async verifyReturnOtp(rentalId: string, otpCode: string): Promise<RentalOrder> {
    const response = await api.post<RentalOrder>(`/deliveries/${rentalId}/verify-return-otp`, { otp_code: otpCode });
    return response.data;
  },

  // Accept a task and pick it up from the library (status -> out_for_delivery)
  async acceptTask(rentalId: string): Promise<RentalOrder> {
    const response = await api.post<RentalOrder>(`/deliveries/${rentalId}/accept`);
    return response.data;
  },

  // Verify reader's 4-digit OTP at doorstep to activate the rental loan
  async verifyOtp(rentalId: string, otpCode: string): Promise<RentalOrder> {
    const response = await api.post<RentalOrder>(`/deliveries/${rentalId}/verify-otp`, {
      otp_code: otpCode,
    } as OTPVerifyPayload);
    return response.data;
  },
};
