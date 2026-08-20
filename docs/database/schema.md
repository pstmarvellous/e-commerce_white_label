# CommerceForge Database Schema Reference

## Catalog Domain Schema

### 1. `catalog_category`
Represents hierarchical product categories.

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default: `uuid.uuid4` | Unique category identifier |
| `name` | `VARCHAR(255)` | Not Null | Display name (e.g. "Men", "Smartphones") |
| `slug` | `VARCHAR(255)` | Unique, Indexed, Not Null | URL slug (e.g. "mens-fashion") |
| `description` | `TEXT` | Nullable / Blank | Category overview description |
| `image` | `VARCHAR(100)` | Nullable | Uploaded category banner / thumbnail image |
| `parent_category_id` | `UUID` | FK (`catalog_category.id`), Nullable, `ON DELETE SET NULL` | Self-referential FK for nested subcategories |
| `is_active` | `BOOLEAN` | Default: `True`, Indexed | Visibility status |
| `created_at` | `TIMESTAMPTZ` | Auto Now Add, Indexed | Record creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Auto Now | Last update timestamp |

---

### 2. `catalog_product`
Represents the generic base product entity.

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default: `uuid.uuid4` | Unique product identifier |
| `name` | `VARCHAR(255)` | Not Null | Product title |
| `slug` | `VARCHAR(255)` | Unique, Indexed, Not Null | URL-safe slug |
| `sku` | `VARCHAR(100)` | Unique, Indexed, Not Null | Base product stock keeping unit |
| `description` | `TEXT` | Blank | Full rich description / specifications |
| `short_description` | `VARCHAR(500)` | Blank | Brief marketing summary |
| `base_price` | `NUMERIC(12, 2)` | Not Null | Default base price |
| `sale_price` | `NUMERIC(12, 2)` | Nullable / Blank | Promotional sale price override |
| `currency` | `VARCHAR(3)` | Default: `'USD'`, Not Null | ISO currency code |
| `brand` | `VARCHAR(150)` | Blank, Indexed | Manufacturer or brand name |
| `category_id` | `UUID` | FK (`catalog_category.id`), Nullable, `ON DELETE SET NULL` | Assigned category |
| `status` | `VARCHAR(20)` | Choices: `DRAFT`, `ACTIVE`, `INACTIVE`, `ARCHIVED`, Default: `DRAFT`, Indexed | Operational status |
| `is_featured` | `BOOLEAN` | Default: `False`, Indexed | Flag for homepage spotlight |
| `created_at` | `TIMESTAMPTZ` | Auto Now Add, Indexed | Record creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Auto Now | Last update timestamp |

---

### 3. `catalog_productimage`
Media assets attached to products.

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default: `uuid.uuid4` | Image ID |
| `product_id` | `UUID` | FK (`catalog_product.id`), Not Null, `ON DELETE CASCADE` | Associated product |
| `image` | `VARCHAR(100)` | Not Null | Image file path / URL |
| `alt_text` | `VARCHAR(255)` | Blank | Accessibility alt text |
| `position` | `INTEGER` | Default: `0`, Not Null | Sort order in image gallery |
| `is_primary` | `BOOLEAN` | Default: `False`, Not Null | Primary thumbnail indicator |
| `created_at` | `TIMESTAMPTZ` | Auto Now Add | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Auto Now | Update timestamp |

---

### 4. `catalog_productattribute`
Defines generic attribute dimensions (e.g. Size, Color, Storage, RAM, Processor).

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default: `uuid.uuid4` | Attribute ID |
| `name` | `VARCHAR(100)` | Not Null | Display name (e.g. "Storage", "Size") |
| `code` | `VARCHAR(100)` | Unique, Indexed, Not Null | Normalized code (e.g. "storage", "size") |
| `description` | `TEXT` | Blank | Attribute explanation |
| `created_at` | `TIMESTAMPTZ` | Auto Now Add | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Auto Now | Update timestamp |

---

### 5. `catalog_productattributevalue`
Concrete values assigned under an attribute dimension.

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default: `uuid.uuid4` | Value ID |
| `attribute_id` | `UUID` | FK (`catalog_productattribute.id`), Not Null, `ON DELETE CASCADE` | Parent attribute specification |
| `value` | `VARCHAR(100)` | Not Null | Value text (e.g. "256GB", "Large", "Red") |
| `display_value` | `VARCHAR(100)` | Blank | Optional display label or color hex (e.g. "#FF0000") |
| `position` | `INTEGER` | Default: `0`, Not Null | Display order |
| `created_at` | `TIMESTAMPTZ` | Auto Now Add | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Auto Now | Update timestamp |

> **Unique Constraint:** `(attribute_id, value)`

---

### 6. `catalog_productvariant`
Concrete purchasable SKUs with variant-specific attributes and prices.

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default: `uuid.uuid4` | Variant ID |
| `product_id` | `UUID` | FK (`catalog_product.id`), Not Null, `ON DELETE CASCADE` | Parent product |
| `sku` | `VARCHAR(100)` | Unique, Indexed, Not Null | Distinct SKU for this variant |
| `name` | `VARCHAR(255)` | Blank | Auto-generated or custom label (e.g. "Large / Black") |
| `base_price` | `NUMERIC(12, 2)` | Nullable | Optional variant price override |
| `sale_price` | `NUMERIC(12, 2)` | Nullable | Optional variant promotional sale price |
| `is_active` | `BOOLEAN` | Default: `True`, Indexed | Variant availability flag |
| `position` | `INTEGER` | Default: `0` | Sort order |
| `created_at` | `TIMESTAMPTZ` | Auto Now Add | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Auto Now | Update timestamp |

---

### 7. `catalog_variantattributevalue`
M2M join table linking a variant to its specific attribute values.

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | Primary Key, Default: `uuid.uuid4` | Record ID |
| `variant_id` | `UUID` | FK (`catalog_productvariant.id`), Not Null, `ON DELETE CASCADE` | Associated variant |
| `attribute_value_id` | `UUID` | FK (`catalog_productattributevalue.id`), Not Null, `ON DELETE CASCADE` | Associated attribute value |
| `created_at` | `TIMESTAMPTZ` | Auto Now Add | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Auto Now | Update timestamp |

> **Unique Constraint:** `(variant_id, attribute_value_id)`
