# Antenna radiation-pattern plot

`plot_radiation.py` renders the supplied CST-style far-field text export as a vector PDF or SVG. It needs Python 3, NumPy and Matplotlib. By default it uses LaTeX for all text, as in the reference script; a working `latex` installation and Matplotlib's LaTeX dependencies are needed. Use `--no-tex` if LaTeX is unavailable.

```sh
python3 plot_radiation.py 3D-plot.txt -o radiation-pattern.pdf
python3 plot_radiation.py 3D-plot.txt -o radiation-pattern.svg --no-tex
python3 plot_radiation.py 3D-plot.txt --component theta --dynamic-range 40 --width-pt 350 --elevation 30 --azimuth -60
python3 plot_radiation.py --help
```

The default 350 pt width uses TeX points (72.27 pt per inch); set it to the target journal's column width. PDF is suitable for `pdflatex`, and SVG can be edited in vector tools. The surface and colorbar use vector paths, so files can become large for dense grids. By default the surface uses every input sample without interpolation. Color is the absolute value in dBi, averaged over each surface patch. The colorbar gives the displayed range, whose upper limit is the peak sampled value.

The radius is a **shifted, clipped dB scale**: `radius = (max(value, peak - range) - (peak - range)) / range`. Thus the peak has radius 1 and values at or below the floor have radius 0. The default floor is 30 dB below the peak, and changing the range changes the apparent shape. Radius is not linear power or field amplitude. Colors are also clipped at the floor; the peak and floor are printed when saving. Report the range, component and view in the figure caption, and use 2D cuts when precise values or hidden lobes matter. Theta is measured from +z, phi from +x toward +y, and the triad shows the viewing orientation.

## Smoother appearance

Use `--upsample` to subdivide each angular interval before drawing the surface:

```sh
python3 plot_radiation.py 3D-plot.txt -o pattern-smooth.pdf --upsample 3
```

The default is `1` (no interpolation). A value of `3` creates three intervals for each original theta and phi interval, using linear interpolation of the selected component in dBi, including across the phi seam. This produces more, smaller surface patches with more gradual color changes. It estimates values between the original samples; it does not add simulation accuracy or recover narrow features that were not sampled. The peak and clipping floor remain based on the original samples. Interpolation in dB is a display choice and differs from interpolation in linear power. Larger factors increase the number of vector polygons roughly with the square of the factor, so rendering and PDF/SVG files can become substantially larger.

## Choosing colors

Use `--cmap` followed by a Matplotlib colormap name to change the colors of the surface and colorbar together:

```sh
python3 plot_radiation.py 3D-plot.txt -o pattern-plasma.pdf --cmap plasma
python3 plot_radiation.py 3D-plot.txt -o pattern-gray.pdf --cmap gray
python3 plot_radiation.py 3D-plot.txt -o pattern-reversed.pdf --cmap viridis_r
```

The default is `viridis`. Other sequential options include `plasma`, `inferno`, `magma`, `cividis`, and `gray` for a grayscale figure. Append `_r` to reverse a colormap: for example, `viridis_r` assigns the colors normally used for high values to low values, and vice versa. The colorbar always shows which color corresponds to which dBi value. The colormap changes colors only, not the radius or the underlying data.

Sequential maps are well suited to this ordered low-to-high quantity; `viridis` and `cividis` are useful choices for color-vision accessibility. Check the final figure in grayscale and at its printed size, especially if the journal prints in black and white. To list the colormaps available in your installed Matplotlib version, run:

```sh
python3 -c "import matplotlib.pyplot as plt; print('\n'.join(plt.colormaps()))"
```

The input must have two header lines followed by the eight numeric columns shown in `3D-plot.txt`: theta, phi, total directivity, theta magnitude, theta phase, phi magnitude, phi phase and axial ratio. Magnitudes are assumed to be in dBi; verify the export header and units for other datasets. The script accepts rows in any order but requires a complete sphere (theta 0–180 degrees and a uniform, full-circle phi grid). An optional phi=360 endpoint is accepted if it matches phi=0 for the selected component. Partial sweeps and missing or duplicate samples are rejected rather than silently creating a misleading surface.

Compared with the reference script, this tool leaves your environment and plotting defaults untouched, selects the vector format from the output name, does not hard-code a TeX installation path or backend, and uses a perceptually ordered sequential colormap. The view, width, component and dynamic range are command-line options instead of edits to the script.
