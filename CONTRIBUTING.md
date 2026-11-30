# Contributing to OpenVideo Studio

We welcome reproducible bug reports, documentation improvements, and focused code contributions.

## Report a bug
Include:
- Operating system, Python version, and FFmpeg version.
- The operation and exact reproduction steps.
- Expected versus observed behavior, including the error message.
- A small synthetic or redistributable sample if needed. Do not share confidential media.

## Submit a change
Fork the repository, make a focused change on a branch, and open a pull request explaining the motivation and test results. Please use descriptive commit messages and add tests for behavior changes.

Run:
```sh
python -m unittest discover -s tests -v
```

On Linux with Xvfb installed, you can also run the GUI tests with:
```sh
xvfb-run -a python -m unittest discover -s tests -v
```

Changes should preserve local-first processing, avoid overwriting user files by default, and document any new dependencies or limitations.

By contributing, you agree that your contributions may be distributed under the project's MIT license.
