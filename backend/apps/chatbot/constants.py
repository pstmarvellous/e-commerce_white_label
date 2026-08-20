class ChatRole:
    USER = "USER"
    ASSISTANT = "ASSISTANT"
    SYSTEM = "SYSTEM"
    TOOL = "TOOL"

    CHOICES = (
        (USER, "User"),
        (ASSISTANT, "Assistant"),
        (SYSTEM, "System"),
        (TOOL, "Tool"),
    )


class ChatSessionStatus:
    ACTIVE = "ACTIVE"
    HANDED_OFF_TO_HUMAN = "HANDED_OFF_TO_HUMAN"
    CLOSED = "CLOSED"

    CHOICES = (
        (ACTIVE, "Active"),
        (HANDED_OFF_TO_HUMAN, "Handed Off to Human Support"),
        (CLOSED, "Closed"),
    )


class TicketStatus:
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"

    CHOICES = (
        (OPEN, "Open"),
        (IN_PROGRESS, "In Progress"),
        (RESOLVED, "Resolved"),
        (CLOSED, "Closed"),
    )


class TicketPriority:
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"

    CHOICES = (
        (LOW, "Low"),
        (MEDIUM, "Medium"),
        (HIGH, "High"),
        (URGENT, "Urgent"),
    )
