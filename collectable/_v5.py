from dataclasses import dataclass
from builtins import map as _builtin_map

from typing import Any, Callable, Generic, Iterable, Iterator, Sequence, TypeVar, ParamSpec, overload


P = ParamSpec("P")
R = TypeVar("R")  # element type produced by the wrapped func
T = TypeVar("T")  # element type after map (= R when no map is given)
I = TypeVar("I", bound=Iterable)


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


@collect
def myfun() -> Iterable[int]:
    return range(5)


@collect(iter=set)
def myfun_set() -> Iterable[int]:
    return range(5)


@collect(map=str)
def myfun_mapped() -> Iterable[int]:
    return range(5)


@collect(iter=set, map=str)
def myfun_both() -> Iterable[int]:
    return range(5)


reveal_type(myfun())  # Sequence[int]
reveal_type(myfun.iter())  # Iterator[int]
reveal_type(myfun_set.iter())  # set[int]
reveal_type(myfun_mapped())  # Sequence[str]
reveal_type(myfun_mapped.iter())  # Iterator[str]
reveal_type(myfun_both.iter())  # set[str]
