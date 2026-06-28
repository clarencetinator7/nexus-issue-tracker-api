from typing import Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel

T = TypeVar("T")


class PageParams:
    def __init__(
        self,
        skip: int = Query(default=0, ge=0),
        limit: int = Query(default=20, ge=1, le=100),
        sort_by: str = Query(default="created_at"),
        sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    ) -> None:
        self.skip = skip
        self.limit = limit
        self.sort_by = sort_by
        self.sort_dir = sort_dir


class Page(BaseModel, Generic[T]):
    total: int
    skip: int
    limit: int
    items: list[T]
