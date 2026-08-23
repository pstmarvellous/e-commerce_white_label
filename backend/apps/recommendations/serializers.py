from rest_framework import serializers

from apps.catalog.models import Product

from .constants import RecommendationContext


class ProductViewTrackSerializer(serializers.Serializer):
    product_id = serializers.UUIDField(required=True)
    session_id = serializers.CharField(required=False, allow_blank=True, default="")


class RecommendationProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    category_slug = serializers.CharField(source="category.slug", read_only=True, default=None)
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "base_price",
            "currency",
            "category_name",
            "category_slug",
            "primary_image",
        )

    def get_primary_image(self, obj: Product) -> str | None:
        images = list(obj.images.all())
        if not images:
            return None
        primary = next((img for img in images if img.is_primary), images[0])
        return (
            primary.url
            if hasattr(primary, "url")
            else str(primary.image.url if primary.image else None)
        )


class RecommendationSectionSerializer(serializers.Serializer):
    strategy = serializers.CharField()
    title = serializers.CharField()
    products = RecommendationProductSerializer(many=True)


class RecommendationContextQuerySerializer(serializers.Serializer):
    context = serializers.ChoiceField(
        choices=RecommendationContext.CHOICES, default=RecommendationContext.HOME_PAGE
    )
    product_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    session_id = serializers.CharField(required=False, allow_blank=True, default="")
    cart_product_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        default=list,
    )
    limit = serializers.IntegerField(required=False, default=10, min_value=1, max_value=50)
