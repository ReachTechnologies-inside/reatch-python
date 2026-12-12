# Releasing

`.github/workflows/release.yml` has two switches, both repository variables:

| Switch | Turns on |
|---|---|
| `RELEASE_ENABLED=true` | **release-please** on every push to `main`: it opens or updates a release pull request from the conventional commits (the version in `src/reatch/_version.py`, which `pyproject.toml` reads, and `CHANGELOG.md`), and creates the tag and GitHub release when that pull request is merged. |
| `PUBLISH_ENABLED=true` | **PyPI upload** of a version that has a GitHub release and is not on PyPI yet, in two jobs. **build** (read-only permissions) checks out the release tag `v<version>` (never a later commit of `main`, so a re-run cannot publish other code under a released version), runs every check, the Django tests and the full conformance suite with both clients on it, then builds the sdist and wheel, checks their contents and keeps them as a workflow artifact. **publish** (`id-token: write`) runs no project code: it installs `twine` and its dependencies from `requirements-publish.txt` (pinned with hashes, wheels only), downloads that artifact, checks it (name, version, not private), exchanges the job's OIDC token for a short-lived PyPI token and uploads with `twine`. Needs `RELEASE_ENABLED`, and the `CONFORMANCE_READ_TOKEN` secret: without it the build job fails instead of publishing. |

- **Token.** Opening release pull requests needs a `RELEASE_PLEASE_TOKEN` secret with permission to create pull requests (a fine-grained token for this repository with contents, pull requests and issues write access): the organisation does not let workflows open pull requests with their own token.
- **PyPI.** Publishing uses PyPI trusted publishing: no PyPI token is stored. The project lead adds the trusted publisher on pypi.org (for the `reatch` project, or as a pending publisher before the first upload): this repository's owner and name, the workflow `release.yml`, no environment.
- **Before the switches.** The project lead sets `RELEASE_PLEASE_TOKEN` (or opens the release pull request from a maintainer machine with `npx release-please@17.12.0 release-pr`), configures the trusted publisher, then sets `RELEASE_ENABLED` and `PUBLISH_ENABLED` to `true`. The `Private :: Do Not Upload` classifier is gone from `pyproject.toml` (PyPI refuses any upload that carries it); both jobs fail if it comes back.
