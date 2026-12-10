from __future__ import annotations

from fluentiter import FluentIterator, iterator
from typing import TYPE_CHECKING, Any, Generator, Iterable

from collectable._v11 import collect


@collect
def numbers() -> Iterable[int]:
    yield from range(3)

reveal_type(numbers())  # list[int]
reveal_type(numbers.iter())  # Iterable[int]


@collect
def exact_generator() -> Generator[int, None, None]:
    yield from range(3)


@collect
def fluent_numbers() -> FluentIterator[int]:
    return iterator(range(3))


def total(values: FluentIterator[int]) -> int:
    return sum(values)


@collect(into=total)
def total_fluent_numbers() -> FluentIterator[int]:
    return iterator(range(3))


def describe(values: Iterable[Any]) -> str:
    return ", ".join(str(value) for value in values)


@collect(into=describe)
def described_fluent_numbers() -> FluentIterator[int]:
    return iterator(range(3))


class AsciiLetters:
    @collect
    def letters(self, n: int) -> Generator[str, None, None]:
        for i in range(n):
            yield chr(65 + (i % 26))

    @collect(into=describe)
    def described_indexes(self, n: int) -> FluentIterator[int]:
        return iterator(range(n))


if TYPE_CHECKING:
    reveal_type(numbers())  # list[int]
    reveal_type(numbers.iter())  # Iterable[int]
    reveal_type(exact_generator())  # list[int]
    reveal_type(exact_generator.iter())  # Generator[int, None, None]
    reveal_type(fluent_numbers())  # list[int]
    reveal_type(fluent_numbers.iter())  # FluentIterator[int]
    reveal_type(total_fluent_numbers())  # int
    reveal_type(total_fluent_numbers.iter())  # FluentIterator[int]
    reveal_type(described_fluent_numbers())  # str
    reveal_type(described_fluent_numbers.iter())  # FluentIterator[int]

    demo = AsciiLetters()
    reveal_type(demo.letters(3))  # list[str]
    reveal_type(demo.letters.iter(3))  # Generator[str, None, None]
    reveal_type(demo.described_indexes(3))  # str
    reveal_type(demo.described_indexes.iter(3))  # FluentIterator[int]


if __name__ == "__main__":
    demo = AsciiLetters()

    print(numbers())
    print(list(numbers.iter()))
    print(fluent_numbers())
    print(fluent_numbers.iter().filter(lambda value: value % 2 == 0).map(str).to_list())
    print(total_fluent_numbers())
    print(described_fluent_numbers())
    print(demo.letters(3))
    print(demo.described_indexes(3))
