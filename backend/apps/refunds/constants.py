class RefundStatus:
    REQUESTED = "REQUESTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

    CHOICES = (
        (REQUESTED, "Requested"),
        (UNDER_REVIEW, "Under Review"),
        (APPROVED, "Approved"),
        (REJECTED, "Rejected"),
        (PROCESSING, "Processing"),
        (COMPLETED, "Completed"),
        (FAILED, "Failed"),
    )


class RefundReason:
    DEFECTIVE_ITEM = "DEFECTIVE_ITEM"
    WRONG_ITEM_SENT = "WRONG_ITEM_SENT"
    SIZE_FIT_ISSUE = "SIZE_FIT_ISSUE"
    CHANGED_MIND = "CHANGED_MIND"
    ITEM_NOT_RECEIVED = "ITEM_NOT_RECEIVED"
    OTHER = "OTHER"

    CHOICES = (
        (DEFECTIVE_ITEM, "Defective / Damaged Item"),
        (WRONG_ITEM_SENT, "Wrong Item Sent"),
        (SIZE_FIT_ISSUE, "Size / Fit Issue"),
        (CHANGED_MIND, "Changed Mind"),
        (ITEM_NOT_RECEIVED, "Item Not Received"),
        (OTHER, "Other (Described below)"),
    )


ALLOWED_REFUND_TRANSITIONS: dict[str, set[str]] = {
    RefundStatus.REQUESTED: {
        RefundStatus.UNDER_REVIEW,
        RefundStatus.APPROVED,
        RefundStatus.REJECTED,
    },
    RefundStatus.UNDER_REVIEW: {RefundStatus.APPROVED, RefundStatus.REJECTED},
    RefundStatus.APPROVED: {RefundStatus.PROCESSING, RefundStatus.COMPLETED, RefundStatus.FAILED},
    RefundStatus.PROCESSING: {RefundStatus.COMPLETED, RefundStatus.FAILED},
    RefundStatus.REJECTED: set(),  # Terminal
    RefundStatus.COMPLETED: set(),  # Terminal
    RefundStatus.FAILED: {RefundStatus.PROCESSING, RefundStatus.COMPLETED},
}

DEFAULT_REFUND_WINDOW_DAYS = 30
