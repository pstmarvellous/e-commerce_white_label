# Catalog API Specification

All endpoints are prefixed with `/api/v1/catalog/`.

---

## 1. Public Storefront Endpoints

### 1.1 Categories Tree / List
- **Method:** `GET`
- **Path:** `/api/v1/catalog/categories/`
- **Query Parameters:**
  - `tree` (`boolean`, optional, default: `true`): If `true`, returns top-level categories with `children` prefetched; if `false`, returns flat listing of active categories.
- **Access:** Public / Anonymous

#### Response (`200 OK`)
```json
{
  "success": true,
  "data": [
    {
      "id": "27db3ecc-a284-4c92-8266-424afae6e10a",
      "name": "Men",
      "slug": "men",
      "description": "Men's fashion and apparel",
      "image": null,
      "parent_category": null,
      "parent_category_name": null,
      "is_active": true,
      "children": [
        {
          "id": "9a1e8c71-3329-4d62-95f7-6b45155f9a21",
          "name": "Shirts",
          "slug": "shirts",
          "description": "Casual and formal shirts",
          "image": null,
          "is_active": true
        }
      ],
      "created_at": "2026-08-20T19:00:00Z",
      "updated_at": "2026-08-20T19:00:00Z"
    }
  ]
}
```

---

### 1.2 Category Detail
- **Method:** `GET`
- **Path:** `/api/v1/catalog/categories/{slug_or_id}/`
- **Access:** Public / Anonymous

---

### 1.3 List Products (Storefront)
- **Method:** `GET`
- **Path:** `/api/v1/catalog/products/`
- **Query Parameters:**
  - `category` (`string`, optional): Category UUID or slug.
  - `brand` (`string`, optional): Exact brand filter.
  - `min_price` (`decimal`, optional): Minimum base price.
  - `max_price` (`decimal`, optional): Maximum base price.
  - `is_featured` (`boolean`, optional): Filter featured products.
  - `search` (`string`, optional): Keyword search matching name, description, brand, SKU.
  - `sort_by` (`string`, optional): `price_asc`, `price_desc`, `newest`, `oldest`, `name_asc`, `name_desc`.
  - `attribute_value_ids` (`uuid[]`, optional): Filter by selected variant attribute value IDs.
  - `page` (`integer`, optional, default: `1`).
  - `page_size` (`integer`, optional, default: `20`, max: `100`).
- **Access:** Public / Anonymous

#### Response (`200 OK`)
```json
{
  "success": true,
  "message": "Data retrieved successfully",
  "data": {
    "count": 1,
    "total_pages": 1,
    "current_page": 1,
    "next": null,
    "previous": null,
    "results": [
      {
        "id": "3c71a399-52e1-4c12-9c92-38d5e167e411",
        "name": "Heavyweight Crewneck Sweatshirt",
        "slug": "heavyweight-crewneck-sweatshirt",
        "sku": "CRW-100",
        "short_description": "100% organic cotton luxury sweatshirt.",
        "base_price": "65.00",
        "sale_price": null,
        "effective_price": "65.00",
        "currency": "USD",
        "brand": "ForgeApparel",
        "category_name": "Shirts",
        "category_slug": "shirts",
        "status": "ACTIVE",
        "is_featured": true,
        "primary_image": "http://localhost:8000/media/products/sweatshirt.jpg",
        "has_variants": true,
        "created_at": "2026-08-20T19:00:00Z"
      }
    ]
  }
}
```

---

### 1.4 Featured Products
- **Method:** `GET`
- **Path:** `/api/v1/catalog/products/featured/`
- **Access:** Public / Anonymous

---

### 1.5 Product Detail (Storefront)
- **Method:** `GET`
- **Path:** `/api/v1/catalog/products/{slug_or_id}/`
- **Access:** Public / Anonymous

#### Response (`200 OK`)
```json
{
  "success": true,
  "data": {
    "id": "3c71a399-52e1-4c12-9c92-38d5e167e411",
    "name": "Heavyweight Crewneck Sweatshirt",
    "slug": "heavyweight-crewneck-sweatshirt",
    "sku": "CRW-100",
    "description": "Full specifications...",
    "short_description": "100% organic cotton luxury sweatshirt.",
    "base_price": "65.00",
    "sale_price": null,
    "effective_price": "65.00",
    "currency": "USD",
    "brand": "ForgeApparel",
    "category": {
      "id": "9a1e8c71-3329-4d62-95f7-6b45155f9a21",
      "name": "Shirts",
      "slug": "shirts"
    },
    "status": "ACTIVE",
    "is_featured": true,
    "images": [
      {
        "id": "5f9b418a-9aa2-4c6e-82ff-89d8916d1f01",
        "image": "/media/products/sweatshirt_front.jpg",
        "alt_text": "Front view",
        "position": 0,
        "is_primary": true
      }
    ],
    "variants": [
      {
        "id": "1198fbb1-419b-4654-a957-2eec30ba5234",
        "sku": "CRW-100-BLK-M",
        "name": "Black / M",
        "base_price": null,
        "sale_price": null,
        "effective_price": "65.00",
        "is_active": true,
        "position": 0,
        "attributes": [
          {
            "attribute_id": "8481283d-368d-4be0-8022-d0ef148f9f01",
            "attribute_name": "Color",
            "attribute_code": "color",
            "value_id": "416828a2-2780-482a-89a1-0aa5775f0a31",
            "value": "Black",
            "display_value": "#000000"
          },
          {
            "attribute_id": "7611823f-9172-4632-9c12-ea88914b1022",
            "attribute_name": "Size",
            "attribute_code": "size",
            "value_id": "551901a1-8971-4712-9c32-1bba89190123",
            "value": "M",
            "display_value": "Medium"
          }
        ]
      }
    ],
    "created_at": "2026-08-20T19:00:00Z",
    "updated_at": "2026-08-20T19:00:00Z"
  }
}
```

---

## 2. Admin Backoffice Endpoints

**Authorization:** Requires `Authorization: Bearer <token>` and `products.*` permissions (`StoreAdmin`, `SuperAdmin`, or `Manager`).

### 2.1 Category Management
- `GET /api/v1/catalog/admin/categories/` - List all categories (active & inactive).
- `POST /api/v1/catalog/admin/categories/` - Create a new category (`multipart/form-data` or `json`).
- `GET /api/v1/catalog/admin/categories/{slug_or_id}/` - Retrieve category.
- `PATCH /api/v1/catalog/admin/categories/{slug_or_id}/` - Update category.
- `DELETE /api/v1/catalog/admin/categories/{slug_or_id}/` - Delete category.

### 2.2 Attribute Management
- `GET /api/v1/catalog/admin/attributes/` - List attributes with nested values.
- `POST /api/v1/catalog/admin/attributes/` - Create generic attribute (e.g. `Size`, `Storage`).
- `GET /api/v1/catalog/admin/attributes/{code_or_id}/` - Retrieve attribute.
- `PATCH /api/v1/catalog/admin/attributes/{code_or_id}/` - Update attribute.
- `DELETE /api/v1/catalog/admin/attributes/{code_or_id}/` - Delete attribute.
- `POST /api/v1/catalog/admin/attributes/{code_or_id}/values/` - Add value to attribute (e.g. `256GB`, `Large`).

### 2.3 Product Management
- `GET /api/v1/catalog/admin/products/` - List all products including drafts and archives.
- `POST /api/v1/catalog/admin/products/` - Create new product.
- `GET /api/v1/catalog/admin/products/{id}/` - Retrieve product admin details.
- `PATCH /api/v1/catalog/admin/products/{id}/` - Update product details.
- `DELETE /api/v1/catalog/admin/products/{id}/?hard=false` - Soft archive or permanently delete.

### 2.4 Image Management
- `POST /api/v1/catalog/admin/products/{id}/images/` - Upload image (`multipart/form-data`).
- `DELETE /api/v1/catalog/admin/products/{id}/images/{image_id}/` - Remove image.

### 2.5 Variant Management
- `GET /api/v1/catalog/admin/products/{id}/variants/` - List variants for product.
- `POST /api/v1/catalog/admin/products/{id}/variants/` - Create variant with `sku` and `attribute_value_ids`.
- `GET /api/v1/catalog/admin/products/{id}/variants/{variant_id}/` - Variant detail.
- `PATCH /api/v1/catalog/admin/products/{id}/variants/{variant_id}/` - Update variant SKU, prices, or attributes.
- `DELETE /api/v1/catalog/admin/products/{id}/variants/{variant_id}/` - Delete variant.
