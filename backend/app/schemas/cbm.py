from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import EmailStr, Field

from app.models.ai_report import ReportType
from app.models.merchant import BusinessSize
from app.models.order import OrderStatus
from app.models.review import ReviewSentiment
from app.models.transaction import PaymentMethod, PaymentStatus
from app.schemas.common import APIModel


class MerchantCreate(APIModel):
    business_name: str = Field(min_length=1, max_length=200)
    industry: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=2, max_length=2)
    currency: str = Field(min_length=3, max_length=3)
    business_size: BusinessSize


class MerchantUpdate(APIModel):
    business_name: str | None = Field(default=None, min_length=1, max_length=200)
    industry: str | None = Field(default=None, min_length=1, max_length=120)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    business_size: BusinessSize | None = None


class MerchantRead(MerchantCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class CustomerCreate(APIModel):
    merchant_id: UUID
    customer_code: str = Field(min_length=1, max_length=120)
    first_name: str | None = Field(default=None, max_length=120)
    last_name: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    signup_date: datetime | None = None


class CustomerUpdate(APIModel):
    first_name: str | None = Field(default=None, max_length=120)
    last_name: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    signup_date: datetime | None = None


class CustomerRead(CustomerCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class ProductCreate(APIModel):
    merchant_id: UUID
    sku: str = Field(min_length=1, max_length=120)
    product_name: str = Field(min_length=1, max_length=240)
    category: str | None = Field(default=None, max_length=160)
    price: Decimal = Field(ge=0)
    cost: Decimal | None = Field(default=None, ge=0)
    inventory_quantity: int = Field(default=0, ge=0)
    active: bool = True


class ProductUpdate(APIModel):
    product_name: str | None = Field(default=None, min_length=1, max_length=240)
    category: str | None = Field(default=None, max_length=160)
    price: Decimal | None = Field(default=None, ge=0)
    cost: Decimal | None = Field(default=None, ge=0)
    inventory_quantity: int | None = Field(default=None, ge=0)
    active: bool | None = None


class ProductRead(ProductCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class OrderCreate(APIModel):
    merchant_id: UUID
    customer_id: UUID
    order_date: datetime
    status: OrderStatus
    total_amount: Decimal = Field(ge=0)
    shipping_days: int | None = Field(default=None, ge=0)
    delivery_date: datetime | None = None


class OrderUpdate(APIModel):
    status: OrderStatus | None = None
    total_amount: Decimal | None = Field(default=None, ge=0)
    shipping_days: int | None = Field(default=None, ge=0)
    delivery_date: datetime | None = None


class OrderRead(OrderCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class TransactionCreate(APIModel):
    merchant_id: UUID
    order_id: UUID
    payment_method: PaymentMethod
    amount: Decimal = Field(ge=0)
    payment_status: PaymentStatus
    transaction_date: datetime


class TransactionUpdate(APIModel):
    payment_method: PaymentMethod | None = None
    amount: Decimal | None = Field(default=None, ge=0)
    payment_status: PaymentStatus | None = None
    transaction_date: datetime | None = None


class TransactionRead(TransactionCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class RefundCreate(APIModel):
    transaction_id: UUID
    refund_amount: Decimal = Field(gt=0)
    refund_reason: str | None = Field(default=None, max_length=500)
    refund_date: datetime


class RefundRead(RefundCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class ReviewCreate(APIModel):
    order_id: UUID
    customer_id: UUID
    rating: int = Field(ge=1, le=5)
    sentiment: ReviewSentiment | None = None
    review_text: str | None = None
    review_date: datetime


class ReviewRead(ReviewCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class MerchantFeatureCreate(APIModel):
    merchant_id: UUID
    feature_name: str = Field(min_length=1, max_length=160)
    feature_value: Decimal
    generated_at: datetime | None = None


class MerchantFeatureRead(MerchantFeatureCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class MerchantGenomeCreate(APIModel):
    merchant_id: UUID
    growth: Decimal = Field(ge=0, le=1)
    cash_flow: Decimal = Field(ge=0, le=1)
    customer: Decimal = Field(ge=0, le=1)
    operations: Decimal = Field(ge=0, le=1)
    risk: Decimal = Field(ge=0, le=1)
    adaptability: Decimal = Field(ge=0, le=1)
    fitness: Decimal = Field(ge=0, le=1)
    confidence: Decimal = Field(ge=0, le=1)
    genome_version: str = Field(min_length=1, max_length=40)
    generated_at: datetime | None = None


class MerchantGenomeRead(MerchantGenomeCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class MerchantEmbeddingCreate(APIModel):
    merchant_id: UUID
    embedding: list[float] = Field(min_length=512, max_length=512)
    generated_at: datetime | None = None


class MerchantEmbeddingRead(MerchantEmbeddingCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class SimulationCreate(APIModel):
    merchant_id: UUID
    scenario: dict[str, object]
    genome_before: dict[str, object]
    genome_after: dict[str, object]
    confidence: Decimal = Field(ge=0, le=1)


class SimulationUpdate(APIModel):
    genome_after: dict[str, object] | None = None
    confidence: Decimal | None = Field(default=None, ge=0, le=1)


class SimulationRead(SimulationCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime


class AIReportCreate(APIModel):
    merchant_id: UUID
    report_type: ReportType
    summary: str = Field(min_length=1)
    evidence: list[dict[str, object]]
    recommendations: list[dict[str, object]]


class AIReportRead(AIReportCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime
