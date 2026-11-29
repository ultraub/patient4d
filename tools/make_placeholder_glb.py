#!/usr/bin/env python3
"""Write a minimal binary glTF (GLB) ellipsoid. Standard library only.

These files are PLACEHOLDER shapes so the mesh-loading path can be built and
tested before real CT segmentation output exists. They are not anatomy and
are not derived from any image. Every manifest that points at one has
"placeholder": true and the UI labels it.
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path


def ellipsoid(rx: float, ry: float, rz: float, rings: int = 16, segments: int = 24):
    positions, normals, indices = [], [], []
    for i in range(rings + 1):
        theta = math.pi * i / rings
        for j in range(segments + 1):
            phi = 2 * math.pi * j / segments
            nx, ny, nz = math.sin(theta) * math.cos(phi), math.cos(theta), math.sin(theta) * math.sin(phi)
            positions.append((rx * nx, ry * ny, rz * nz))
            gx, gy, gz = nx / rx, ny / ry, nz / rz  # gradient of the implicit surface
            length = math.sqrt(gx * gx + gy * gy + gz * gz) or 1.0
            normals.append((gx / length, gy / length, gz / length))
    for i in range(rings):
        for j in range(segments):
            a = i * (segments + 1) + j
            b = a + segments + 1
            indices += [a, a + 1, b, b, a + 1, b + 1]
    return positions, normals, indices


def write_glb(path: Path, radii: tuple[float, float, float], name: str, color: tuple[float, float, float]) -> None:
    positions, normals, indices = ellipsoid(*radii)
    index_bytes = b"".join(struct.pack("<H", i) for i in indices)
    index_bytes += b"\x00" * (-len(index_bytes) % 4)
    position_bytes = b"".join(struct.pack("<3f", *p) for p in positions)
    normal_bytes = b"".join(struct.pack("<3f", *n) for n in normals)
    binary = index_bytes + position_bytes + normal_bytes
    gltf = {
        "asset": {"version": "2.0", "generator": "patient4d tools/make_placeholder_glb.py", "extras": {"placeholder": True}},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 1, "NORMAL": 2}, "indices": 0, "material": 0}]}],
        "materials": [{"name": "placeholder", "pbrMetallicRoughness": {"baseColorFactor": [*color, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.8}}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(indices) * 2, "target": 34963},
            {"buffer": 0, "byteOffset": len(index_bytes), "byteLength": len(position_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": len(index_bytes) + len(position_bytes), "byteLength": len(normal_bytes), "target": 34962},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5123, "count": len(indices), "type": "SCALAR"},
            {"bufferView": 1, "componentType": 5126, "count": len(positions), "type": "VEC3", "min": [-r for r in radii], "max": list(radii)},
            {"bufferView": 2, "componentType": 5126, "count": len(normals), "type": "VEC3"},
        ],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode()
    json_bytes += b" " * (-len(json_bytes) % 4)
    total = 12 + 8 + len(json_bytes) + 8 + len(binary)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        struct.pack("<4sII", b"glTF", 2, total)
        + struct.pack("<I4s", len(json_bytes), b"JSON")
        + json_bytes
        + struct.pack("<I4s", len(binary), b"BIN\x00")
        + binary
    )


PLACEHOLDERS = {
    "mesh-ct1-lung-left": ((0.55, 1.0, 0.6), (0.62, 0.70, 0.78)),
    "mesh-ct1-lung-right": ((0.62, 1.05, 0.65), (0.62, 0.70, 0.78)),
    "mesh-ct1-pleural-right": ((0.6, 0.28, 0.6), (0.45, 0.62, 0.80)),
}


def main(out_dir: Path) -> None:
    for asset_id, (radii, color) in PLACEHOLDERS.items():
        write_glb(out_dir / f"{asset_id}.glb", radii, f"PLACEHOLDER {asset_id}", color)
        print(f"wrote {out_dir / f'{asset_id}.glb'}")


if __name__ == "__main__":
    main(Path(__file__).resolve().parents[1] / "fixtures" / "assets" / "meshes")
