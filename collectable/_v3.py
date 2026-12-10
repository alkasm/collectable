from dataclasses import dataclass

from typing import Callable, Generic, Iterable, Iterator, Sequence, TypeVar, ParamSpec, overload


P = ParamSpec("P")
R = TypeVar("R")
I = TypeVar("I", bound=Iterable)  # I can be any iterable type


@dataclass
class Collectable(Generic[P, R, I]):
    _func: Callable[P, Iterable[R]]
    _iter_factory: Callable[[Iterable[R]], I]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Sequence[R]:
        return list(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> I:
        return self._iter_factory(self._func(*args, **kwargs))


@overload
def collect() -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, Iterator[R]]]: ...
@overload
def collect(iterator: Callable[[Iterable[R]], I]) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, I]]: ...
def collect(iterator: Callable[[Iterable[R]], I] = iter) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, I]]:
    def decorator(func: Callable[P, Iterable[R]]) -> Collectable[P, R, I]:
        return Collectable(func, iterator)

    return decorator


@collect()
def myfun() -> Iterable[int]:
    return range(5)


reveal_type(myfun())  # Sequence[Unknown]
reveal_type(myfun.iter())  # Iterator[Unknown]
