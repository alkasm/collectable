# collectable

The `@collect` decorator flips the status quo on its head: make iterable functions eager by default, while still exposing the original iterable for lazy usage where desired.

```py
@collect
def numbers() -> Iterable[int]:
    yield from range(3)

reveal_type(numbers())  # list[int]
reveal_type(numbers.iter())  # Iterable[int]
```

Why? Eager functions are what users often want, and can make life simpler at the call-site. With that said, generator functions are often cleaner to author, and ultimately gives users more flexibility. The typical options then are:
1. don't give the users an iter version at all
2. write generators/iterators, and users then need to explicitly collect: `list(items())`
3. give users a fancy iterator type that has nice methods on it, e.g. `items().collect()`
4. write both versions as separate functions for users, e.g. `items()` and `iter_items()`

The `@collect` decorator is the last option, but automated. Option 3 is cool, but not eager by default, and that was a design constraint for me because I aimed to provide a lazy hook into a function that was already eager without making a breaking change.

> For typical usage, decorated functions return lists. For power users, `.iter` is always there when you want to be lazy.

## Example: API Pagination

Suppose you write a library function to fetch results from a paginated API:

```python
def fetch_pages() -> list[Result]:
    pages = []
    token = None
    while True:
        page = api_fetch(token)
        pages.extend(page.results)
        if page.next_page_token is None:
            break
        token = page.next_page_token
    return pages
```

But the number of pages increases over time. At some point, your users are annoyed that this function call takes so long when they only need the first five results. You're annoyed you didn't make this a generator in the first place. So, you refactor:

```python
def fetch_pages() -> Iterable[Result]:
    token = None
    while True:
        page = api_fetch(token)
        yield from page.results
        if page.next_page_token is None:
            break
        token = page.next_page_token
```

...but now this is a breaking API change. Ultimately, you end up with

```python
def iter_fetch_pages() -> Iterable[Result]:
    token = None
    while True:
        page = api_fetch(token)
        yield from page.results
        if page.next_page_token is None:
            break
        token = page.next_page_token

def fetch_pages() -> list[Result]:
    return list(iter_fetch_pages())
```

And now you repeat this for the other 10 paginated API calls in your library.

With `collectable`, you can maintain backwards compatibility while providing this new iterable interface:

```python
from collectable import collect

@collect
def fetch_pages() -> Iterable[Result]:
    token = None
    while True:
        page = api_fetch(token)
        yield from page.results
        if page.next_page_token is None:
            break
        token = page.next_page_token

# Eager collection by default
all_results = fetch_pages()

# Lazy iteration if preferred
for result in fetch_pages.iter():
    if check(result):
        break
```

## Features & Examples

- makes your initial function the `.iter()` method, allowing you to use arbitrary iterable types directly

### Custom iterators

Suppose you want `iter()` to return a `FluentIterator` from the [fluentiter](https://pypi.org/project/fluentiter/) library, which provides chainable iterator methods. Just return that from your function; the decorator preserves the initial function as the `.iter()` method.

```python
from fluentiter import FluentIterator, iterator

@collect
def numbers() -> FluentIterator:
    return iterator(["1", "2", "3", "4", "5", "6", "7"])

# Now, .iter() will return a FluentIterator
evens = numbers.iter().map(int).filter(lambda x: x % 2 == 0).to_list()  # [2, 4, 6]
```
