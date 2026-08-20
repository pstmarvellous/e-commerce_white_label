
from ..constants import NotificationChannel, NotificationProviderName
from .base import BaseNotificationProvider
from .email import EmailNotificationProvider
from .in_app import InAppNotificationProvider
from .whatsapp import WhatsAppCloudApiProvider

_CHANNEL_DEFAULT_PROVIDERS: dict[str, type[BaseNotificationProvider]] = {
    NotificationChannel.WHATSAPP: WhatsAppCloudApiProvider,
    NotificationChannel.EMAIL: EmailNotificationProvider,
    NotificationChannel.IN_APP: InAppNotificationProvider,
    NotificationChannel.SMS: WhatsAppCloudApiProvider,
}

_NAMED_PROVIDERS: dict[str, type[BaseNotificationProvider]] = {
    NotificationProviderName.WHATSAPP_CLOUD_API: WhatsAppCloudApiProvider,
    NotificationProviderName.EMAIL_DJANGO: EmailNotificationProvider,
    NotificationProviderName.IN_APP: InAppNotificationProvider,
}


def get_notification_provider(
    channel: str,
    provider_name: str | None = None,
) -> BaseNotificationProvider:
    """Resolve and instantiate the appropriate delivery provider for the given channel."""
    if provider_name and provider_name in _NAMED_PROVIDERS:
        return _NAMED_PROVIDERS[provider_name]()

    normalized_channel = channel.strip().upper()
    provider_cls = _CHANNEL_DEFAULT_PROVIDERS.get(normalized_channel, InAppNotificationProvider)
    return provider_cls()
