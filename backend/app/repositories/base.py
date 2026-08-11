from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy import Select, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.models.base import BaseModel, SoftDeleteMixin

ModelT = TypeVar("ModelT", bound=BaseModel)
FilterValue = str | int | float | bool | UUID | datetime | None | Sequence[Any]


@dataclass(frozen=True, slots=True)
class Pagination:
    limit: int = 100
    offset: int = 0

    def __post_init__(self) -> None:
        if self.limit < 1 or self.limit > 500:
            raise ValueError("Pagination limit must be between 1 and 500")
        if self.offset < 0:
            raise ValueError("Pagination offset must be greater than or equal to 0")


@dataclass(frozen=True, slots=True)
class RepositoryPage(Generic[ModelT]):
    items: list[ModelT]
    total: int
    limit: int
    offset: int

    @property
    def has_next(self) -> bool:
        return self.offset + len(self.items) < self.total


class BaseRepository(Generic[ModelT]):
    default_options: tuple[Any, ...] = ()

    def __init__(self, session: AsyncSession, model: type[ModelT]) -> None:
        self.session = session
        self.model = model

    async def create(self, data: Mapping[str, Any] | ModelT) -> ModelT:
        entity = data if isinstance(data, self.model) else self.model(**dict(data))
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def get_by_id(
        self,
        entity_id: UUID,
        *,
        include_deleted: bool = False,
        options: Sequence[Any] | None = None,
    ) -> ModelT | None:
        statement = self._base_statement(include_deleted=include_deleted, options=options).where(
            self.model.id == entity_id  # type: ignore[attr-defined]
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_id_for_workspace(
        self,
        entity_id: UUID,
        workspace_id: UUID,
        *,
        include_deleted: bool = False,
        options: Sequence[Any] | None = None,
    ) -> ModelT | None:
        if not hasattr(self.model, "workspace_id"):
            raise ValueError(f"{self.model.__name__} is not workspace scoped")
        statement = (
            self._base_statement(include_deleted=include_deleted, options=options)
            .where(self.model.id == entity_id)  # type: ignore[attr-defined]
            .where(self.model.workspace_id == workspace_id)  # type: ignore[attr-defined]
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        *,
        pagination: Pagination | None = None,
        sort_by: str = "created_at",
        sort_desc: bool = True,
        include_deleted: bool = False,
        options: Sequence[Any] | None = None,
    ) -> list[ModelT]:
        page = pagination or Pagination()
        statement = self._with_sort(
            self._base_statement(include_deleted=include_deleted, options=options),
            sort_by,
            sort_desc,
        ).limit(page.limit).offset(page.offset)
        result = await self.session.execute(statement)
        return list(result.scalars().unique().all())

    async def update(self, entity_id: UUID, data: Mapping[str, Any]) -> ModelT | None:
        entity = await self.get_by_id(entity_id)
        if entity is None:
            return None
        for key, value in data.items():
            if key != "id" and hasattr(entity, key):
                setattr(entity, key, value)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def delete(self, entity_id: UUID) -> bool:
        entity = await self.get_by_id(entity_id, include_deleted=True)
        if entity is None:
            return False
        await self.session.delete(entity)
        await self.session.flush()
        return True

    async def soft_delete(self, entity_id: UUID) -> bool:
        entity = await self.get_by_id(entity_id)
        if entity is None or not isinstance(entity, SoftDeleteMixin):
            return False
        entity.deleted_at = datetime.now(UTC)
        await self.session.flush()
        return True

    async def exists(self, filters: Mapping[str, FilterValue]) -> bool:
        statement = select(self.model.id).select_from(self.model)  # type: ignore[attr-defined]
        statement = self._apply_soft_delete_filter(statement, include_deleted=False)
        statement = self._apply_filters(statement, filters).limit(1)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none() is not None

    async def count(
        self,
        filters: Mapping[str, FilterValue] | None = None,
        *,
        include_deleted: bool = False,
    ) -> int:
        statement = select(func.count()).select_from(self.model)
        statement = self._apply_soft_delete_filter(statement, include_deleted=include_deleted)
        if filters:
            statement = self._apply_filters(statement, filters)
        result = await self.session.execute(statement)
        return int(result.scalar_one())

    async def paginate(
        self,
        *,
        filters: Mapping[str, FilterValue] | None = None,
        pagination: Pagination | None = None,
        sort_by: str = "created_at",
        sort_desc: bool = True,
        include_deleted: bool = False,
        options: Sequence[Any] | None = None,
    ) -> RepositoryPage[ModelT]:
        page = pagination or Pagination()
        items = await self.filter(
            filters or {},
            pagination=page,
            sort_by=sort_by,
            sort_desc=sort_desc,
            include_deleted=include_deleted,
            options=options,
        )
        total = await self.count(filters, include_deleted=include_deleted)
        return RepositoryPage(items=items, total=total, limit=page.limit, offset=page.offset)

    async def filter(
        self,
        filters: Mapping[str, FilterValue],
        *,
        pagination: Pagination | None = None,
        sort_by: str = "created_at",
        sort_desc: bool = True,
        include_deleted: bool = False,
        options: Sequence[Any] | None = None,
    ) -> list[ModelT]:
        page = pagination or Pagination()
        statement = self._base_statement(include_deleted=include_deleted, options=options)
        statement = self._apply_filters(statement, filters)
        statement = self._with_sort(statement, sort_by, sort_desc).limit(page.limit).offset(page.offset)
        result = await self.session.execute(statement)
        return list(result.scalars().unique().all())

    async def filter_for_workspace(
        self,
        workspace_id: UUID,
        filters: Mapping[str, FilterValue] | None = None,
        *,
        pagination: Pagination | None = None,
        sort_by: str = "created_at",
        sort_desc: bool = True,
        include_deleted: bool = False,
        options: Sequence[Any] | None = None,
    ) -> list[ModelT]:
        if not hasattr(self.model, "workspace_id"):
            raise ValueError(f"{self.model.__name__} is not workspace scoped")
        merged_filters: dict[str, FilterValue] = dict(filters or {})
        merged_filters["workspace_id"] = workspace_id
        return await self.filter(
            merged_filters,
            pagination=pagination,
            sort_by=sort_by,
            sort_desc=sort_desc,
            include_deleted=include_deleted,
            options=options,
        )

    async def workspace_resource_exists(self, entity_id: UUID, workspace_id: UUID) -> bool:
        return await self.get_by_id_for_workspace(entity_id, workspace_id) is not None

    async def bulk_create(self, rows: Iterable[Mapping[str, Any] | ModelT]) -> list[ModelT]:
        entities = [row if isinstance(row, self.model) else self.model(**dict(row)) for row in rows]
        self.session.add_all(entities)
        await self.session.flush()
        for entity in entities:
            await self.session.refresh(entity)
        return entities

    async def bulk_update(self, rows: Iterable[tuple[UUID, Mapping[str, Any]]]) -> list[ModelT]:
        updated: list[ModelT] = []
        for entity_id, data in rows:
            entity = await self.update(entity_id, data)
            if entity is not None:
                updated.append(entity)
        return updated

    async def bulk_delete(self, entity_ids: Iterable[UUID]) -> int:
        ids = list(entity_ids)
        if not ids:
            return 0
        statement = delete(self.model).where(self.model.id.in_(ids))  # type: ignore[attr-defined]
        result = await self.session.execute(statement)
        await self.session.flush()
        return int(result.rowcount or 0)

    def _base_statement(
        self,
        *,
        include_deleted: bool,
        options: Sequence[Any] | None = None,
    ) -> Select[tuple[ModelT]]:
        statement = select(self.model)
        for option in options or self.default_options:
            statement = statement.options(option)
        return self._apply_soft_delete_filter(statement, include_deleted=include_deleted)

    def _apply_soft_delete_filter(
        self,
        statement: Select[Any],
        *,
        include_deleted: bool,
    ) -> Select[Any]:
        if include_deleted or not issubclass(self.model, SoftDeleteMixin):
            return statement
        return statement.where(self.model.deleted_at.is_(None))  # type: ignore[attr-defined]

    def _apply_filters(
        self,
        statement: Select[Any],
        filters: Mapping[str, FilterValue],
    ) -> Select[Any]:
        for key, value in filters.items():
            if not hasattr(self.model, key):
                raise ValueError(f"Unknown filter field: {key}")
            column = getattr(self.model, key)
            if isinstance(value, Sequence) and not isinstance(value, str | bytes):
                statement = statement.where(column.in_(value))
            elif value is None:
                statement = statement.where(column.is_(None))
            else:
                statement = statement.where(column == value)
        return statement

    def _with_sort(self, statement: Select[Any], sort_by: str, sort_desc: bool) -> Select[Any]:
        if not hasattr(self.model, sort_by):
            raise ValueError(f"Unknown sort field: {sort_by}")
        column = getattr(self.model, sort_by)
        return statement.order_by(column.desc() if sort_desc else column.asc())


class SyncBaseRepository(Generic[ModelT]):
    def __init__(self, db: Session, model: type[ModelT]) -> None:
        self.db = db
        self.model = model

    def get(self, entity_id: UUID) -> ModelT | None:
        statement = select(self.model).where(self.model.id == entity_id)  # type: ignore[attr-defined]
        if issubclass(self.model, SoftDeleteMixin):
            statement = statement.where(self.model.deleted_at.is_(None))  # type: ignore[attr-defined]
        return self.db.execute(statement).scalar_one_or_none()

    def add(self, entity: ModelT) -> ModelT:
        self.db.add(entity)
        return entity
