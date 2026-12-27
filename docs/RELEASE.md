# Local release preparation

The preprint uses the local v0.2.0 release. None of the verification commands below uploads a file. The repository's existing `tools/release_pypi.sh` includes an upload and removes the previous local distribution directory. Keep it separate from validation.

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

For any future release, repeat the [reference suite](../benchmarks/README.md), retain the exact code, observations, data identifiers, checksums and attribution records, and have the maintainers review the migration and research claims. Publishing the code, creating a release, updating public documentation, archiving externally and submitting a paper each require explicit authorization. The existing upstream workflow deploys the site after a push to main. Do not push during these local checks.

## Local verification record

The preprint identifies the annotated tag `v0.2.0`. Its software comes from package revision `a1f0304e2e7c65f2f1943550ed466f4da327041e`. The additional commits contain evidence, preprint files and documentation. The [version record](../paper/results/release.json) contains all 50 source-file hashes. The same source distribution and wheel were built twice with CPython 3.12.14, build 1.6.1 and Hatchling 1.33.0.

| File | SHA-256 |
|---|---|
| `gokit-0.2.0-py3-none-any.whl` | `5ec4c33362f1eff2f37b3bff8d40e8773956e92c05df065bacd7df66a27ecee2` |
| `gokit-0.2.0.tar.gz` | `a06e0fef78f27ede1ebacfdc602a88ec28b00cbfd3d40b7167355eb4d22f0ce5` |

Use `python -m pip install gokit-0.2.0.tar.gz` from the directory containing the software archive. Confirm that `gokit --version` reports `gokit 0.2.0`. For the research environment, follow [the reconstruction instructions](../paper/README.md). From a checkout with the local tag and the distributions in `build/v020/`, run the following.

```bash
python paper/scripts/release.py --installed --tag --dist build/v020
```

From the research directory in the supplementary ZIP, use `python paper/scripts/release.py --installed --dist ../software` to check the two artifacts and installed modules without Git history. The script checks every input including the example data. The historical source archive from the previous study milestone is a different version.

Both v0.2.0 artifacts passed strict Twine checks. Independent Python 3.12 installations passed dependency and console-entry checks. Both ran the offline tutorial from outside the checkout. Their single and batch results, comparisons, groups, similarity matrix, merge table and JSON reports matched. The installed package reported the correct version and a clean replay with no unrelated checkout revision.

The [matrix](../benchmarks/results/tests.tsv) records 172 tests for each of five Python versions on Linux. Seven additional research-harness tests run via `python -m unittest discover -s paper/scripts -p 'test_*.py'`. CFF validation, Ruff checks and warning-strict documentation checks are local. No external deployment, push, package upload or submission has been made.

## Assemble files locally

In a checkout with the annotated tag and the verified distributions, run this command with a new output directory.

```bash
python paper/scripts/package_preprint.py --dist build/v020 --out ../preprint-v0.2.0
```

The [packaging script](../paper/scripts/package_preprint.py) reads the tag, verifies software and publication digests, then creates the reading PDF, editable manuscript, graphical abstract, supplemental PDF, research ZIP, optional LaTeX ZIP, workbook and software copies. The research ZIP includes the documentation sources and omits obsolete generated HTML. No network access or external publication is involved. From the output directory use `sha256sum -c SHA256SUMS`. Extract the research ZIP into a separate directory to check its own `SHA256SUMS`.
