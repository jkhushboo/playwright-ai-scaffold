import { ApiClient, ApiResult } from "../ApiClient";

/**
 * Worked example of a resource client: one class per API resource, one
 * method per operationId in the OpenAPI spec, named after it. Tests call
 * these instead of building paths by hand, so an endpoint change is fixed in
 * one place. Generated clients (api-test-generator agent) follow this shape.
 */
export interface NewItem {
  name: string;
  quantity?: number;
}

export interface Item {
  id: string;
  name: string;
  quantity: number;
  createdAt: string;
}

export class ItemsApi {
  constructor(private readonly api: ApiClient) {}

  /** operationId: listItems */
  listItems(): Promise<ApiResult<{ items: Item[] }>> {
    return this.api.get("/api/items");
  }

  /** operationId: createItem */
  createItem(item: NewItem): Promise<ApiResult<Item>> {
    return this.api.post("/api/items", { data: item });
  }

  /** operationId: getItem */
  getItem(id: string): Promise<ApiResult<Item>> {
    return this.api.get(`/api/items/${encodeURIComponent(id)}`);
  }

  /** operationId: deleteItem */
  deleteItem(id: string): Promise<ApiResult<void>> {
    return this.api.delete(`/api/items/${encodeURIComponent(id)}`);
  }
}
