import api from './api';
import { Book } from '../types/library';

export interface NearbyStockInfo {
  inventory_id: string;
  library_id: string;
  library_name: string;
  library_address: string;
  distance_km: number;
  available_copies: number;
  rental_price_per_day: number;
  security_deposit: number;
  condition: string;
}

export interface BookDiscoveryItem {
  book: Book;
  closest_distance_km: number;
  min_rental_price_per_day: number;
  min_security_deposit: number;
  total_available_copies_nearby: number;
  nearby_libraries: NearbyStockInfo[];
}

export const bookService = {
  // Discover nearby books based on reader GPS and radius
  async discoverNearby(
    latitude: number,
    longitude: number,
    radiusKm: number = 10.0,
    query?: string,
    availableOnly: boolean = true,
    sort: 'distance' | 'price' | 'title' = 'distance'
  ): Promise<BookDiscoveryItem[]> {
    const response = await api.get<BookDiscoveryItem[]>('/books/discover', {
      params: {
        latitude,
        longitude,
        radius_km: radiusKm,
        query: query || undefined,
        available_only: availableOnly,
        sort,
      },
    });
    return response.data;
  },

  // Search master catalog
  async searchCatalog(query?: string, genre?: string): Promise<Book[]> {
    const response = await api.get<Book[]>('/books/', {
      params: {
        query: query || undefined,
        genre: genre || undefined,
      },
    });
    return response.data;
  },
};
