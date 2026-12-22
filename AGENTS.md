# AGENTS.md

A map for AI coding agents working on `matplotlib-map-utils`. **Read [CONTRIBUTING.md](CONTRIBUTING.md) first**: it has the commands to run, the structure of the code, and the rules for changes, which all apply to you too. This file only adds what an agent is likely to get wrong.

## Before opening a pull request

- Read the whole issue, including its comments. If it lists a decision still to be made, or someone else is working on it, stop and tell the person you are working for.
- Run the tests, `ruff check`, and `ruff format`. Use matplotlib 3.11 or newer, or the image tests are skipped without failing.
- Never update the images in `tests/baseline/` just to make a test pass. A changed image means a visible change to people's maps: look at it, and explain it in the pull request.
- Only describe checks that you actually ran.

## Deliberate choices, which aren't bugs

- **Default locations differ** between elements, and between `InsetMap` and `inset_map()`, so that they don't overlap by default.
- **`size` is the first argument** of the main classes, and the first setting of their functions. `tests/test_arguments.py` checks the order.
- **Some components can't be turned off** (every part of a scale bar; `pack`, `aob`, and `rotation` for a north arrow). `False` raises a warning and uses the defaults.
- **The lines of a detail indicator always match its box.** They have no colour or width of their own.
- **Scale bars are drawn as an image**, not as separate artists.
- **Ruff only checks for likely mistakes.** Don't turn on more rules, or reformat `docs/`, as part of another change.

## Conventions

- Comments explain *why*, not what. Link to the issue (`# see https://github.com/moss-xyz/matplotlib-map-utils/issues/39`) when the full reason is there.
- Raise an error or a warning that says what to do instead. Don't ignore a setting silently.
- Decisions are recorded in the issue or pull request where they were made. There is no `docs/decisions/` folder, and one shouldn't be added.
- `matplotlib_map_utils/scratch/` is ignored by Git and isn't part of the package. Don't use or change it.
