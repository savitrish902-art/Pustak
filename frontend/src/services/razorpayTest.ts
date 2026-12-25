import api from './api';
import { RentalCreatePayload, RentalOrder } from '../types/rental';

interface CheckoutOrder { order_id: string; amount: number; currency: string; key_id: string }
interface PaymentResult { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }
interface CheckoutInstance { open: () => void; on: (event: string, callback: () => void) => void }
type CheckoutConstructor = new (options: Record<string, unknown>) => CheckoutInstance;

let scriptPromise: Promise<void> | undefined;
function loadCheckout(): Promise<void> {
  if ((window as unknown as { Razorpay?: CheckoutConstructor }).Razorpay) return Promise.resolve();
  if (!scriptPromise) scriptPromise = new Promise<void>((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.onload = () => resolve();
    script.onerror = () => { script.remove(); scriptPromise = undefined; reject(new Error('Could not load test checkout.')); };
    document.body.appendChild(script);
  });
  return scriptPromise;
}

export async function checkoutRazorpayTest(payload: RentalCreatePayload): Promise<RentalOrder> {
  await loadCheckout();
  const Checkout = (window as unknown as { Razorpay?: CheckoutConstructor }).Razorpay;
  if (!Checkout) throw new Error('Test checkout is unavailable.');
  const { data: order } = await api.post<CheckoutOrder>('/payments/orders', payload);
  return new Promise((resolve, reject) => {
    const checkout = new Checkout({ key: order.key_id, order_id: order.order_id, amount: order.amount,
      currency: order.currency, name: 'PUSTAK', description: 'Test rental payment',
      modal: { ondismiss: () => reject(new Error('Test checkout was closed.')) },
      handler: async (result: PaymentResult) => {
        try {
          const response = await api.post<RentalOrder>('/payments/confirm', { order_id: result.razorpay_order_id,
            payment_id: result.razorpay_payment_id, signature: result.razorpay_signature });
          resolve(response.data);
        } catch (error) { reject(error); }
      },
    });
    checkout.on('payment.failed', () => reject(new Error('Test payment failed.')));
    checkout.open();
  });
}
