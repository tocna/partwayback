class CreditError(Exception):
    """Base class for credit errors."""


class InsufficientCredits(CreditError):
    def __init__(self, required: int, available: int):
        self.required = required
        self.available = available
        super().__init__(f"Need {required} credits but only {available} available.")


class TransactionNotFound(CreditError):
    """Raised when refunding a spend that does not exist."""
