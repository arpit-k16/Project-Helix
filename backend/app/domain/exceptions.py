from __future__ import annotations


class DomainException(Exception):
    code = "domain_error"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ValidationException(DomainException):
    code = "validation_error"


class ConflictException(DomainException):
    code = "conflict"


class MerchantNotFound(DomainException):
    code = "merchant_not_found"


class CustomerNotFound(DomainException):
    code = "customer_not_found"


class ProductNotFound(DomainException):
    code = "product_not_found"


class OrderNotFound(DomainException):
    code = "order_not_found"


class TransactionNotFound(DomainException):
    code = "transaction_not_found"


class RefundNotFound(DomainException):
    code = "refund_not_found"


class ReviewNotFound(DomainException):
    code = "review_not_found"


class GenomeNotFound(DomainException):
    code = "genome_not_found"


class SimulationNotFound(DomainException):
    code = "simulation_not_found"


class AIReportNotFound(DomainException):
    code = "ai_report_not_found"
