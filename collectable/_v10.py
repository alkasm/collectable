from __future__ import annotations
from dataclasses import dataclass

from typing import (
    Any,
    Callable,
    Concatenate,
    Generator,
    Generic,
    Iterable,
    Iterator,
    Self,
    TypeVar,
    ParamSpec,
    overload,
)


P = ParamSpec("P")
Q = ParamSpec("Q")  # P with leading self peeled
T = TypeVar("T")  # element type
F = TypeVar("F", bound=Iterable[Any])  # function's exact return type
C = TypeVar("C")  # collector output
S = TypeVar("S")  # owner class for descriptor binding


@dataclass
class Collectable(Generic[P, F, C]):
    """Callable + descriptor. `__call__` returns the collected form; `iter()` returns the function's declared shape."""

    _func: Callable[P, F]
    _into: Callable[[F], C]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> C:
        return self._into(self._func(*args, **kwargs))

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
        func: Callable[..., Iterable[Any]] = self._func

        def bound(*args: Any, **kwargs: Any) -> Any:
            return func(instance, *args, **kwargs)

        return Collectable(bound, self._into)


# F preserved via TypeVar(bound=Iterable[Any]) — works for any Iterable subtype.
# The trick to also extract T: `into` is typed `Callable[[F], C]` not `Callable[[Iterable[T]], C]`.
# When the user passes a polymorphic factory like `list`/`set`/`tuple` whose intrinsic
# signature is `Callable[[Iterable[T_inner]], <container>[T_inner]]`, pyright unifies
# F = function's return type and T_inner = F's element type, yielding precise C.
@overload
def collect(func: Callable[P, F]) -> Collectable[P, F, list[Any]]: ...
@overload
def collect() -> Callable[[Callable[P, F]], Collectable[P, F, list[Any]]]: ...
@overload
def collect(*, into: Callable[[F], C]) -> Callable[[Callable[P, F]], Collectable[P, F, C]]: ...
# type safety comes from the overloads
def collect(func: Any = None, *, into: Any = list) -> Any:
    if func is None:

        def decorator(f: Any) -> Any:
            return Collectable(f, into)

        return decorator
    return Collectable(func, into)


# ---- demo: arbitrary user-defined Iterable subtype ----
class QList(list[T]):
    """Stand-in for qwlist.QList — any user-defined Iterable subtype."""


@collect
def myfun_qlist() -> QList[int]:
    return QList(range(5))


@collect
def myfun_iterable() -> Iterable[int]:
    return range(5)


@collect
def myfun_generator() -> Generator[int, None, None]:
    for i in range(5):
        yield i


# Default __call__ loses T (limit of pyright's type system — see below).
reveal_type(myfun_qlist())            # list[Any]  ← T lost
reveal_type(myfun_iterable())         # list[Any]  ← T lost
reveal_type(myfun_generator())        # list[Any]  ← T lost
# .iter() preserves F exactly:
reveal_type(myfun_qlist.iter())       # QList[int]
reveal_type(myfun_iterable.iter())    # Iterable[int]
reveal_type(myfun_generator.iter())   # Generator[int, None, None]


# With explicit `into=`, pyright can extract T because `into` is a polymorphic factory
# and unifies F (function return) with its input slot.
@collect(into=list)
def myfun_qlist_explicit() -> QList[int]:
    return QList(range(5))


@collect(into=set)
def myfun_qlist_set() -> QList[int]:
    return QList(range(5))


@collect(into=tuple)
def myfun_qlist_tuple() -> QList[int]:
    return QList(range(5))


reveal_type(myfun_qlist_explicit())     # list[int]   ← T preserved
reveal_type(myfun_qlist_set())          # set[int]    ← T preserved
reveal_type(myfun_qlist_tuple())        # tuple[int, ...]
reveal_type(myfun_qlist_explicit.iter())  # QList[int]  ← F preserved
reveal_type(myfun_qlist_set.iter())       # QList[int]


# ---- methods ----
class AsciiLetters:
    @collect
    def letters(self, n: int) -> Generator[str, None, None]:
        for i in range(n):
            yield chr(65 + (i % 26))

    @collect(into=set)
    def unique_letters(self, n: int) -> QList[str]:
        return QList(chr(65 + (i % 26)) for i in range(n))


demo = AsciiLetters()
reveal_type(demo.letters.iter(3))         # Generator[str, None, None]
reveal_type(demo.unique_letters.iter(3))  # QList[str]
reveal_type(demo.unique_letters(3))       # set[str]
