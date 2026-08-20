# Catalog Domain Entities & Generic Modeling Guide

## 1. Overview

CommerceForge uses a **generic attribute and variant architecture** to ensure complete multi-vertical reusability. The system never hard-codes domain-specific columns (such as `size`, `color`, `storage`, or `ram`) onto the `Product` model.

The exact same model structures accommodate:
- Fashion and apparel boutiques
- Consumer electronics retailers
- Furniture and home goods
- Cosmetics and beauty
- General retail

---

## 2. Entity Model Relationship

```mermaid
erDiagram
    Category ||--o{ Category : "parent_category / children"
    Category ||--o{ Product : "contains"
    Product ||--o{ ProductImage : "has gallery"
    Product ||--o{ ProductVariant : "has variants"
    ProductAttribute ||--o{ ProductAttributeValue : "defines values"
    ProductVariant ||--o{ VariantAttributeValue : "has attributes"
    ProductAttributeValue ||--o{ VariantAttributeValue : "mapped to"
```

---

## 3. Concrete Industry Examples

### 3.1 Clothing Retailer Example

#### Generic Attribute Setup
- **Attribute 1:** `Size` (code: `size`)
  - Values: `S`, `M`, `L`, `XL`, `XXL`
- **Attribute 2:** `Color` (code: `color`)
  - Values:
    - `Black` (display: `#000000`)
    - `Navy Blue` (display: `#000080`)
    - `Heather Grey` (display: `#D3D3D3`)
- **Attribute 3:** `Material` (code: `material`)
  - Values: `100% Organic Cotton`, `Merino Wool`

#### Product Instance: "Heavyweight Crewneck Sweatshirt"
- `sku`: `CRW-100`
- `base_price`: `$65.00`
- `status`: `ACTIVE`

#### Variants & Combinations
| Variant SKU | Variant Name | Selected Attributes | Effective Price |
| :--- | :--- | :--- | :--- |
| `CRW-100-BLK-M` | Black / M | `Color: Black`, `Size: M`, `Material: 100% Organic Cotton` | `$65.00` |
| `CRW-100-BLK-L` | Black / L | `Color: Black`, `Size: L`, `Material: 100% Organic Cotton` | `$65.00` |
| `CRW-100-NVY-L` | Navy Blue / L | `Color: Navy Blue`, `Size: L`, `Material: 100% Organic Cotton` | `$65.00` |
| `CRW-100-GRY-XL` | Heather Grey / XL | `Color: Heather Grey`, `Size: XL`, `Material: 100% Organic Cotton` | `$65.00` |

---

### 3.2 Consumer Electronics Example

#### Generic Attribute Setup
- **Attribute 1:** `Storage` (code: `storage`)
  - Values: `128GB`, `256GB`, `512GB`, `1TB`
- **Attribute 2:** `RAM` (code: `ram`)
  - Values: `8GB`, `16GB`, `32GB`, `64GB`
- **Attribute 3:** `Color` (code: `color`)
  - Values: `Space Black` (`#1C1C1C`), `Silver` (`#C0C0C0`), `Midnight Blue` (`#191970`)
- **Attribute 4:** `Processor` (code: `processor`)
  - Values: `M3 Pro (12-Core CPU, 18-Core GPU)`, `M3 Max (16-Core CPU, 40-Core GPU)`

#### Product Instance: "Pro Laptop 16"
- `sku`: `LAP-16`
- `base_price`: `$2,499.00`
- `status`: `ACTIVE`

#### Variants & Combinations
| Variant SKU | Variant Name | Selected Attributes | Base Price Override | Effective Price |
| :--- | :--- | :--- | :--- | :--- |
| `LAP-16-M3P-18-512-SLV` | Silver / 18GB / 512GB / M3 Pro | `Storage: 512GB`, `RAM: 18GB`, `Color: Silver`, `Processor: M3 Pro` | `$2,499.00` | `$2,499.00` |
| `LAP-16-M3P-36-1TB-BLK` | Space Black / 36GB / 1TB / M3 Pro | `Storage: 1TB`, `RAM: 36GB`, `Color: Space Black`, `Processor: M3 Pro` | `$2,899.00` | `$2,899.00` |
| `LAP-16-M3M-64-2TB-BLK` | Space Black / 64GB / 2TB / M3 Max | `Storage: 2TB`, `RAM: 64GB`, `Color: Space Black`, `Processor: M3 Max` | `$3,999.00` | `$3,999.00` |

---

## 4. Invariant Rules & Business Constraints

1. **Unique Variant Combinations:** A product cannot contain two variants with the exact same set of attribute values. Attempting to create a duplicate raises `DuplicateVariantCombinationError`.
2. **Single Value Per Attribute in a Variant:** A single variant cannot map to multiple values of the same attribute (e.g. Size `L` and Size `M` simultaneously). Violations raise `DuplicateAttributeInVariantError`.
3. **Price Resolution Hierarchy:**
   - If `ProductVariant.sale_price` is specified -> use variant `sale_price`.
   - Else if `ProductVariant.base_price` is specified -> use variant `base_price`.
   - Else if `Product.sale_price` is specified -> use product `sale_price`.
   - Else -> use product `base_price`.
4. **Visibility Guarantees:** Storefront endpoints (`/api/v1/catalog/products/`, `/api/v1/catalog/categories/`) only return records where `status == ProductStatus.ACTIVE` and `is_active == True`.
