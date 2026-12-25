export type LibraryStatus = 'pending' | 'approved' | 'suspended';
export type BookCondition = 'new' | 'good' | 'fair';

export interface Library {
  id: string;
  owner_id: string;
  name: string;
  address: string;
  phone?: string | null;
  latitude: number;
  longitude: number;
  status: LibraryStatus;
  review_version: string;
  created_at: string;
  distance_km?: number | null;
}

export interface LibraryCreateData {
  name: string;
  address: string;
  phone?: string;
  latitude: number;
  longitude: number;
}

export type LibraryEditData = Pick<Library, 'name' | 'address' | 'phone' | 'latitude' | 'longitude'>;

export interface Book {
  id: string;
  title: string;
  author: string;
  isbn: string;
  genre?: string | null;
  description?: string | null;
  cover_image_url?: string | null;
  publisher?: string | null;
  publication_year?: number | null;
  created_at: string;
}

export interface InventoryItem {
  id: string;
  library_id: string;
  book_id: string;
  total_copies: number;
  available_copies: number;
  rental_price_per_day: number;
  security_deposit: number;
  condition: BookCondition;
  baseline_photo_url?: string | null;
  created_at: string;
  book: Book;
}

export interface InventoryUpdate {
  total_copies: number;
  rental_price_per_day: number;
  security_deposit: number;
  condition: BookCondition;
}

export interface AddBookInventoryData {
  title: string;
  author: string;
  isbn: string;
  genre?: string;
  description?: string;
  cover_image_url?: string;
  total_copies: number;
  rental_price_per_day: number;
  security_deposit: number;
  condition: BookCondition;
  baseline_photo_url?: string;
}
