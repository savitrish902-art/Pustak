import api from './api';
import { RentalOrder, RentalCreatePayload } from '../types/rental';

export const rentalService = {
  async getTestPaymentReview(): Promise<{ order_id: string; payment_id: string; rental_id: string | null; status: string; refund_paise: number }[]> {
    const response = await api.get('/payments/test-review');
    return response.data;
  },
  async getPaymentMode(): Promise<'simulated' | 'razorpay_test'> {
    const response = await api.get<{ mode: 'simulated' | 'razorpay_test' }>('/payments/mode');
    return response.data.mode;
  },
  // Place a rental order with simulated payment
  async placeRental(payload: RentalCreatePayload): Promise<RentalOrder> {
    const response = await api.post<RentalOrder>('/rentals/', payload);
    return response.data;
  },

  // Get active and past rentals for the logged-in reader
  async getMyRentals(): Promise<RentalOrder[]> {
    const response = await api.get<RentalOrder[]>('/rentals/my-rentals');
    return response.data;
  },

  // Get incoming orders for the logged-in library owner
  async getLibraryOrders(): Promise<RentalOrder[]> {
    const response = await api.get<RentalOrder[]>('/rentals/library-orders');
    return response.data;
  },

  // Library owner confirms & packs the book
  async confirmOrder(rentalId: string): Promise<RentalOrder> {
    const response = await api.put<RentalOrder>(`/rentals/${rentalId}/confirm`);
    return response.data;
  },

  // Get details of a single rental order
  async getRentalById(rentalId: string): Promise<RentalOrder> {
    const response = await api.get<RentalOrder>(`/rentals/${rentalId}`);
    return response.data;
  },

  async requestReturn(rentalId: string): Promise<RentalOrder> {
    const response = await api.post<RentalOrder>(`/rentals/${rentalId}/request-return`);
    return response.data;
  },

  async cancelRental(rentalId: string): Promise<RentalOrder> {
    const response = await api.post<RentalOrder>(`/rentals/${rentalId}/cancel`);
    return response.data;
  },

  async completeReturn(rentalId: string, damage_fee: number): Promise<RentalOrder> {
    const response = await api.post<RentalOrder>(`/rentals/${rentalId}/complete-return`, { damage_fee });
    return response.data;
  },
};
