# Agent handoff — connection and composer reliability

Current candidate: **0.2.1**. Read `AGENTS.md`, the [working baseline](working-baseline.md) and [release notes](releases/0.2.1.md). Preserve `working-2026-10-15` and published release tags. [Ae-lm handoff](https://github.com/Byter3/Ae-lm/blob/main/docs/agent-handoff.md).

## Implementation map

Changes are confined to `houdini/python3.11libs/houlm/panel.py` plus tests, documentation and release versioning:

- `_new_chat(preserve_draft=True)` retains the composer and references for model/Scene switches. Explicit New chat keeps its previous clearing behavior.
- `_connect`, `_update_controls` and `_models_loaded` allow Refresh models without replacing active history, retain a missing preferred model and require an explicit replacement route.
- HTTP 401 clears connected state so the existing reconnect UI is usable. It does not erase the saved key or resend work.
- `tests/test_panel_usability.py` contains seven Qt/loopback regressions. `tests/test_panel_timeouts.py` also checks the Refreshing models activity phase.

No server, model context, native viewport, general script execution or stable host lifecycle changes are included. Full archives stay separate from bounded requests, and executed commands must never replay.

## Verification

Use `python -m unittest discover -s tests -q`. For Qt coverage, run the same command with Houdini 20.5.445's bundled Python. Recorded result: **666 tests, 664 passed, 2 skipped**. Build with `python scripts/package_houdini.py`; inspect the explicit allowlist and manifest. These checks use synthetic data/loopback services and do not establish native/live-service acceptance.

## Next acceptance work

The installed package and active artist session were not modified by the code review. Install the candidate when Houdini can safely restart, keeping only one package registration. A source user can follow the existing stable-host reload guide; do not hot-reload the host module itself.

1. Type a prompt and attach a test image. Change model and Scene setting; both drafts must remain. Explicit New chat must clear them.
2. Refresh models during an existing conversation; the current model/history should remain. If the preferred route disappears, no alternative should be selected automatically.
3. Simulate a revoked key with a test service/account: reconnect becomes available, history remains and nothing is resent.
4. Run the existing read/recall/edit/resume prompts in the panel guide on a disposable scene. Record revision, host build and observed result, without private scene histories or screenshots.

The shared backend requires no redeployment. Keep future panel, transport, context and gateway work separate. Public repositories must not include credentials, HIPs, project sidecars, diagnostics, local backups or LinkedIn assets.
