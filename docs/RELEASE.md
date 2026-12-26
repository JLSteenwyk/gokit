# Local release preparation

This branch is a development build. None of the verification commands below uploads a file. The repository's existing `tools/release_pypi.sh` includes an upload and removes the previous local distribution directory. Keep it separate from validation.

## Source and checks

1. Confirm the revision with `git status --short --branch` and `git rev-parse HEAD`. Read the [migration guide](migration.rst), current known issues and the evidence ledgers. Resolve any failures or justify them in the release record.
2. The single package version source is `src/gokit/__init__.py`. Hatch reads it dynamically. Synchronize the development or approved release version in `CITATION.cff`, the change log and user-facing instructions. Keep the distinction between the published series and the local build explicit.
3. Run from a clean source copy in isolated environments. The interpreter checker requires the development and Parquet extras in each environment. Its default is the active Python. To check several versions, append paths to their Python executables. It treats all warnings as errors and verifies each critical module reaches 90% statement coverage.
4. Use a new local output directory per build. Run the documentation build outside the tracked historical site files.

```bash
python -m pip install -e '.[dev,io]' build twine
ruff check src tests benchmarks/*.py tools/test_interpreters.py paper/scripts
python tools/test_interpreters.py
python benchmarks/run_performance.py --smoke --reps 2
python -m build --outdir build/review
python -m twine check --strict build/review/*
```

In a Python 3.12 documentation environment run the following.

```bash
python -m pip install -r docs/requirements.txt
sphinx-build -E -W --keep-going docs build/site
```

Check `cffconvert --validate` in its own environment. Inspect both archives for unwanted files. The wheel should contain the CLI, library and license. The source distribution should also include the offline tutorial. The larger research bundle and original benchmark data are separate from the installable distributions.

## Smoke test outside the checkout

Install the newly built wheel in a fresh environment. Run `python -m pip check`, `gokit --version` and `--help` for the six aliases. From a separate extraction of the source distribution run `bash examples/mini/run.sh` using the installed wheel. Verify the installation location, version and a successful `replayed` explanation. Check that the installed wheel does not report an unrelated Git revision.

Before a release, repeat the [reference suite](../benchmarks/README.md), archive the exact test data and code with their license and attribution records, and have the maintainers review the migration and research claims. Publishing the code, creating a release, updating public documentation, archiving externally and submitting a paper each require explicit authorization. The existing upstream workflow deploys the site after a push to main. Do not push during these local checks.
