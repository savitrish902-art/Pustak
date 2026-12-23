export interface DeliveryTask {
  rental_id: string;
  book_title: string;
  book_author: string;
  library_name: string;
  library_address: string;
  delivery_address: string;
  rental_days: number;
  payout_amount: number;
  status: string;
  created_at: string;
}

export interface OTPVerifyPayload {
  otp_code: string;
}
