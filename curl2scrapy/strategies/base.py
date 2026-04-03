from __future__ import annotations

from abc import ABC, abstractmethod

from curl2scrapy.models import CurlObject, ExecutionContext, StrategyResult


class Strategy(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def can_run(self) -> bool: ...

    @abstractmethod
    def attempt(self, curl_obj: CurlObject, ctx: ExecutionContext) -> StrategyResult: ...
