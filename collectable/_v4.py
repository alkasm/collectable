from dataclasses import dataclass

from typing import Any, Callable, Generic, Iterable, Iterator, Sequence, TypeVar, ParamSpec, overload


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
def collect(func: Callable[P, Iterable[R]]) -> Collectable[P, R, Iterator[R]]: ...
@overload
def collect() -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, Iterator[R]]]: ...
@overload
def collect(*, iter: Callable[[Iterable[R]], I]) -> Callable[[Callable[P, Iterable[R]]], Collectable[P, R, I]]: ...
# type safety comes from the overloads
def collect(func: Any = None, *, iter: Any = iter) -> Any:
    if func is None:

        def decorator(f: Any) -> Any:
            return Collectable(f, iter)

        return decorator
    return Collectable(func, iter)


@collect
def myfun() -> Iterable[int]:
    return range(5)


@collect()
def myfun2() -> Iterable[int]:
    return range(5)


@collect(iter=set)
def myfun3() -> Iterable[int]:
    return range(5)


reveal_type(myfun())  # Sequence[int]
reveal_type(myfun.iter())  # Iterator[int]
reveal_type(myfun2.iter())  # Iterator[int]
reveal_type(myfun3.iter())  # set[int]
