from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.db import get_async_db
from app.repositories.ai_report import AIReportRepository
from app.repositories.audit_log import AuditLogRepository
from app.repositories.auth_token import RefreshTokenFamilyRepository, RefreshTokenRepository
from app.repositories.customer import CustomerRepository
from app.repositories.feature_evidence import FeatureEvidenceRepository
from app.repositories.feature_job import FeatureJobRepository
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


def get_merchant_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> MerchantRepository:
    return MerchantRepository(session)


def get_customer_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> CustomerRepository:
    return CustomerRepository(session)


def get_product_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> ProductRepository:
    return ProductRepository(session)


def get_order_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> OrderRepository:
    return OrderRepository(session)


def get_transaction_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> TransactionRepository:
    return TransactionRepository(session)


def get_refund_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> RefundRepository:
    return RefundRepository(session)


def get_review_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> ReviewRepository:
    return ReviewRepository(session)


def get_merchant_feature_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> MerchantFeatureRepository:
    return MerchantFeatureRepository(session)


def get_merchant_genome_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> MerchantGenomeRepository:
    return MerchantGenomeRepository(session)


def get_merchant_embedding_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> MerchantEmbeddingRepository:
    return MerchantEmbeddingRepository(session)


def get_simulation_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> SimulationRepository:
    return SimulationRepository(session)


def get_ai_report_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> AIReportRepository:
    return AIReportRepository(session)


def get_user_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> UserRepository:
    return UserRepository(session)


def get_workspace_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> WorkspaceRepository:
    return WorkspaceRepository(session)


def get_workspace_membership_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> WorkspaceMembershipRepository:
    return WorkspaceMembershipRepository(session)


def get_refresh_token_family_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> RefreshTokenFamilyRepository:
    return RefreshTokenFamilyRepository(session)


def get_refresh_token_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> RefreshTokenRepository:
    return RefreshTokenRepository(session)


def get_password_reset_token_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> PasswordResetTokenRepository:
    return PasswordResetTokenRepository(session)


def get_audit_log_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> AuditLogRepository:
    return AuditLogRepository(session)


def get_feature_evidence_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> FeatureEvidenceRepository:
    return FeatureEvidenceRepository(session)


def get_feature_job_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> FeatureJobRepository:
    return FeatureJobRepository(session)


# Added for ingestion
from app.repositories.data_source import DataSourceRepository
from app.repositories.ingestion_job import IngestionJobRepository
from app.repositories.ingestion_error import IngestionErrorRepository

def get_data_source_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> DataSourceRepository:
    return DataSourceRepository(session)


def get_ingestion_job_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> IngestionJobRepository:
    return IngestionJobRepository(session)


def get_ingestion_error_repository(
    session: Annotated[AsyncSession, Depends(get_async_db)],
) -> IngestionErrorRepository:
    return IngestionErrorRepository(session)
