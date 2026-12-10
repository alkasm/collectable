from dataclasses import dataclass
from builtins import map as _builtin_map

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
R = TypeVar("R")  # element type from func
T = TypeVar("T")  # post-map element type (= R if no map)
C = TypeVar("C")  # collector output (eager form)
S = TypeVar("S")  # owner class for descriptor binding


@dataclass
class Collectable(Generic[P, T, C]):
    """Callable + descriptor. `__call__` returns the collected form; `iter()` is lazy."""

    _func: Callable[P, Iterable[Any]]
    _process: Callable[[Iterable[Any]], Iterable[T]]
    _into: Callable[[Iterable[T]], C]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> C:
        return self._into(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> Iterable[T]:
        return self._process(self._func(*args, **kwargs))

    @overload
    def __get__(self, instance: None, owner: Any = None) -> Self: ...
    @overload
    def __get__(
        self: "Collectable[Concatenate[S, Q], T, C]",
        instance: S,
        owner: Any = None,
    ) -> "Collectable[Q, T, C]": ...
    def __get__(self, instance: Any, owner: Any = None) -> Any:
        if instance is None:
            return self
        func: Callable[..., Iterable[Any]] = self._func

        def bound(*args: Any, **kwargs: Any) -> Any:
            return func(instance, *args, **kwargs)

        return Collectable(bound, self._process, self._into)


@overload
def collect(func: Callable[P, Iterable[R]]) -> Collectable[P, R, list[R]]: ...
@overload
def collect() -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, list[R]]]: ...
@overload
def collect(*, into: Callable[[Iterable[R]], C]) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, C]]: ...
@overload
def collect(*, map: Callable[[R], T]) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, T, list[T]]]: ...
@overload
def collect(
    *, into: Callable[[Iterable[T]], C], map: Callable[[R], T]
) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, T, C]]: ...
# type safety comes from the overloads
def collect(func: Any = None, *, into: Any = list, map: Any = None) -> Any:
    def process(it: Iterable[Any]) -> Iterable[Any]:
        if map is not None:
            return _builtin_map(map, it)
        return it

    if func is None:

        def decorator(f: Any) -> Any:
            return Collectable(f, process, into)

        return decorator
    return Collectable(func, process, into)


@collect
def myfun() -> Iterable[int]:
    return range(5)


@collect(into=set)
def myfun_set() -> Iterable[int]:
    return range(5)


@collect(into=tuple)
def myfun_tuple() -> Iterable[int]:
    return range(5)


@collect(map=str)
def myfun_mapped() -> Iterable[int]:
    return range(5)


@collect(into=set, map=str)
def myfun_both() -> Iterable[int]:
    return range(5)


reveal_type(myfun())  # list[int]
reveal_type(myfun.iter())  # Iterable[int]
reveal_type(myfun_set())  # set[int]
reveal_type(myfun_tuple())  # tuple[int, ...]
reveal_type(myfun_mapped())  # list[str]
reveal_type(myfun_mapped.iter())  # Iterable[str]
reveal_type(myfun_both())  # set[str]


class AsciiLetters:
    @collect(map=chr)
    def letters(self, n: int) -> Iterable[int]:
        for i in range(n):
            yield 65 + (i % 26)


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

from collections.abc import Sequence


def as_sequence(it: Iterable[T]) -> Sequence[T]:
    return list(it)  # runtime is still a list


@collect(into=as_sequence)
def fetch() -> Iterable[int]:
    return [1, 2, 3]


reveal_type(fetch())  # Sequence[int]
