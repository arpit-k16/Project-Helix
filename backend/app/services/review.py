from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import CustomerNotFound, OrderNotFound, ReviewNotFound, ValidationException
from app.repositories.base import Pagination
from app.repositories.customer import CustomerRepository
from app.repositories.order import OrderRepository
from app.repositories.review import ReviewRepository
from app.schemas.cbm import ReviewCreate, ReviewRead
from app.services.base import ApplicationService, to_read_model


class ReviewService(ApplicationService):
    def __init__(
        self,
        reviews: ReviewRepository,
        orders: OrderRepository,
        customers: CustomerRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.reviews = reviews
        self.orders = orders
        self.customers = customers

    async def create_review(self, payload: ReviewCreate, *, workspace_id: UUID) -> ReviewRead:
        async def operation() -> ReviewRead:
            order = await self.orders.get_by_id_for_workspace(payload.order_id, workspace_id)
            if order is None:
                raise OrderNotFound("Order was not found")
            customer = await self.customers.get_by_id_for_workspace(payload.customer_id, workspace_id)
            if customer is None:
                raise CustomerNotFound("Customer was not found")
            if order.customer_id != payload.customer_id:
                raise ValidationException("Review customer must match the order customer")
            data = payload.model_dump()
            data["workspace_id"] = workspace_id
            entity = await self.reviews.create(data)
            return to_read_model(ReviewRead, entity)

        return await self._write(operation)

    async def get_review(self, review_id: UUID) -> ReviewRead:
        entity = await self.reviews.get_by_id(review_id)
        if entity is None:
            raise ReviewNotFound("Review was not found")
        return to_read_model(ReviewRead, entity)

    async def list_reviews(self, order_id: UUID, pagination: Pagination | None = None) -> list[ReviewRead]:
        entities = await self.reviews.list_by_order(order_id, pagination)
        return [to_read_model(ReviewRead, entity) for entity in entities]
