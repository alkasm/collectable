from collectable._v6 import collect, collect_method


def test_collect_list():
    @collect
    def f():
        yield 1
        yield 2

    assert f() == [1, 2]
    assert list(f.iter()) == [1, 2]
    it = iter(f.iter())
    assert next(it) == 1
    assert next(it) == 2


def test_collect_map():
    @collect(map=str)
    def f():
        yield 1
        yield 2

    assert f() == ["1", "2"]
    assert list(f.iter()) == ["1", "2"]


def test_collect_factory():
    @collect(iter=iter)
    def f():
        yield 1
        yield 2

    assert f() == [1, 2]
    it = f.iter()
    assert next(it) == 1
    assert next(it) == 2
