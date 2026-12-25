![matplotlib_map_utils logo](docs/assets/index/mmu_logo_w_elements.png)
 
---

**Documentation:** Available at [https://moss-xyz.github.io/matplotlib-map-utils/](https://moss-xyz.github.io/matplotlib-map-utils/)

**Source Code:** [Available on GitHub](https://github.com/moss-xyz/matplotlib-map-utils)

**Feedback:** I welcome any and all feedback! See the *Development Notes* below for more details.

**Current Version:** `v4.2.0`, which fixes a number of bugs across scale bars, north arrows, and inset maps, and requires Python 3.11 or newer (see [here](https://moss-xyz.github.io/matplotlib-map-utils/package/#release-notes) for details!). Some settings that had little or no effect have been removed, and will now raise an error: `zorder` for the parts of a north arrow, and `pad` for the `labels` and `units` of a scale bar. If you made north arrows that rotate to true north using a CRS with `v4.1.0` to `v4.1.2`, please check them, as they were not rotated correctly.

---

### 👋 Introduction

`matplotlib_map_utils` is a package that that assists with the creation of maps using [`matplotlib`](https://matplotlib.org/stable/).

As of `v4.x` (the current version), this includes the ability to easily create three common map elements: 

* <span style="color: orange; font-weight: bold;">North arrows</span>, which automatically point to true north,

* <span style="color: orange; font-weight: bold;">Scale bars</span>, available in different styles and automatic unit conversion, and

* <span style="color: orange; font-weight: bold;">Inset maps</span>, including both detail and extent-style plots. 

The three elements listed above are all intended to be high-resolution, easily modifiable, and context-aware relative to your specific plot.

This package also contains a single utility object:

* <span style='color: orange; font-weight: bold; font-family: var(--md-code-font-family);'>USA</span>, a class that helps filter for states and territories within the USA based on given characteristics, used primarily for building queries based on FIPS codes or names.

Together, these allow for the (relatively) easy creation of a map such as the following:

![Map with all common elements added](docs/assets/index/bigmap_w_elements.png)

---

### 💾 Installation

This package is available on PyPi, and can be installed like so:

```bash
pip install matplotlib-map-utils
# or
uv add matplotlib-map-utils
```

The requirements for this package are:

* `python >= 3.11` (older versions no longer receive security updates; if you are using Python 3.10, `v4.1.4` is the last version that supports it)

* `matplotlib >= 3.9` (might work with lower versions but not guaranteed)

* `cartopy >= 0.23` (due to earlier bug with calling `copy()` on `CRS` objects)

* `pydantic >= 2.13.3` (for type validation; might work with older versions, open an issue if you have questions)

---

### Quick Start and Usage Guides

For a primer on how to import the package and use the primary functions and methods to create elements, see the [Quick Start guide](https://moss-xyz.github.io/matplotlib-map-utils/quick/).

Each part of the package also has a dedicated page that lays out usage and customisation options in more detail:

- 🧭  [__North Arrows__](https://moss-xyz.github.io/matplotlib-map-utils/north_arrows/)
- 📏  [__Scale Bars__](https://moss-xyz.github.io/matplotlib-map-utils/scale_bars/)
- 🗺️  [__Inset Maps__](https://moss-xyz.github.io/matplotlib-map-utils/inset_maps/)
- 🛠️  [__Utilities__](https://moss-xyz.github.io/matplotlib-map-utils/utilities/)

Finally, the [Package Information page](https://moss-xyz.github.io/matplotlib-map-utils/package/) provides additional context around the development of and overall structure of the package.

---

### Support and Contributions

If you notice something is not working as intended or if you'd like to add a feature yourself, I welcome PRs - see the [contributing guide](CONTRIBUTING.md) for how to get started, and please comment on an issue before you start working on it.

If you are having issues using this script, feel free to leave a post explaining your issue, and I will try and assist, though I have no guaranteed SLAs as this is just a hobby project.

I am open to contributions, especially to help tackle the roadmap above!

---

### ⚖️ License

I know nothing about licensing, so I went with the GPL license. If that is incompatible with any of the dependencies, please let me know.