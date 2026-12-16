from enum import Enum
class AlertType(Enum):
    NONE = "none"
    THRESHOLD_REACHED = "threshold_reached"
    BUDGET_EXCEEDED = "budget_exceeded"
