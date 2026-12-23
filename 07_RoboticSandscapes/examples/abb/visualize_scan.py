"""Visualize a sensor scan log as a 3D point cloud.

Each data line is comma-separated; the first three values are the point's X, Y, Z.
Lines that don't parse (e.g. "Connection to ROS ready.") are skipped.

Usage:
    python visualize_scan.py                 # newest scan_*.txt next to this script
    python visualize_scan.py path/to/scan.txt
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def load_points(path):
    points = []
    with open(path) as f:
        for line in f:
            parts = line.strip().split(",")
            if len(parts) < 3:
                continue
            try:
                points.append([float(v) for v in parts[:3]])
            except ValueError:
                continue
    return np.array(points)


def find_latest_scan():
    scans = sorted(Path(__file__).parent.glob("scan_*.txt"))
    if not scans:
        sys.exit("No scan_*.txt file found; pass a path as argument.")
    return scans[-1]


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else find_latest_scan()
    pts = load_points(path)
    if len(pts) == 0:
        sys.exit(f"No points found in {path}")
    print(f"Loaded {len(pts)} points from {path.name}")

    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]

    fig = plt.figure(figsize=(14, 6))
    fig.suptitle(path.name)

    # 3D view, colored by height
    ax3d = fig.add_subplot(1, 2, 1, projection="3d")
    sc = ax3d.scatter(x, y, z, c=z, cmap="viridis", s=4)
    ax3d.set_xlabel("X [mm]")
    ax3d.set_ylabel("Y [mm]")
    ax3d.set_zlabel("Z [mm]")
    ax3d.set_title("3D point cloud")
    # equal scaling on X/Y so the scan footprint isn't distorted
    ax3d.set_box_aspect((np.ptp(x) or 1, np.ptp(y) or 1, max(np.ptp(z), 1)))

    # Top view (height map)
    ax2d = fig.add_subplot(1, 2, 2)
    ax2d.scatter(x, y, c=z, cmap="viridis", s=6)
    ax2d.set_xlabel("X [mm]")
    ax2d.set_ylabel("Y [mm]")
    ax2d.set_aspect("equal")
    ax2d.set_title("Top view")

    fig.colorbar(sc, ax=[ax3d, ax2d], label="Z [mm]", shrink=0.8)
    plt.show()


if __name__ == "__main__":
    main()
