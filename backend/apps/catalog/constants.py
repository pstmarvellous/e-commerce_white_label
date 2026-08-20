"""Constants for the generic product catalog domain."""


class ProductStatus:
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    ARCHIVED = "ARCHIVED"

    CHOICES = (
        (DRAFT, "Draft"),
        (ACTIVE, "Active"),
        (INACTIVE, "Inactive"),
        (ARCHIVED, "Archived"),
    )


class ProductSortOption:
    PRICE_ASC = "price_asc"
    PRICE_DESC = "price_desc"
    NEWEST = "newest"
    OLDEST = "oldest"
    NAME_ASC = "name_asc"
    NAME_DESC = "name_desc"

    CHOICES = (
        (PRICE_ASC, "Price: Low to High"),
        (PRICE_DESC, "Price: High to Low"),
        (NEWEST, "Newest Arrivals"),
        (OLDEST, "Oldest"),
        (NAME_ASC, "Name: A to Z"),
        (NAME_DESC, "Name: Z to A"),
    )
