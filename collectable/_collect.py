from dataclasses import dataclass
from typing import (
    Any,
    Callable,
    Concatenate,
    Generic,
    Iterable,
    Sequence,
    TypeVar,
    ParamSpec,
    Protocol,
    cast,
    overload,
)


P = ParamSpec("P")
T = TypeVar("T")
R = TypeVar("R")
S = TypeVar("S", covariant=True)

IterableFactory = Callable[[Iterable[T]], Iterable[T]]
MapFunction = Callable[[T], S]


def identity(x: T) -> T:
    return x


class CollectorProtocol(Protocol[P, S]):
    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Sequence[S]: ...
    def iter(self, *args: P.args, **kwargs: P.kwargs) -> Iterable[S]: ...


@dataclass
class CollectorMethod(Generic[T, P, S]):
    _func: Callable[Concatenate[T, P], Iterable[Any]]
    _instance: T
    _iter_factory: Callable[[Iterable[S]], Iterable[S]]
    _map_func: MapFunction[Any, S]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Sequence[S]:
        return list(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> Iterable[S]:
        iterable = self._func(self._instance, *args, **kwargs)
        mapped_iterable = map(self._map_func, iterable)
        return self._iter_factory(mapped_iterable)


@dataclass
class Collector(Generic[P, S]):
    _func: Callable[P, Iterable[Any]]
    _iter_factory: Callable[[Iterable[S]], Iterable[S]]
    _map_func: MapFunction[Any, S]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Sequence[S]:
        return list(self.iter(*args, **kwargs))

    def iter(self, *args: P.args, **kwargs: P.kwargs) -> Iterable[S]:
        iterable = self._func(*args, **kwargs)
        mapped_iterable = map(self._map_func, iterable)
        return self._iter_factory(mapped_iterable)

    def __get__(self, instance: T | None, owner: type[T]) -> CollectorProtocol[P, S]:
        if instance is None:
            return self
        # This instance is retrieved from an instance, so bind it
        f = cast(Callable[Concatenate[T, P], Iterable[Any]], self._func)
        return CollectorMethod(f, instance, self._iter_factory, self._map_func)


@dataclass
class CollectorFactory:
    """Factory for creating custom collect decorators with specific iterator behaviors."""

    _iter_factory: IterableFactory[Any]

    def _collect_simple(self, func: Callable[P, Iterable[R]]) -> Collector[P, R]:
        """Create a collector without map transformation."""
        return Collector(func, self._iter_factory, identity)

    def _collect_with_map_func(
        self, map_func: MapFunction[R, S]
    ) -> Callable[[Callable[P, Iterable[R]]], Collector[P, S]]:
        """Create a collector with map transformation."""

        def decorator(func: Callable[P, Iterable[R]]) -> Collector[P, S]:
            return Collector(func, self._iter_factory, map_func)

        return decorator

    @overload
    def collect(self, func: Callable[P, Iterable[R]]) -> Collector[P, R]: ...
    @overload
    def collect(self, *, map: MapFunction[R, S]) -> Callable[[Callable[P, Iterable[R]]], Collector[P, S]]: ...
    def collect(self, func=None, *, map=None):
        """Create a collector for standalone functions with optional map."""
        if func is None:
            # Called with keyword arguments: @collect(map=...)
            if map is not None:
                return self._collect_with_map_func(map)

            # Called as @collect()
            def decorator(f):
                return self._collect_simple(f)

            return decorator
        # Called without parentheses: @collect
        return self._collect_simple(func)

    def _collect_method_simple(self, func: Callable[Concatenate[Any, P], Iterable[R]]) -> Collector[P, R]:
        """Create a collector for methods without map transformation."""
        return Collector(func, self._iter_factory, identity)  # type: ignore

    def _collect_method_with_map_func(
        self, map_func: MapFunction[R, S]
    ) -> Callable[[Callable[Concatenate[Any, P], Iterable[R]]], Collector[P, S]]:
        """Create a collector for methods with map transformation."""

        def decorator(func: Callable[Concatenate[Any, P], Iterable[R]]) -> Collector[P, S]:
            return Collector(func, self._iter_factory, map_func)  # type: ignore

        return decorator

    @overload
    def collect_method(self, func: Callable[Concatenate[Any, P], Iterable[R]]) -> Collector[P, R]: ...
    @overload
    def collect_method(
        self, *, map: MapFunction[R, S]
    ) -> Callable[[Callable[Concatenate[Any, P], Iterable[R]]], Collector[P, S]]: ...
    def collect_method(self, func=None, *, map=None):
        """Create a collector for methods with optional map."""
        if func is None:
            # Called with keyword arguments: @collect_method(map=...)
            if map is not None:
                return self._collect_method_with_map_func(map)

            # Called as @collect_method()
            def decorator(f):
                return self._collect_method_simple(f)

            return decorator
        # Called without parentheses: @collect_method
        return self._collect_method_simple(func)


_default_collector = CollectorFactory(iter)


@overload
def collect(func: Callable[P, Iterable[R]]) -> Collector[P, R]: ...
@overload
def collect(*, map: MapFunction[R, S]) -> Callable[[Callable[P, Iterable[R]]], Collector[P, S]]: ...
def collect(func=None, *, map=None):
    """Default collect decorator with optional map parameter."""
    return _default_collector.collect(func, map=map)  # type: ignore


@overload
def collect_method(func: Callable[Concatenate[Any, P], Iterable[R]]) -> Collector[P, R]: ...
@overload
def collect_method(
    *, map: MapFunction[R, S]
) -> Callable[[Callable[Concatenate[Any, P], Iterable[R]]], Collector[P, S]]: ...
def collect_method(func=None, *, map=None):
    """Default collect_method decorator with optional map parameter."""
    return _default_collector.collect_method(func, map=map)  # type: ignore
