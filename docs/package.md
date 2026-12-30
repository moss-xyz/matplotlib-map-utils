---
title: Package Information
description: Release notes, credits, development history, and package structure for matplotlib_map_utils, a Python package for map elements in matplotlib.
icon: lucide/package
---

### :lucide-handshake: Inspiration and Thanks

This project was heavily inspired by [`matplotlib-scalebar`](https://github.com/ppinard/matplotlib-scalebar/), and much of the code is either directly copied or derived from that project, since it uses the same "artist"-based approach.

Three more projects assisted with the creation of this package:

* [`EOmaps`](https://github.com/raphaelquast/EOmaps/discussions/231) provided code for calculating the rotation required to point to "true north" for an arbitrary point and CRS for the north arrow.

* [`Cartopy`](https://github.com/SciTools/cartopy/issues/2361) fixed an issue inherent to calling `.copy()` on `CRS` objects.

* [`Ultraplot`](https://github.com/moss-xyz/matplotlib-map-utils/issues/16) fixed a compatibility issue between their extension of matplotlib and this project, while also giving some tips that influenced the future development of this work.

---

### :lucide-save: Release Notes

- `v1.0.x`: Initial releases featuring the North Arrow element, along with some minor bug fixes.

- `v2.0.0`: Initial release of the Scale Bar element.

	- `v2.0.1`: Fixed a bug in the `dual_bars()` function that prevented empty dictionaries to be passed. Also added a warning when auto-calculated bar widths appear to be exceeding the dimension of the axis (usually occurs when the axis is <2 kilometers or miles long, depending on the units selected).

	- `v2.0.2`: Changed f-string formatting to alternate double and single quotes, so as to maintain compatibility with versions of Python before 3.12 (see [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/3)). However, this did reveal that another aspect of the code, namely concatenating `type` in function arguments, requires 3.10, and so the minimum python version was incremented.

	- `v2.1.0`: Added a utility class, `USA`, for filtering subsets of US states and territories based on FIPS code, name, abbreviation, region, division, and more. This is considered a beta release, and might be subject to change later on.

- `v3.0.0`: Release of inset map and extent and detail indicator classes and functions.

	- `v3.0.1`: Fixed a bug that led to an incorrect Scale Bar being rendered when using the function method (`scale_bar()`) on a plot containing raster data (see [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/10) for details).

	- `v3.1.0`: Overhauled the functionality for specifying the the length of a scale bar, including support for custom units/projections (similar to `matplotlib-scalebar`'s `dx` argument) and to specify the length of a major division instead of the entire scale bar, as requested [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/10). Added ability to set artist-level `zorder` variables for all elements, with both the function and class method approaches, as requested [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/9) and [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/10). Also fixed a bug related to custom division labels on the scale bar.

	- `v3.1.1`: Fixed a bug that led to errors when creating a `scale_bar` at resolutions below 5km or 1 mile, due to a bug in the backend configuration functions (namely, `_config_bar_dim()`), which was fixed by correctly instantiating the necessary variable `ax_units` in other cases via an `else` statement (see [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/14) for details).

	- `v3.1.2`: Fixed a compatibility issue with [Ultraplot](https://github.com/Ultraplot/UltraPlot), primarily affecting the `ScaleBar` element, where text would rasterize at a low resolution (see [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/16) and [here](https://github.com/moss-xyz/matplotlib-map-utils/pull/17) for details). A big thank you to cvanelteren on the Ultraplot team for identifying and implementing the necessary fixes, as well as making adjustments to the Ultraplot package to improve compatibility!

- `v4.0.0`: Transition of documentation from Jupyter Notebooks hosted within the package itself to a new standalone static site, built with Zensical.

	- `v4.1.0`: Transition to Pydantic for type hinting and validation, instead of the previous method that utilised custom logic functions. This ended up changing a fair amount of the backend construction logic, and all the functionality surrounding default values and `set_size` was re-written, which might introduce breaking changes! *Unlike most of the code up until this point, I leaned on AI extensively here, and expect there to be tricky bugs that will need squashing later*.

	- `v4.1.1`: Fixing two bugs: one related to correctly laying out label text when `minor_type` is set to `none` (see [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/20) for details), and another related to missing intellisense autocompletion powered via TypedDicts (which were mistakenly removed during `v4.1.0`).

	- `v4.1.2`: Greatly reduced the time it takes to render a Scale Bar, which was being slowed down by an unnecessary comparison of projections (see [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/22) for details). Also fixed three bugs: `scale_bar()` ignoring its `size` argument (see [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/23)), `inset_usa()` failing when drawing Alaska without Hawaii (see [here](https://github.com/moss-xyz/matplotlib-map-utils/issues/24)), and `dual_bars()` failing when `labels` was not provided.

	- `v4.1.3`: Fixed a bug, introduced in `v4.1.0`, that led to a North Arrow always pointing straight up when its `rotation` was meant to be calculated from a `crs`. **If you used this feature with `v4.1.0` to `v4.1.2`, please check the direction of the arrow on your maps**; arrows with a manual `degrees` value were not affected. As part of this, incomplete `rotation` settings (such as a `crs` without a `reference`) will raise an error again, instead of being ignored.

	- `v4.1.4`: Fixed ten bugs, most of which were found while building a test suite for the package:

		- **Scale Bar and North Arrow**: passing `False` for `units`, `labels`, `text`, `aob`, `pack`, or `rotation` no longer crashes: as these can't be turned off, it raises a warning and uses the default values instead ([#35](https://github.com/moss-xyz/matplotlib-map-utils/issues/35)). The `prop` setting of `aob` now accepts any font size: numbers used to crash, and most named sizes were ignored ([#36](https://github.com/moss-xyz/matplotlib-map-utils/issues/36)).

		- **Sizes**: an invalid `size` now raises an error, instead of being treated as `"medium"` ([#44](https://github.com/moss-xyz/matplotlib-map-utils/issues/44)). As `size` has been the first argument of most classes and functions since `v4.1.0`, this includes code written before then that relies on the order of the arguments: for example, `NorthArrow("lower left")` should be `NorthArrow(location="lower left")`.

		- **Scale Bar**: setting `major_div` on its own no longer crashes ([#37](https://github.com/moss-xyz/matplotlib-map-utils/issues/37)), and `format_int=False` now applies to whole numbers ([#38](https://github.com/moss-xyz/matplotlib-map-utils/issues/38)).

		- **Inset Map**: `DetailIndicator` objects can be created again; their connection lines always match `linecolor` and `linewidth`, the same as `indicate_detail()`, so the separate `connector_color` and `connector_width` arguments (which only caused errors) were removed. The arguments of `indicate_detail()` are now in the same order as the other indicators, with `linecolor` before `alpha` ([#39](https://github.com/moss-xyz/matplotlib-map-utils/issues/39)). `InsetMap` no longer requires `to_plot` ([#40](https://github.com/moss-xyz/matplotlib-map-utils/issues/40)), `indicate_extent()` can return a patch without plotting it ([#43](https://github.com/moss-xyz/matplotlib-map-utils/issues/43)), and the examples in the documentation now account for `size` being the first argument ([#41](https://github.com/moss-xyz/matplotlib-map-utils/issues/41)).

		- **Utils**: `USA` can be imported on Python 3.10 ([#42](https://github.com/moss-xyz/matplotlib-map-utils/issues/42)).

		- *If you were already using `format_int=False`, or a named size for `prop`, your maps may look slightly different, as these settings now take effect.*

	- `v4.2.0`: Fixed a number of bugs, and restructured the code so that it is easier to test and build on. **Some settings that had little or no effect have been removed, and will now raise an error if your code sets them**: `zorder` for the parts of a North Arrow, and `pad` for the `labels` and `units` of a Scale Bar. *Anything that may make your existing maps look different is in italics below.*

		- **Python**: the minimum supported version is now 3.11, as 3.10 reached its end of life in October 2026. Anyone still using Python 3.10 will continue to get `v4.1.4` when installing the package.

		- **Inset Map**: the lines drawn by `indicate_detail()` and `DetailIndicator` no longer cut through the inset map or its extent ([#31](https://github.com/moss-xyz/matplotlib-map-utils/issues/31), thanks to [@SyedAman10](https://github.com/SyedAman10)!). *The lines may connect different corners than before on your existing maps, and are not drawn at all if one box is inside of the other.*

		- **Inset Map**: the lines drawn by `indicate_detail()` and `DetailIndicator` now reach insets that are outside of the map, and stay connected if the figure is resized or its layout changes ([#32](https://github.com/moss-xyz/matplotlib-map-utils/issues/32)). They are also faster to create. *Lines to an inset that is outside of the map, or touching its edge, were cut off before, and will now be drawn in full.*

		- **Inset Map**: insets in a `center` location (such as `upper center`, or `center right`) are now properly centered. *They were off by half of `pad` before, so they will move slightly on your existing maps, including the inset for DC in `inset_usa()`.*

		- **Scale Bar**: changing `text` on an existing `ScaleBar` now updates its `labels` and `units`, as shown in the documentation, instead of doing nothing.

		- **Scale Bar**: labels are no longer missing from bars with certain numbers of divisions, such as `major_div=3` with `minor_div=3`. *If your bar was affected, it will now have more labels.* The units are also no longer missing when using `minor_type="first"` and `loc="text"` with a single major division.

		- **Scale Bar**: `dual_bars()` no longer crashes for the smallest sizes, and the start of both bars now lines up at every size, resolution, and quarter turn. *Existing pairs of bars may move slightly, or by a lot if they were far apart, which happened to large sizes at a high resolution.*

		- **Scale Bar**: using `labels={"format": ""}` with `units={"loc": "text"}` no longer crashes.

		- **Scale Bar**: `pad` has been removed from the `labels` and `units` settings, as it did nothing on most bars ([#45](https://github.com/moss-xyz/matplotlib-map-utils/issues/45)). **If your code sets it, it will now raise an error, and `pad` should be deleted from those settings.** For space around the whole bar, use `aob={"pad": ...}`; for space between the bar and its text, use `sep`. *The only bars that will look different without it are those with `units={"loc": "opposite"}`, where the `pad` of `labels` moved the units away from the bar: use the `sep` of `units` instead.*

		- **Scale Bar**: `scale_bar()` now returns the `ScaleBar` that it adds to the map, as `north_arrow()` already did, so that it can be changed or removed later.

		- **Scale Bar** and **North Arrow**: settings are now only checked when an object is created or a setting is changed, instead of again every time the map is drawn, so any warnings about them are no longer repeated ([#28](https://github.com/moss-xyz/matplotlib-map-utils/issues/28)). Settings can still be edited directly, such as `sb.bar["max"] = 100`, and this now works for the `text` of a scale bar too. *Values set this way aren't checked, so a mistake may cause a less helpful error when the map is drawn.*

		- **North Arrow**: `north_arrow(ax, draw=False)` now returns an arrow of the right size, instead of an invisible one, when `scale` isn't set. Editing the `coords` of one arrow directly also no longer changes the default for every other arrow.

		- **Scale Bar** and **North Arrow**: the settings suggested by editors are now generated from the ones that are checked, so they can't become out of date ([#29](https://github.com/moss-xyz/matplotlib-map-utils/issues/29)). Type checkers also now accept `None` wherever the package does.

		- The calculations for where everything goes are now separate from the code that draws them, so that they are easier to test and build on ([#30](https://github.com/moss-xyz/matplotlib-map-utils/issues/30)). No maps will look different.

		- **North Arrow**: `zorder` has been removed from the `base`, `fancy`, and `label` settings, as it never had any effect on them ([#46](https://github.com/moss-xyz/matplotlib-map-utils/issues/46)). **If your code sets it, it will now raise an error, and `zorder` should be deleted from those settings**; your maps will look the same without it. The `zorder` of the arrow as a whole (`north_arrow(ax, zorder=...)`) still works as before.

		- **Utils**: passing `to_return=None` to the filters in `USA` no longer crashes.

		- **Utils**: `USA.filter()` no longer crashes when there is another filter after one that didn't match anything, and `valid=False` now returns the invalid entries (such as the old FIPS code for Guam) instead of nothing. *This also means that `valid=None` now includes them, as well as the valid ones.*

	- `v4.2.1` (*in development*): Fixed two bugs with calculations that are based on the projection of the map:

		- **Scale Bar**: bars on maps in degrees (such as `4326`) are now the correct length if the map is more than 180° wide, and no longer crash if it crosses the 180° meridian or goes past the edges of the world ([#66](https://github.com/moss-xyz/matplotlib-map-utils/issues/66)). **If you have made a map like this, please check its scale bar**: on a map of the whole world, it could be labelled as a few metres long. *Bars on other maps in degrees may change very slightly, by about 0.3% on a map that is 20° wide.* If the limits of the map can't be in degrees, the error now says to check `projection`.

		- **North Arrow**: arrows that are calculated from a `crs` with a rotated pole (common for regional climate models) now point to true north, instead of always straight up ([#67](https://github.com/moss-xyz/matplotlib-map-utils/issues/67)). **If you have made a map like this, please check the direction of its arrow**; no other projections are affected.

#### Future Roadmap

With the release of `v3.x`, this project has achieved full coverage of the "main" map elements I think are necessary.

If I continue development of this project, I will be looking to add or fix the following features:

* **North Arrow:** 

	* Copy the image-rendering functionality of the Scale Bar to allow for rotation of the entire object, label and arrow together

	* Create more styles for the arrow, potentially including a compass rose and a line-only arrow

* **Scale Bar:**

	* Allow for custom unit definitions (instead of just metres/feet/miles/kilometres/etc.), so that the scale bar can be used on arbitrary plots (such as inches/cm/mm, mathmatical plots, and the like)

	* Fix/improve the `dual_bars()` function, which currently doesn't work great with rotations

	* Clean up the variable naming scheme (consistency on `loc` vs `position`, `style` vs `type`, etc.)

	* Create more styles for the bar, potentially including dual boxes and a sawtooth bar

* **Inset Map:**

	* New functionality for placing multiple inset maps at once (with context-aware positioning to prevent overlap with each other)

* **Utils:**

	* (USA): Stronger fuzzy search mechanics, so that it will accept flexible inputs for FIPS/abbr/name

	* (USA): More integrated class types to allow for a more fully-formed object model (USA being a `Country`, with subclasses related to `State` and `Territory` that have their own classes of attributes, etc.)

	* (USA): Stronger typing options, so you don't have to recall which `region` or `division` types are available, etc.

	* (USA): Allowance for method chaining of single-type filters to allow for easier chaining, and potential `OR` fields

	& (USA): Improve compatibility with Pandas and Polars
	
	* Other functions that I have created myself that give more control in the formatting of maps. 
	
		* I am also open to ideas for other extensions to create!

#### Support and Contributions

If you notice something is not working as intended or if you'd like to add a feature yourself, I welcome PRs - <span class="emphasis-fg">see the [contributing guide](https://github.com/moss-xyz/matplotlib-map-utils/blob/main/CONTRIBUTING.md) for how to get started, and please comment on an issue before you start working on it.</span>

If you are having issues using this script, feel free to leave a post explaining your issue, and I will try and assist, though I have no guaranteed SLAs as this is just a hobby project.

<span class="emphasis-ac">I am open to contributions, especially to help tackle the roadmap above!</span>

---

### :lucide-scale: License and Citation

I know nothing about licensing, so I went with the GPL license. If that is incompatible with any of the dependencies, please let me know.

No need to cite this package if you use it in your academic or professional work - just happy to see it being used!

---

### :lucide-folder-closed: Package Structure

```bash
package_name/
├── __init__.py
│
├── core/
│   ├── __init__.py
│   ├── inset_map.py
│   ├── north_arrow.py
│   ├── scale_bar.py
├── validation/
│   ├── __init__.py
│   ├── shared.py
│   └── inset_map.py
│   ├── north_arrow.py
│   └── scale_bar.py
├── defaults/
│   ├── __init__.py
│   ├── north_arrow.py
│   └── scale_bar.py
│   └── inset_map.py
├── utils/
│   ├── __init__.py
│   ├── usa.py
│   └── usa.json
```

Where:

* `core` contains the main functions and classes for each object

* `validation` contains type hints for each variable and functions to validate inputs

* `defaults` contains default settings for each object at different paper sizes

* `utils` contains utility functions and objects

---

