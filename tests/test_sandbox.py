from app.sandbox import SandboxRejected, accepts, run_arithmetic


def test_arithmetic_results():
    assert run_arithmetic("(2 + 2) * 3") == "12"
    assert run_arithmetic("1 / 2") == "0.5"
    assert run_arithmetic("1 / 0") == "error: division by zero"


def test_rejects_anything_that_is_not_arithmetic():
    for source in (
        "__import__('os')",
        "open('secret')",
        "2 ** 99",
        "x + 1",
        "'hi'",
        "2 + 2; 3",
        "",
    ):
        assert not accepts(source)
        try:
            run_arithmetic(source)
        except SandboxRejected:
            continue
        raise AssertionError(source)
