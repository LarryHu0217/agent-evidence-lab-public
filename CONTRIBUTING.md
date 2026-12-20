# Contributing

Run `make check` before opening a pull request. The [README](README.md) lists equivalent Python commands.

Two small ways to help are available without setting up a live CI project.

1. **Try the Atlas Docs example.** Open an issue with the command you ran, one confusing line from the output and your proposed wording. A new reviewer should be able to identify the exact run and next step.
2. **Test an ambiguity.** In a copy of the demo JSON, add two conflicting observations for the target. The result should remain Unknown. If it clears the target, open an issue with the smallest fictional example and your Python version. A regression test in [test_release.py](test_release.py) is welcome.

Use invented identifiers only. Exclude credentials, private URLs, real review records, personal information and raw CI logs. For dashboard changes, edit the template, run `make report` and include the regenerated HTML.
