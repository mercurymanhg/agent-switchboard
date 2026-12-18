## What and why

<!-- One or two sentences. Link the issue if there is one. -->

## Checks

- [ ] `python3 -m unittest discover -s tests` passes
- [ ] New behaviour has a test that fails without the change
- [ ] Standard library only: no new dependency, network call or model call in a hook
- [ ] Anything read from a repository is bounded and never lowers a guard
- [ ] Docs updated (README switch or skill table, `docs/`, `CHANGELOG.md`) where behaviour changed

## Host impact

<!-- Which hosts does this touch, and was it run on the real CLI or only against fixtures? -->
