"""
base.py

Base repository with common CRUD operations.

Provides a generic interface for database operations.
All specific repositories inherit from this.
"""

from typing import Any, Generic, Optional, TypeVar, Sequence

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models.base import BaseModel

ModelT = TypeVar('ModelT', bound=BaseModel)


class BaseRepository(Generic[ModelT]):
    """
    Generic repository for CRUD operations.

    Subclasses should set the `model` class attribute.
    """

    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, id: Any) -> Optional[ModelT]:
        """Get a model by its primary key."""
        return await self.session.get(self.model, id)

    async def get_all(self, limit: int = 100, offset: int = 0) -> Sequence[ModelT]:
        """Get all models with pagination."""
        stmt = select(self.model).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count(self) -> int:
        """Count all models."""
        from sqlalchemy import func as sql_func
        stmt = select(sql_func.count()).select_from(self.model)
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def create(self, **kwargs: Any) -> ModelT:
        """Create a new model instance."""
        instance = self.model(**kwargs)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def update(self, id: Any, **kwargs: Any) -> Optional[ModelT]:
        """Update a model by its primary key."""
        stmt = update(self.model).where(self.model.id == id).values(**kwargs)
        await self.session.execute(stmt)
        await self.session.commit()
        return await self.get_by_id(id)

    async def delete(self, id: Any) -> bool:
        """Delete a model by its primary key."""
        stmt = delete(self.model).where(self.model.id == id)
        result = await self.session.execute(stmt)
        return result.rowcount > 0
