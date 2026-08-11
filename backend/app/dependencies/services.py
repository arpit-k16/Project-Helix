from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.transactions import AsyncTransactionManager
from app.dependencies.db import get_async_db
from app.dependencies.repositories import (
    get_audit_log_repository,
    get_ai_report_repository,
    get_customer_repository,
    get_feature_evidence_repository,
    get_merchant_embedding_repository,
    get_merchant_feature_repository,
    get_merchant_genome_repository,
    get_merchant_repository,
    get_order_repository,
    get_password_reset_token_repository,
    get_product_repository,
    get_refund_repository,
    get_refresh_token_family_repository,
    get_refresh_token_repository,
    get_review_repository,
    get_simulation_repository,
    get_transaction_repository,
    get_user_repository,
    get_workspace_membership_repository,
    get_workspace_repository,
)
from app.repositories.audit_log import AuditLogRepository
from app.repositories.auth_token import RefreshTokenFamilyRepository, RefreshTokenRepository
from app.repositories.ai_report import AIReportRepository
from app.repositories.customer import CustomerRepository
from app.repositories.merchant import MerchantRepository
from app.repositories.merchant_embedding import MerchantEmbeddingRepository
from app.repositories.merchant_feature import MerchantFeatureRepository
from app.repositories.merchant_genome import MerchantGenomeRepository
from app.repositories.order import OrderRepository
from app.repositories.password_reset_token import PasswordResetTokenRepository
from app.repositories.product import ProductRepository
from app.repositories.refund import RefundRepository
from app.repositories.review import ReviewRepository
from app.repositories.simulation import SimulationRepository
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository
from app.repositories.workspace import WorkspaceRepository
from app.repositories.workspace_membership import WorkspaceMembershipRepository
from app.services.ai_report import AIReportService
from app.services.audit import AuditService
from app.services.auth import AuthService
from app.services.authorization import AuthorizationService
from app.services.customer import CustomerService
from app.services.genome import GenomeService
from app.services.merchant import MerchantService
from app.services.order import OrderService
from app.services.product import ProductService
from app.services.refund import RefundService
from app.services.review import ReviewService
from app.services.simulation import SimulationService
from app.services.transaction import TransactionService
from app.services.password_reset_delivery import PasswordResetDeliveryService


def get_transaction_manager(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> AsyncTransactionManager:
    return AsyncTransactionManager(session)


def get_merchant_service(
    merchants: Annotated[MerchantRepository, Depends(get_merchant_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> MerchantService:
    return MerchantService(merchants, transaction_manager)


def get_customer_service(
    customers: Annotated[CustomerRepository, Depends(get_customer_repository)],
    merchants: Annotated[MerchantRepository, Depends(get_merchant_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> CustomerService:
    return CustomerService(customers, merchants, transaction_manager)


def get_product_service(
    products: Annotated[ProductRepository, Depends(get_product_repository)],
    merchants: Annotated[MerchantRepository, Depends(get_merchant_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> ProductService:
    return ProductService(products, merchants, transaction_manager)


def get_order_service(
    orders: Annotated[OrderRepository, Depends(get_order_repository)],
    merchants: Annotated[MerchantRepository, Depends(get_merchant_repository)],
    customers: Annotated[CustomerRepository, Depends(get_customer_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> OrderService:
    return OrderService(orders, merchants, customers, transaction_manager)


def get_transaction_service(
    transactions: Annotated[TransactionRepository, Depends(get_transaction_repository)],
    merchants: Annotated[MerchantRepository, Depends(get_merchant_repository)],
    orders: Annotated[OrderRepository, Depends(get_order_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> TransactionService:
    return TransactionService(transactions, merchants, orders, transaction_manager)


def get_refund_service(
    refunds: Annotated[RefundRepository, Depends(get_refund_repository)],
    transactions: Annotated[TransactionRepository, Depends(get_transaction_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> RefundService:
    return RefundService(refunds, transactions, transaction_manager)


def get_review_service(
    reviews: Annotated[ReviewRepository, Depends(get_review_repository)],
    orders: Annotated[OrderRepository, Depends(get_order_repository)],
    customers: Annotated[CustomerRepository, Depends(get_customer_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> ReviewService:
    return ReviewService(reviews, orders, customers, transaction_manager)


def get_genome_service(
    genomes: Annotated[MerchantGenomeRepository, Depends(get_merchant_genome_repository)],
    features: Annotated[MerchantFeatureRepository, Depends(get_merchant_feature_repository)],
    embeddings: Annotated[MerchantEmbeddingRepository, Depends(get_merchant_embedding_repository)],
    merchants: Annotated[MerchantRepository, Depends(get_merchant_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> GenomeService:
    return GenomeService(genomes, features, embeddings, merchants, transaction_manager)


def get_simulation_service(
    simulations: Annotated[SimulationRepository, Depends(get_simulation_repository)],
    merchants: Annotated[MerchantRepository, Depends(get_merchant_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> SimulationService:
    return SimulationService(simulations, merchants, transaction_manager)


def get_ai_report_service(
    reports: Annotated[AIReportRepository, Depends(get_ai_report_repository)],
    merchants: Annotated[MerchantRepository, Depends(get_merchant_repository)],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> AIReportService:
    return AIReportService(reports, merchants, transaction_manager)


# Feature engine provider
from app.genome_engine.sql_data_provider import SQLDataProvider
from app.repositories.feature_evidence import FeatureEvidenceRepository
from app.services.feature_engine import FeatureEngine


def get_sql_data_provider(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> SQLDataProvider:
    return SQLDataProvider(session)


def get_feature_engine(
    provider: Annotated[SQLDataProvider, Depends(get_sql_data_provider)],
    evidence_repo: Annotated[FeatureEvidenceRepository, Depends(get_feature_evidence_repository)],
) -> FeatureEngine:
    return FeatureEngine(provider, evidence_repo)


def get_audit_service(
    audit_logs: Annotated[AuditLogRepository, Depends(get_audit_log_repository)],
) -> AuditService:
    return AuditService(audit_logs)
def get_password_reset_delivery_service() -> PasswordResetDeliveryService:
    return PasswordResetDeliveryService()


def get_auth_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    workspaces: Annotated[WorkspaceRepository, Depends(get_workspace_repository)],
    memberships: Annotated[WorkspaceMembershipRepository, Depends(get_workspace_membership_repository)],
    refresh_token_families: Annotated[
        RefreshTokenFamilyRepository,
        Depends(get_refresh_token_family_repository),
    ],
    refresh_tokens: Annotated[RefreshTokenRepository, Depends(get_refresh_token_repository)],
    password_reset_tokens: Annotated[
        PasswordResetTokenRepository,
        Depends(get_password_reset_token_repository),
    ],
    audit: Annotated[AuditService, Depends(get_audit_service)],
    reset_delivery: Annotated[
        PasswordResetDeliveryService,
        Depends(get_password_reset_delivery_service),
    ],
    transaction_manager: Annotated[AsyncTransactionManager, Depends(get_transaction_manager)],
) -> AuthService:
    return AuthService(
        users=users,
        workspaces=workspaces,
        memberships=memberships,
        refresh_token_families=refresh_token_families,
        refresh_tokens=refresh_tokens,
        password_reset_tokens=password_reset_tokens,
        audit=audit,
        reset_delivery=reset_delivery,
        transaction_manager=transaction_manager,
    )


def get_authorization_service(
    memberships: Annotated[WorkspaceMembershipRepository, Depends(get_workspace_membership_repository)],
) -> AuthorizationService:
    return AuthorizationService(memberships)


def get_storage_backend() -> object:
    # Local import to avoid top-level dependency
    from app.storage.local import LocalStorageBackend

    return LocalStorageBackend()


def get_ingestion_service(
    data_sources: Annotated[object, Depends(get_data_source_repository)],
    jobs: Annotated[object, Depends(get_ingestion_job_repository)],
    errors_repo: Annotated[object, Depends(get_ingestion_error_repository)],
    storage: Annotated[object, Depends(get_storage_backend)],
    transaction_manager: Annotated[object, Depends(get_transaction_manager)],
    customers: Annotated[object, Depends(get_customer_repository)],
    products: Annotated[object, Depends(get_product_repository)],
    orders: Annotated[object, Depends(get_order_repository)],
    transactions: Annotated[object, Depends(get_transaction_repository)],
    refunds: Annotated[object, Depends(get_refund_repository)],
    reviews: Annotated[object, Depends(get_review_repository)],
):
    # Local imports
    from app.services.ingestion import IngestionService
    from app.services.ingestion_orchestrator import IngestionOrchestrator

    ingest_service = IngestionService(storage=storage, data_sources=data_sources, jobs=jobs, transaction_manager=transaction_manager)
    orchestrator = IngestionOrchestrator(
        data_sources=data_sources,
        jobs=jobs,
        errors=errors_repo,
        customers=customers,
        products=products,
        orders=orders,
        transactions=transactions,
        refunds=refunds,
        reviews=reviews,
        storage=storage,
        transaction_manager=transaction_manager,
    )
    # attach orchestrator to service for convenience
    ingest_service.orchestrator = orchestrator
    return ingest_service


def get_ingestion_orchestrator(
    data_sources: Annotated[object, Depends(get_data_source_repository)],
    jobs: Annotated[object, Depends(get_ingestion_job_repository)],
    errors_repo: Annotated[object, Depends(get_ingestion_error_repository)],
    customers: Annotated[object, Depends(get_customer_repository)],
    products: Annotated[object, Depends(get_product_repository)],
    orders: Annotated[object, Depends(get_order_repository)],
    transactions: Annotated[object, Depends(get_transaction_repository)],
    refunds: Annotated[object, Depends(get_refund_repository)],
    reviews: Annotated[object, Depends(get_review_repository)],
    storage: Annotated[object, Depends(get_storage_backend)],
    transaction_manager: Annotated[object, Depends(get_transaction_manager)],
):
    from app.services.ingestion_orchestrator import IngestionOrchestrator

    return IngestionOrchestrator(
        data_sources=data_sources,
        jobs=jobs,
        errors=errors_repo,
        customers=customers,
        products=products,
        orders=orders,
        transactions=transactions,
        refunds=refunds,
        reviews=reviews,
        storage=storage,
        transaction_manager=transaction_manager,
    )
