import api from './api';
import {
  Library,
  LibraryCreateData,
  LibraryEditData,
  InventoryItem,
  InventoryUpdate,
  AddBookInventoryData,
  Book,
} from '../types/library';

export const libraryService = {
  // Fetch current library owner's library
  async getMyLibrary(): Promise<Library | null> {
    try {
      const response = await api.get<Library>('/libraries/me');
      return response.data;
    } catch (err: any) {
      if (err.response?.status === 404) {
        return null; // Owner has not registered a library yet
      }
      throw err;
    }
  },

  // Register a new library
  async registerLibrary(data: LibraryCreateData): Promise<Library> {
    const response = await api.post<Library>('/libraries/', data);
    return response.data;
  },

  async updateMyLibrary(data: LibraryEditData): Promise<Library> {
    const response = await api.put<Library>('/libraries/me', data);
    return response.data;
  },

  // Get current library owner's inventory
  async getMyInventory(): Promise<InventoryItem[]> {
    const response = await api.get<InventoryItem[]>('/inventory/my-library');
    return response.data;
  },

  async updateInventory(id: string, data: InventoryUpdate): Promise<InventoryItem> {
    const response = await api.put<InventoryItem>(`/inventory/${id}`, data);
    return response.data;
  },

  // Add book to catalog + stock it into library inventory
  async addBookAndStock(data: AddBookInventoryData): Promise<InventoryItem> {
    // 1. Add book to master catalog
    const bookResponse = await api.post<Book>('/books/', {
      title: data.title,
      author: data.author,
      isbn: data.isbn,
      genre: data.genre || undefined,
      description: data.description || undefined,
      cover_image_url: data.cover_image_url || undefined,
    });

    const book = bookResponse.data;

    // 2. Stock copies into library inventory
    const inventoryResponse = await api.post<InventoryItem>('/inventory/', {
      book_id: book.id,
      total_copies: data.total_copies,
      rental_price_per_day: data.rental_price_per_day,
      security_deposit: data.security_deposit,
      condition: data.condition,
      baseline_photo_url: data.baseline_photo_url || undefined,
    });

    return inventoryResponse.data;
  },

  // Get nearby libraries for readers
  async getNearbyLibraries(
    latitude: number,
    longitude: number,
    radiusKm: number = 10.0
  ): Promise<Library[]> {
    const response = await api.get<Library[]>('/libraries/nearby', {
      params: {
        latitude,
        longitude,
        radius_km: radiusKm,
      },
    });
    return response.data;
  },

  async getAllForAdmin(): Promise<Library[]> {
    const response = await api.get<Library[]>('/libraries/admin/all');
    return response.data;
  },

  async reviewLibrary(library: Library, status: Library['status']): Promise<Library> {
    const response = await api.put<Library>(`/libraries/admin/${library.id}/status`, { status, review_version: library.review_version });
    return response.data;
  },
};
