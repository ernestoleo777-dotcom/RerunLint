# Contributing

Use Python 3.10 or newer in a local virtual environment. Install the development
extra before running the test suite:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

The development extra includes `build`, `setuptools`, and `wheel`; installing
only the runtime package does not install the tools used by packaging tests.
Both isolated builds and `python -m build --no-isolation` require
`setuptools>=77.0.3` for the project's SPDX license expression. See the
[Python Packaging User Guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#license-and-license-files).
For offline development, provision all declared development requirements first;
the tests do not replace missing dependencies with skipped checks.

New behavior must start from a concrete consumer workflow and requires synthetic
tests plus machine-readable output. Never commit user data, absolute user paths,
serialized models, generated baselines, or domain-specific claims. Changes to
status semantics must document backward compatibility and add gate tests.

Contributions are submitted under the Apache License, Version 2.0. Contributors must have the right to submit their code and documentation. Do not submit secrets, private data, restricted datasets, unlicensed third-party code, or project-specific data, results, or other assets. This project currently has no CLA or DCO process. New runtime dependencies and any third-party material with a NOTICE requirement require a fresh license review. Include appropriate tests and documentation with behavioral changes.

For a missing table layout, [submit an invented TeX and CSV pair](https://github.com/ernestoleo777-dotcom/RerunLint/issues/new?template=table-layout.yml)
with the expected row, metric and line. Please keep unpublished results private.
The [demo kit](docs/share.md) includes a short video, English and Chinese
copy, upstream links and a reproducible example.
