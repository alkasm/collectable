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
R = TypeVar("R")  # element type produced by the wrapped func
T = TypeVar("T")  # element type after map (= R when no map is given)
I = TypeVar("I", bound=Iterable)
S = TypeVar("S")  # owner class type for methods


@dataclass
class Collectable(Generic[P, T, I]):
    _func: Callable[P, Iterable[Any]]
    _pipeline: Callable[[Iterable[Any]], I]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Sequence[T]:
        return list(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> I:
        return self._pipeline(self._func(*args, **kwargs))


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


class CollectableMethod(Generic[S, P, T, I]):
    """Descriptor variant of Collectable — binds `self` on attribute access."""

    def __init__(
        self,
        func: Callable[Concatenate[S, P], Iterable[Any]],
        pipeline: Callable[[Iterable[Any]], I],
    ) -> None:
        self._func = func
        self._pipeline = pipeline

    @overload
    def __get__(self, instance: None, owner: type[S] | None = None) -> Self: ...
    @overload
    def __get__(self, instance: S, owner: type[S] | None = None) -> Collectable[P, T, I]: ...
    def __get__(self, instance: Any, owner: Any = None) -> Any:
        if instance is None:
            return self
        func = self._func

        def bound(*args: Any, **kwargs: Any) -> Any:
            return func(instance, *args, **kwargs)

        return Collectable(bound, self._pipeline)


@overload
def collect_method(
    func: Callable[Concatenate[S, P], Iterable[R]],
) -> CollectableMethod[S, P, R, Iterator[R]]: ...
@overload
def collect_method() -> Callable[
    [Callable[Concatenate[S, P], Iterable[R]]], CollectableMethod[S, P, R, Iterator[R]]
]: ...
@overload
def collect_method(
    *, iter: Callable[[Iterable[R]], I]
) -> Callable[[Callable[Concatenate[S, P], Iterable[R]]], CollectableMethod[S, P, R, I]]: ...
@overload
def collect_method(
    *, map: Callable[[R], T]
) -> Callable[[Callable[Concatenate[S, P], Iterable[R]]], CollectableMethod[S, P, T, Iterator[T]]]: ...
@overload
def collect_method(
    *, iter: Callable[[Iterable[T]], I], map: Callable[[R], T]
) -> Callable[[Callable[Concatenate[S, P], Iterable[R]]], CollectableMethod[S, P, T, I]]: ...
# type safety comes from the overloads
def collect_method(func: Any = None, *, iter: Any = iter, map: Any = None) -> Any:
    def pipeline(it: Iterable[Any]) -> Any:
        if map is not None:
            it = _builtin_map(map, it)
        return iter(it)

    if func is None:

        def decorator(f: Any) -> Any:
            return CollectableMethod(f, pipeline)

        return decorator
    return CollectableMethod(func, pipeline)


# README example
class AsciiLetters:
    @collect_method(map=chr)
    def letters(self, n: int) -> Iterable[int]:
        for i in range(n):
            yield 65 + (i % 26)


demo = AsciiLetters()
reveal_type(demo.letters)  # Collectable[(n: int), str, Iterator[str]]
reveal_type(demo.letters(3))  # Sequence[str]
reveal_type(demo.letters.iter(3))  # Iterator[str]


# Also works with no parens and with iter=
class Squares:
    @collect_method
    def squares(self, n: int) -> Iterable[int]:
        for i in range(n):
            yield i * i

    @collect_method(iter=set)
    def odd(self, n: int) -> Iterable[int]:
        for i in range(n):
            if i % 2:
                yield i


sq = Squares()
reveal_type(sq.squares(4))  # Sequence[int]
reveal_type(sq.odd.iter(6))  # set[int]
