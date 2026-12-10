from __future__ import annotations
from dataclasses import dataclass
from typing import (
    Any,
    Callable,
    Concatenate,
    Generic,
    Iterable,
    Self,
    TypeVar,
    ParamSpec,
    overload,
)


P = ParamSpec("P")
Q = ParamSpec("Q")  # P with leading self peeled
T = TypeVar("T")  # element type
C = TypeVar("C")  # into output
S = TypeVar("S")  # owner class for descriptor binding


@dataclass
class Collectable(Generic[P, T, C]):
    """Callable + descriptor. `__call__` returns the collected form; `iter()` is lazy."""

    _func: Callable[P, Iterable[T]]
    _into: Callable[[Iterable[T]], C]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> C:
        return self._into(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> Iterable[T]:
        return self._func(*args, **kwargs)

    @overload
    def __get__(self, instance: None, owner: Any = None) -> Self: ...
    @overload
    def __get__(
        self: Collectable[Concatenate[S, Q], T, C],
        instance: S,
        owner: Any = None,
    ) -> Collectable[Q, T, C]: ...
    def __get__(self, instance: Any, owner: Any = None) -> Any:
        if instance is None:
            return self
        func: Callable[..., Iterable[Any]] = self._func

        def bound(*args: Any, **kwargs: Any) -> Any:
            return func(instance, *args, **kwargs)

        return Collectable(bound, self._into)


@overload
def collect(func: Callable[P, Iterable[T]]) -> Collectable[P, T, list[T]]: ...
@overload
def collect() -> Callable[[Callable[P, Iterable[T]]], Collectable[P, T, list[T]]]: ...
@overload
def collect(*, into: Callable[[Iterable[T]], C]) -> Callable[[Callable[P, Iterable[T]]], Collectable[P, T, C]]: ...
# type safety comes from the overloads
def collect(func: Any = None, *, into: Any = list) -> Any:
    if func is None:

        def decorator(f: Any) -> Any:
            return Collectable(f, into)

        return decorator
    return Collectable(func, into)


# ---- free functions ----
@collect
def myfun() -> Iterable[int]:
    return range(5)


@collect(into=set)
def myfun_set() -> Iterable[int]:
    return range(5)


@collect(into=tuple)
def myfun_tuple() -> Iterable[int]:
    return range(5)


reveal_type(myfun())  # list[int]
reveal_type(myfun.iter())  # Iterable[int]
reveal_type(myfun_set())  # set[int]
reveal_type(myfun_tuple())  # tuple[int, ...]


# ---- methods (same decorator) ----
class AsciiLetters:
    @collect
    def letters(self, n: int) -> Iterable[str]:
        for i in range(n):
            yield chr(65 + (i % 26))


demo = AsciiLetters()
reveal_type(demo.letters(3))  # list[str]
reveal_type(demo.letters.iter(3))  # Iterable[str]


class Squares:
    @collect
    def squares(self, n: int) -> Iterable[int]:
        for i in range(n):
            yield i * i

    @collect(into=set)
    def odd(self, n: int) -> Iterable[int]:
        for i in range(n):
            if i % 2:
                yield i


sq = Squares()
reveal_type(sq.squares(4))  # list[int]
reveal_type(sq.odd(6))  # set[int]
reveal_type(sq.odd.iter(6))  # Iterable[int]
