# CommerceForge API Standards & Conventions (API.md)

All REST API endpoints in CommerceForge adhere to the following conventions.

---

## 1. Base URL & Versioning

All API endpoints are versioned with the prefix:
```text
/api/v1/
```

---

## 2. Standard Response Envelope

All API responses follow a uniform JSON structure.

### 2.1 Success Response (`HTTP 200 / 201`)

```json
{
  "success": true,
  "data": {
    "id": "e29c8e81-b552-4e89-8d76-d9229fa1a0b3",
    "name": "Classic Oxford Shirt",
    "slug": "classic-oxford-shirt",
    "base_price": "45.00",
    "currency": "USD"
  },
  "message": "Operation completed successfully"
}
```

### 2.2 Paginated Success Response (`HTTP 200`)

```json
{
  "success": true,
  "data": {
    "count": 120,
    "next": "http://localhost:8000/api/v1/products/?page=2",
    "previous": null,
    "results": [ ... ]
  },
  "message": "Products retrieved successfully"
}
```

### 2.3 Error Response (`HTTP 400 / 401 / 403 / 404 / 409 / 500`)

```json
{
  "success": false,
  "error": {
    "code": "OUT_OF_STOCK",
    "message": "The requested item is out of stock.",
    "details": {
      "variant_id": ["Insufficient inventory for variant SKU-BLU-L."]
    }
  }
}
```

---

## 3. Standard HTTP Status Codes

- `200 OK`: Successful retrieval or update.
- `201 Created`: Resource successfully created.
- `204 No Content`: Successful deletion or action with no response body.
- `400 Bad Request`: Validation error or invalid parameters.
- `401 Unauthorized`: Missing or invalid JWT credentials.
- `403 Forbidden`: Authenticated user lacks permission.
- `404 Not Found`: Resource does not exist.
- `409 Conflict`: Business invariant collision (e.g. out of stock or duplicate reference).
- `422 Unprocessable Entity`: Semantic or state machine validation failure.
- `500 Internal Server Error`: Unhandled server exception.
