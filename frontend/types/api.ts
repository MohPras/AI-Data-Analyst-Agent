export type SuccessResponse<T> = { success: true; message: string; data: T };
export type PaginationMeta = { page: number; page_size: number; total_items: number; total_pages: number };
export type PaginatedResponse<T> = SuccessResponse<T[]> & { pagination: PaginationMeta };
