# Contributing

```sh
python -m pip install -r requirements-dev.txt -e .
python scripts/gen.py --check       # src/reatch/_generated matches the pinned API document (openapi/)
python scripts/unasync.py --check   # the sync code matches its derivation from the async source
ruff check . && ruff format --check .
mypy --strict src scripts conformance
pyright
pytest                              # tests/django runs when Django is installed
python -m build && python scripts/check_dist.py dist/*   # what the sdist and wheel ship
python scripts/check_readme.py      # the python examples of this README typecheck
python scripts/coverage.py          # every API operation has its method, and every method an operation
```

`python scripts/pin_openapi.py --from <api-v1.N tag>` pins a new API document; then `python scripts/gen.py` regenerates the types. The sync code (`src/reatch/_sync`, `tests/_sync`) is derived from the async source by `python scripts/unasync.py`; edit the `_async` files.

The conformance suite (`reatch-sdk-conformance`) drives `conformance/harness.py` through the scenarios that every re@ch SDK must pass, once per client. With both repositories side by side:

```sh
cd ../reatch-sdk-conformance && npm ci
REATCH_HARNESS_CLIENT=sync npx reatch-conformance run --harness "python ../reatch-python/conformance/harness.py"
REATCH_HARNESS_CLIENT=async npx reatch-conformance run --harness "python ../reatch-python/conformance/harness.py"
```

CI (`.github/workflows/ci.yml`) runs the checks on Python 3.11, 3.12, 3.13 and 3.14 (without Django), the Django tests on Python 3.11 with Django 5.2 and Python 3.14 with Django 6.0, and the conformance suite with both clients on Python 3.11 and 3.14. One more job runs the unit tests on Python 3.11 with httpx pinned to 0.27, the lowest version `pyproject.toml` allows. The conformance repository is checked out with the `CONFORMANCE_READ_TOKEN` secret (read access to it); without the secret the conformance jobs are skipped with a notice.

Releases: see [RELEASING.md](RELEASING.md).
