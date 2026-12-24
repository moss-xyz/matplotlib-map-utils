# Contributing

Thanks for wanting to help! This is a hobby project, so it may take me a little while to reply, but contributions are very welcome.

## Before you start

- **Found a bug, or have an idea?** Open an [issue](https://github.com/moss-xyz/matplotlib-map-utils/issues). For questions, use [Discussions](https://github.com/moss-xyz/matplotlib-map-utils/discussions).
- **Want to work on an existing issue?** Please comment on it first, and wait for a reply. Some have a decision that still needs to be made, or are already being worked on, and I don't want you to spend time on something that can't be merged.
- **Fixing a typo, or something similarly small?** Go straight to a pull request.

Using AI tools is fine, but please read, run, and understand the changes before you submit them.

## Setting up

You will need [uv](https://docs.astral.sh/uv/getting-started/installation/). Fork the repository, clone your fork, and create a branch. There is nothing else to install: `uv` fetches what each command below needs.

| To... | Run |
| :--- | :--- |
| Run the tests | `uv run --no-default-groups --group test --with "matplotlib>=3.11" pytest` |
| Check for mistakes, and fix the simple ones | `uv run --only-group lint ruff check --fix` |
| Format the code | `uv run --only-group lint ruff format` |
| Update the autocomplete, after changing a model in `validation/` | `uv run --no-default-groups python tools/generate_typed_dicts.py` |
| Preview the documentation | `uvx zensical serve` |

Prefer not to use `uv`? In a virtual environment with Python 3.11 or newer, `pip install -e . --group test --group lint` (with `pip` 25.1 or newer) lets you run `pytest` and `ruff` directly.

The [tests' README](tests/README.md) explains what is covered, and what to do when an image test fails.

## Making a change

- **Keep it to one thing.** Unrelated fixes are easier to review as separate pull requests.
- **Add a test** that fails without your change. If you are fixing a known bug, there may already be one marked as `xfail`: remove the marker.
- **Update the documentation** in `docs/` if you change what someone using the package would see, and add a line to the release notes in `docs/package.md`.
- **Say so if a map would look different.** A changed image in `tests/baseline/` means that people's existing maps will change too, so explain why in the pull request.
- **Only use public parts of `matplotlib`** and the other dependencies. Anything starting with an underscore can change in any release, without warning.
- **Ask before adding a dependency**, or renaming or removing something that people may already be using.

Every pull request is checked on GitHub, and the `all-checks` job has to pass before it can be merged. If you are an outside contributor, I have to approve each run, so don't worry if it doesn't start straight away.

## How the code is structured

Everything is in `matplotlib_map_utils/`:

| Folder | Contains |
| :--- | :--- |
| `core/` | The classes and functions people use, and the code that draws them |
| `layout/` | The calculations for where everything goes, as plain numbers. Nothing here uses `matplotlib`, so it can be tested without making a map |
| `validation/` | What each setting accepts: a Pydantic model that checks it, and `typed_dicts.py`, which is generated from the models and powers autocomplete in editors |
| `defaults/` | The default settings for each size, from `xs` to `xl` |
| `utils/` | Tools that don't draw anything, such as `USA` |

The first four have one file for each element: `north_arrow.py`, `scale_bar.py`, and `inset_map.py`. Each element can be made with a class (`ScaleBar`) or a function (`scale_bar()`), which should accept the same arguments, in the same order.

**To add a setting**, you will need to change:

1. `defaults/`, to give it a default value
2. `validation/`, in the model
3. `core/`, to use it (or `layout/`, if it changes the size or position of something)
4. The table for that component in `docs/`
5. `OPTIONS` in `tests/test_options.py`, which fails until the setting is added

Then run `tools/generate_typed_dicts.py`, using the command above, so that editors can suggest it.

## Where decisions are recorded

The reasons behind a decision are kept in the issue or pull request where it was made. When something in the code looks odd but is on purpose, a comment says why, or links to the issue.

## Releasing (for maintainers)

1. In a pull request, update the version in `pyproject.toml`, the current version in `README.md`, and the release notes in `docs/package.md` (removing *in development*).
2. Once it is merged, create a [GitHub Release](https://github.com/moss-xyz/matplotlib-map-utils/releases/new) from `main`, with a tag that matches the version (such as `v4.2.0`).
3. `publish.yml` then runs the tests and publishes to PyPI. It stops if the tag and version don't match.

`main` can't be pushed to directly. Use a merge commit, rather than a squash, for pull requests with a commit that is listed in `.git-blame-ignore-revs`.
