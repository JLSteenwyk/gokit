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

In a Python 3.12 documentation environment, build the manual and verify local links and HTML assets. The methods page uses native MathML for offline reading in a modern browser.

```bash
python -m pip install -r docs/requirements.txt
sphinx-build -E -W --keep-going docs build/site
python tools/check_site.py build/site
```

For a local HTML archive, add `-D html_show_search_summary=0` to the Sphinx command. This keeps full-text search and result links available when the browser opens `index.html` directly and blocks requests for snippets from other local pages. The hosted build can retain snippets. Recheck the assembled archive with `tools/check_site.py`.

Check `cffconvert --validate` in its own environment. Inspect both archives for unwanted files. The wheel should contain the CLI, library and license. The source distribution should also include the offline tutorial. The larger research bundle and original benchmark data are separate from the installable distributions.

## Smoke test outside the checkout

Install the newly built wheel in a fresh environment. Run `python -m pip check`, `gokit --version` and `--help` for the six aliases. From a separate extraction of the source distribution run `bash examples/mini/run.sh` using the installed wheel. Verify the installation location, version and a successful `replayed` explanation. Check that the installed wheel does not report an unrelated Git revision.

Before a release, repeat the [reference suite](../benchmarks/README.md), archive the exact test data and code with their license and attribution records, and have the maintainers review the migration and research claims. Publishing the code, creating a release, updating public documentation, archiving externally and submitting a paper each require explicit authorization. The existing upstream workflow deploys the site after a push to main. Do not push during these local checks.

## Local verification record

The package inputs in revision `1c15865d19e77bcd0666c3fa9662b7a1b31e1901` produced the following local artifacts with Hatchling under CPython 3.12.14. The unmodified package sources can be checked with `git diff 1c15865 HEAD -- src pyproject.toml README.md CITATION.cff LICENSE.md examples/mini`.

| File | SHA-256 |
|---|---|
| `gokit-0.2.0.dev0-py3-none-any.whl` | `2c31929e0585098d006ba36e4d40192b60af7e54bfc6875661e128d281ef6145` |
| `gokit-0.2.0.dev0.tar.gz` | `c14b7204891badae4aeb4a52d476c210dcc0743e6574a79d48cad59b5373568f` |

Both passed strict Twine checks. Separate installations in fresh virtual environments passed dependency checks and reported the same version as package metadata. The wheel supplied all six aliases and the source archive included the example ontology. Running the example in an extracted directory gave identical single and batch tables, comparison, groups, similarity matrix, merge table and JSON explanation. The installed wheel correctly left the checkout revision unset. Seven input and 18 output hashes matched in the batch manifest. The example produced PDF and PNG heatmaps and an SVG network.

The [matrix](../benchmarks/results/tests.tsv) records 172 tests on each of five Linux interpreters. Three additional research-harness tests run via `python -m unittest discover -s paper/scripts -p 'test_*.py'`. Ruff, the synthetic timing smoke check with two blocks, CFF validation and the warning-strict Sphinx site build also passed locally. No hosted CI, release or site deployment was initiated.
