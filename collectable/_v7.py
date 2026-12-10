from dataclasses import dataclass
from builtins import map as _builtin_map

from typing import (
    Any,
    Callable,
    Concatenate,
    Generic,
    Iterable,
    Iterator,
    Self,
    Sequence,
    TypeVar,
    ParamSpec,
    overload,
)


P = ParamSpec("P")
Q = ParamSpec("Q")  # P with the leading self param peeled off
R = TypeVar("R")
T = TypeVar("T")
I = TypeVar("I", bound=Iterable)
S = TypeVar("S")  # owner class type, inferred per-call by __get__


@dataclass
class Collectable(Generic[P, T, I]):
    """Callable AND descriptor — handles free functions and methods uniformly."""

    _func: Callable[P, Iterable[Any]]
    _pipeline: Callable[[Iterable[Any]], I]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Sequence[T]:
        return list(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> I:
        return self._pipeline(self._func(*args, **kwargs))

    @overload
    def __get__(self, instance: None, owner: Any = None) -> Self: ...
    @overload
    def __get__(
        self: "Collectable[Concatenate[S, Q], T, I]",
        instance: S,
        owner: Any = None,
    ) -> "Collectable[Q, T, I]": ...
    def __get__(self, instance: Any, owner: Any = None) -> Any:
        if instance is None:
            return self
        func: Callable[..., Iterable[Any]] = self._func

        def bound(*args: Any, **kwargs: Any) -> Any:
            return func(instance, *args, **kwargs)

        return Collectable(bound, self._pipeline)


@overload
def collect(func: Callable[P, Iterable[R]]) -> Collectable[P, R, Iterator[R]]: ...
@overload
def collect() -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, Iterator[R]]]: ...
@overload
def collect(*, iter: Callable[[Iterable[R]], I]) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, I]]: ...
@overload
def collect(*, map: Callable[[R], T]) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, T, Iterator[T]]]: ...
@overload
def collect(
    *, iter: Callable[[Iterable[T]], I], map: Callable[[R], T]
) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, T, I]]: ...
# type safety comes from the overloads
def collect(func: Any = None, *, iter: Any = iter, map: Any = None) -> Any:
    def pipeline(it: Iterable[Any]) -> Any:
        if map is not None:
            it = _builtin_map(map, it)
        return iter(it)

    if func is None:

        def decorator(f: Any) -> Any:
            return Collectable(f, pipeline)

        return decorator
    return Collectable(func, pipeline)


# ---- free functions ----
@collect
def myfun() -> Iterable[int]:
    return range(5)


@collect(iter=set)
def myfun_set() -> Iterable[int]:
    return range(5)


@collect(map=str)
def myfun_mapped() -> Iterable[int]:
    return range(5)


reveal_type(myfun())  # Sequence[int]
reveal_type(myfun.iter())  # Iterator[int]
reveal_type(myfun_set.iter())  # set[int]
reveal_type(myfun_mapped())  # Sequence[str]


# ---- methods (same decorator!) ----
class AsciiLetters:
    @collect(map=chr)
    def letters(self, n: int) -> Iterable[int]:
        for i in range(n):
            yield 65 + (i % 26)


demo = AsciiLetters()
reveal_type(demo.letters)  # Collectable[(n: int), str, Iterator[str]]
reveal_type(demo.letters(3))  # Sequence[str]
reveal_type(demo.letters.iter(3))  # Iterator[str]


class Squares:
    @collect
    def squares(self, n: int) -> Iterable[int]:
        for i in range(n):
            yield i * i

    @collect(iter=set)
    def odd(self, n: int) -> Iterable[int]:
        for i in range(n):
            if i % 2:
                yield i


sq = Squares()
reveal_type(sq.squares(4))  # Sequence[int]
reveal_type(sq.odd.iter(6))  # set[int]
