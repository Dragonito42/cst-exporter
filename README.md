# Antenna radiation-pattern plot

`plot_radiation.py` renders the supplied CST-style far-field text export as a vector PDF or SVG. It needs Python 3, NumPy and Matplotlib. By default it uses LaTeX for all text, as in the reference script; a working `latex` installation and Matplotlib's LaTeX dependencies are needed. Use `--no-tex` if LaTeX is unavailable.

```sh
python3 plot_radiation.py 3D-plot.txt -o radiation-pattern.pdf
python3 plot_radiation.py 3D-plot.txt -o radiation-pattern.svg --no-tex
python3 plot_radiation.py 3D-plot.txt --component theta --dynamic-range 40 --width-pt 350 --elevation 30 --azimuth -60
python3 plot_radiation.py --help
```

The default 350 pt width uses TeX points (72.27 pt per inch); set it to the target journal's column width. PDF is suitable for `pdflatex`, and SVG can be edited in vector tools. The surface and colorbar use vector paths, so files can become large for dense grids. The surface uses every input sample; it does not interpolate or invent additional angular resolution. Color is the absolute value in dBi, averaged over each surface patch. The colorbar gives the displayed range, whose upper limit is the peak sampled value.

The radius is a **shifted, clipped dB scale**: `radius = (max(value, peak - range) - (peak - range)) / range`. Thus the peak has radius 1 and values at or below the floor have radius 0. The default floor is 30 dB below the peak, and changing the range changes the apparent shape. Radius is not linear power or field amplitude. Colors are also clipped at the floor; the peak and floor are printed when saving. Report the range, component and view in the figure caption, and use 2D cuts when precise values or hidden lobes matter. Theta is measured from +z, phi from +x toward +y, and the triad shows the viewing orientation.

The input must have two header lines followed by the eight numeric columns shown in `3D-plot.txt`: theta, phi, total directivity, theta magnitude, theta phase, phi magnitude, phi phase and axial ratio. Magnitudes are assumed to be in dBi; verify the export header and units for other datasets. The script accepts rows in any order but requires a complete sphere (theta 0–180 degrees and a uniform, full-circle phi grid). An optional phi=360 endpoint is accepted if it matches phi=0 for the selected component. Partial sweeps and missing or duplicate samples are rejected rather than silently creating a misleading surface.

Compared with the reference script, this tool leaves your environment and plotting defaults untouched, selects the vector format from the output name, does not hard-code a TeX installation path or backend, and uses a perceptually ordered sequential colormap. The view, width, component and dynamic range are command-line options instead of edits to the script.
