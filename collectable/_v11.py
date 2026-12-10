from __future__ import annotations

from dataclasses import dataclass
from typing import (
    Any,
    Callable,
    Concatenate,
    Generic,
    Iterable,
    ParamSpec,
    Protocol,
    Self,
    TypeVar,
    overload,
)


P = ParamSpec("P")
Q = ParamSpec("Q")
T = TypeVar("T")
F = TypeVar("F", bound=Iterable[Any])
C = TypeVar("C")
S = TypeVar("S")
T_co = TypeVar("T_co", covariant=True)
F_co = TypeVar("F_co", bound=Iterable[Any], covariant=True)


class _IterableCallable(Protocol[P, T_co, F_co]):
    """Callable viewed as both an exact return type and an iterable of its item type."""

    @overload
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Iterable[T_co]: ...
    @overload
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> F_co: ...  # type: ignore[overload-cannot-match]  # pyright: ignore[reportOverlappingOverload]


@dataclass
class Collectable(Generic[P, F, C]):
    _func: Callable[P, F]
    _into: Callable[[F], C]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> C:
        return self._into(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> F:
        return self._func(*args, **kwargs)

    @overload
    def __get__(self, instance: None, owner: Any = None) -> Self: ...
    @overload
    def __get__(
        self: Collectable[Concatenate[S, Q], F, C],
        instance: S,
        owner: Any = None,
    ) -> Collectable[Q, F, C]: ...
    def __get__(self, instance: Any, owner: Any = None) -> Any:
        if instance is None:
            return self
        func: Callable[..., F] = self._func

        def bound(*args: Any, **kwargs: Any) -> F:
            return func(instance, *args, **kwargs)

        return Collectable(bound, self._into)


@overload
def collect(func: _IterableCallable[P, T, F]) -> Collectable[P, F, list[T]]: ...
@overload
def collect() -> Callable[[_IterableCallable[P, T, F]], Collectable[P, F, list[T]]]: ...
@overload
def collect(*, into: Callable[[Iterable[T]], C]) -> Callable[[_IterableCallable[P, T, F]], Collectable[P, F, C]]: ...
@overload
def collect(*, into: Callable[[F], C]) -> Callable[[Callable[P, F]], Collectable[P, F, C]]: ...
def collect(func: Any = None, *, into: Any = list) -> Any:
    if func is None:

        def decorator(f: Any) -> Any:
            return Collectable(f, into)

        return decorator
    return Collectable(func, into)
