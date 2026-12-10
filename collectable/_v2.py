from dataclasses import dataclass

from typing import Callable, Generic, Iterable, Iterator, Sequence, TypeVar, ParamSpec


P = ParamSpec("P")
R = TypeVar("R")


@dataclass
class Collectable(Generic[P, R]):
    _func: Callable[P, Iterable[R]]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Sequence[R]:
        return list(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> Iterator[R]:
        return iter(self._func(*args, **kwargs))


def collect(func: Callable[P, Iterable[R]]) -> Collectable[P, R]:
    return Collectable(func)


@collect
def myfun() -> Iterable[int]:
    return range(5)


reveal_type(myfun())
reveal_type(myfun.iter())
