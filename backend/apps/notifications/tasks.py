import logging

from celery import shared_task

from .services import send_notification_delivery

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def dispatch_notification_delivery_task(self, delivery_id: str) -> bool:
    """
    Asynchronous Celery worker executing multi-channel notification dispatching with retries.
    """
    try:
        delivery = send_notification_delivery(delivery_id=delivery_id)
        if delivery.status == "FAILED" and delivery.retry_count < delivery.max_retries:
            logger.warning(
                f"Notification delivery {delivery_id} failed on attempt {delivery.retry_count}. Retrying..."
            )
            raise Exception(delivery.error_message or "Delivery provider returned failure.")
        return delivery.status == "SENT"
    except Exception as exc:
        logger.error(f"Error executing notification delivery task {delivery_id}: {exc}")
        if self.request.retries < self.max_retries:
            countdown = 60 * (2 ** self.request.retries)
            raise self.retry(exc=exc, countdown=countdown) from exc
        return False
