export type RentalStatus =
  | 'requested'
  | 'confirmed'
  | 'out_for_delivery'
  | 'active'
  | 'return_requested'
  | 'return_in_transit'
  | 'returned'
  | 'completed'
  | 'cancelled';

export interface RentalCreatePayload {
  inventory_id: string;
  rental_days: number;
  delivery_address: string;
}

export interface RentalOrder {
  id: string;
  reader_id: string;
  library_id: string;
  inventory_id: string;
  delivery_partner_id?: string | null;
  rental_days: number;
  daily_rate: number;
  security_deposit: number;
  rental_fee: number;
  delivery_fee: number;
  total_paid: number;
  late_fee: number;
  damage_fee: number;
  refund_amount: number;
  status: RentalStatus;
  delivery_address: string;
  delivery_otp?: string | null;
  return_otp?: string | null;
  start_date?: string | null;
  due_date?: string | null;
  returned_date?: string | null;
  created_at: string;
  book_title?: string | null;
  book_author?: string | null;
  library_name?: string | null;
  transactions?: { type: string; status: string; payment_method: string; amount: number }[];
}
