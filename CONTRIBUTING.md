# Contributing

Run `make check` before opening a pull request. The [README](README.md) lists equivalent Python commands.

Two small ways to help are available without setting up a live CI project.

1. **Try the Atlas Docs example.** Open an issue with the command you ran, one confusing line from the output and your proposed wording. A new reviewer should be able to identify the exact run and next step.
2. **Test an ambiguity.** In a copy of the demo JSON, add two conflicting observations for the target. The result should remain Unknown. If it clears the target, open an issue with the smallest fictional example and your Python version. A regression test in [test_release.py](test_release.py) is welcome.

Use invented identifiers only. Exclude credentials, private URLs, real review records, personal information and raw CI logs. For dashboard changes, edit the template, run `make report` and include the regenerated HTML.

For the [browser demo](https://larryhu0217.github.io/agent-evidence-lab-public/), include the run number, action and wording that confused you in a [GitHub issue](https://github.com/LarryHu0217/agent-evidence-lab-public/issues/new). A useful report explains what you expected the next step to be.

Edit `demo/template.html` or `build_demo.py` and run `make report` followed by `make check`. Commit the rebuilt `docs/index.html`. GitHub Pages serves only the `docs` directory on `main`. Keep the site self-contained and use only the fictional demo packet and aggregate counts.
