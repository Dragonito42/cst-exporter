#!/usr/bin/env python3
"""Render a CST-style far-field text export as a vector radiation pattern."""
import argparse
from pathlib import Path
import sys
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import cm, colors
import numpy as np

tex_bin = "/usr/local/texlive/2025/bin/x86_64-linux"  # à adapter
os.environ["PATH"] = tex_bin + os.pathsep + os.environ["PATH"]

COMPONENTS = {
                "directivity": (2, r"""Directivity [\si{\dB}i]"""),
                "theta": (3, r"$\theta$ component [\si{\dB}i]"),
                "phi": (5, r"$\phi$ component (dBi)"),
}


TEX_PREAMBLE = r"""\usepackage{amsmath}
                \usepackage{amssymb}
                \usepackage{siunitx}
                \sisetup{
                    detect-all,
                    output-decimal-marker={.},
                    group-separator={},
                    number-unit-separator={~},
                    inter-unit-product=\ensuremath{{}\cdot{}},
                    exponent-product = \cdot, 
                    output-product = \cdot
                }
                
                \DeclareSIUnit{\belmilliwatt}{Bm}
                \DeclareSIUnit{\beltocarrier}{Bc}
                \DeclareSIUnit{\dBm}{\deci\belmilliwatt}
                \DeclareSIUnit{\dBc}{\deci\beltocarrier}
                """


def load_grid(path, column):
    """Read the eight-column export, independently of row ordering."""
    try:
        data = np.loadtxt(path, skiprows=2, ndmin=2)
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc
    if data.shape[1] != 8 or not np.isfinite(data).all():
        raise ValueError("Expected eight finite numeric columns after the two-line header")
    theta, phi = data[:, 0], data[:, 1]
    if np.any((theta < 0) | (theta > 180)) or np.any((phi < 0) | (phi > 360)):
        raise ValueError("Expected theta in [0, 180] and phi in [0, 360] degrees")
    # 0 and 360 degrees represent the same azimuth. Accept both only when
    # their values agree, then drop the duplicate endpoint.
    azimuths = np.unique(phi)
    if 0 in azimuths and 360 in azimuths:
        a = data[phi == 0][np.argsort(theta[phi == 0])]
        b = data[phi == 360][np.argsort(theta[phi == 360])]
        if a.shape != b.shape or not np.allclose(a[:, [0, column]], b[:, [0, column]], atol=1e-3, rtol=1e-5):
            raise ValueError("The phi=0 and phi=360 rows do not agree")
        data = data[phi != 360]
        theta, phi = data[:, 0], data[:, 1]
    ts, ps = np.unique(theta), np.unique(phi)
    if len(ts) < 3 or len(ps) < 3 or not np.isclose(ts[0], 0) or not np.isclose(ts[-1], 180):
        raise ValueError("A full sphere with theta from 0 to 180 degrees is required")
    gaps = np.diff(np.r_[ps, ps[0] + 360])
    if not np.allclose(gaps, gaps[0], rtol=1e-4, atol=1e-3):
        raise ValueError("Phi must cover the full circle on an evenly spaced grid")
    if len(data) != len(ts) * len(ps):
        raise ValueError("Incomplete grid or duplicate theta/phi samples")
    ti, pi = np.searchsorted(ts, theta), np.searchsorted(ps, phi)
    indices = pi * len(ts) + ti
    if len(np.unique(indices)) != len(data):
        raise ValueError("Duplicate theta/phi samples")
    values = np.empty((len(ps), len(ts)))
    values[pi, ti] = data[:, column]
    return ts, ps, values


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="CST far-field text export")
    p.add_argument("-o", "--output", type=Path, default=Path("radiation-pattern.pdf"), help="Output PDF or SVG (default: %(default)s)")
    p.add_argument("--component", choices=COMPONENTS, default="directivity")
    p.add_argument("--dynamic-range", type=float, default=30, metavar="DB", help="Radius/color range below the peak in dB (default: %(default)s)")
    p.add_argument("--width-pt", type=float, default=350, help="Figure width in TeX points (default: %(default)s)")
    p.add_argument("--elevation", type=float, default=25, help="View elevation in degrees")
    p.add_argument("--azimuth", type=float, default=-55, help="View azimuth in degrees")
    p.add_argument("--cmap", default="viridis", help="Matplotlib sequential colormap (default: %(default)s)")
    p.add_argument("--upsample", type=int, default=1, metavar="N", help="Subdivide each angular interval N times using linear dB interpolation (default: %(default)s)")
    p.add_argument("--no-tex", action="store_true", help="Use Matplotlib's built-in text rendering instead of LaTeX")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if args.output.suffix.lower() not in (".pdf", ".svg"):
        p.error("output must have a .pdf or .svg extension")
    if not np.isfinite(args.dynamic_range) or args.dynamic_range <= 0:
        p.error("--dynamic-range must be positive and finite")
    if not np.isfinite(args.width_pt) or args.width_pt <= 0:
        p.error("--width-pt must be positive and finite")
    if not np.isfinite([args.elevation, args.azimuth]).all():
        p.error("view angles must be finite")
    if args.upsample < 1:
        p.error("--upsample must be at least 1")
    try:
        cmap = plt.get_cmap(args.cmap)
        column, label = COMPONENTS[args.component]
        theta, phi, value = load_grid(args.input, column)
    except ValueError as exc:
        p.error(str(exc))

    peak = float(value.max())
    floor = peak - args.dynamic_range
    if args.upsample > 1:
        # Interpolate dBi between the measured directions before clipping.
        # Subdivide each theta interval separately (theta may be nonuniform).
        fine_theta = np.concatenate([
            np.linspace(a, b, args.upsample, endpoint=False)
            for a, b in zip(theta[:-1], theta[1:])
        ] + [theta[-1:]])
        fine_phi = np.linspace(phi[0], phi[0] + 360, len(phi) * args.upsample, endpoint=False)
        along_theta = np.array([np.interp(fine_theta, theta, row) for row in value])
        # Close the phi circle for interpolation across the last/first seam.
        value = np.array([
            np.interp(fine_phi, np.r_[phi, phi[0] + 360], np.r_[col, col[0]])
            for col in along_theta.T
        ]).T
        theta, phi = fine_theta, fine_phi
    # Shift clipped dBi to non-negative radius; radius is NOT linear power.
    clipped = np.clip(value, floor, peak)
    radius = (clipped - floor) / args.dynamic_range
    # Rows are phi and columns are theta. Append the first phi row at phi+360
    # so plot_surface also draws the faces across the periodic azimuth seam.
    theta_grid, phi_grid = np.meshgrid(np.deg2rad(theta), np.deg2rad(np.r_[phi, phi[0] + 360]))
    radius = np.vstack((radius, radius[0]))
    clipped = np.vstack((clipped, clipped[0]))
    # Antenna spherical convention: theta is measured from +z, and phi is
    # measured in the xy plane from +x toward +y. These are 3D coordinates,
    # not yet the 2D projection that appears on the page.
    x = radius * np.sin(theta_grid) * np.cos(phi_grid)
    y = radius * np.sin(theta_grid) * np.sin(phi_grid)
    z = radius * np.cos(theta_grid)
    norm = colors.Normalize(vmin=floor, vmax=peak)
    # Color each polygon from its four corner values, avoiding Matplotlib's
    # implicit downsampling and keeping every surface patch as a vector path.
    face_values = (clipped[:-1, :-1] + clipped[1:, :-1] + clipped[:-1, 1:] + clipped[1:, 1:]) / 4
    with plt.rc_context({"font.family": "serif", "font.size": 9, "text.usetex": not args.no_tex,
                         "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
                         "text.latex.preamble": TEX_PREAMBLE}):
        

        
        
        width = args.width_pt / 72.27
        fig = plt.figure(figsize=(width, width * 0.82))
        # mplot3d projects the 3D surface onto the 2D PDF/SVG page using
        # Matplotlib's default perspective camera. The polygon colors encode
        # the clipped dBi values, not their distance from the camera.
        ax = fig.add_axes([0.00, 0.03, 0.80, 0.94], projection="3d")
        ax.plot_surface(x, y, z, facecolors=cmap(norm(face_values)), rstride=1, cstride=1,
                        linewidth=0, antialiased=False, shade=False,alpha=1)
        ax.set(xlim=(-1, 1), ylim=(-1, 1), zlim=(-1, 1))
        # Equal limits and box aspect keep x, y, and z on the same scale.
        # Elevation is above the xy plane; azimuth rotates around z from +x.
        # These camera angles do not change the data or its spherical angles.
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=args.elevation, azim=args.azimuth)
        ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
        ax.grid(False)
        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.pane.set_visible(True)
            axis.line.set_color((0, 0, 0, 0))
        # A separate triad makes the orientation visible without implying that
        # the bounding box is a physical coordinate scale.
        #triad = fig.add_axes([0.03, 0.04, 0.20, 0.20], projection="3d")
        #triad.view_init(elev=args.elevation, azim=args.azimuth)
        #triad.set(xlim=(0, 1.25), ylim=(0, 1.25), zlim=(0, 1.25))
        #triad.set_box_aspect((1, 1, 1))
        #triad.set_axis_off()
        #for vector, name in (((1, 0, 0), "$x$"), ((0, 1, 0), "$y$"), ((0, 0, 1), "$z$")):
            # triad.quiver(0, 0, 0, *vector, color="black", linewidth=0.7, arrow_length_ratio=0.18)
            # triad.text(*(1.18 * np.array(vector)), name, fontsize=8)
        cax = fig.add_axes([0.83, 0.20, 0.035, 0.60])
        bar = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax)
        bar.set_label(label)
        bar.ax.tick_params(labelsize=8)
        # Matplotlib normally rasterizes colorbar solids in PDF/SVG; retain vectors.
        bar.solids.set_rasterized(False)
        try:
            fig.savefig(args.output)
        except (OSError, RuntimeError) as exc:
            raise SystemExit(f"Could not save figure: {exc}\nCheck the LaTeX installation or use --no-tex.") from exc
        finally:
            plt.close(fig)
    print(f"Saved {args.output} (peak {peak:.3f} dBi; floor {floor:.3f} dBi)")


if __name__ == "__main__":
    main()
