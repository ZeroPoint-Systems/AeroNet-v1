#!/usr/bin/env python3
"""Build a local Gazebo scene from an OpenStreetMap XML extract."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

from pyproj import Transformer


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OSM = ROOT / "outputs/rmit_bundoora_twin/source/openstreetmap_bundoora.xml"
DEFAULT_OUTPUT = ROOT / "outputs/rmit_bundoora_twin/generated_v5"
# Local ENU origin is the mapped Sports Oval on the West campus. The existing
# controller begins its registered take-off and short waypoint manoeuvre at
# the world origin, so this places that modelled mission on an open mapped area.
REFERENCE = (145.067868, -37.679765)
WGS84_TO_MGA55 = Transformer.from_crs("EPSG:4326", "EPSG:7855", always_xy=True)
BOUNDARY_NAMES = {
    "RMIT University (Bundoora East Campus)",
    "RMIT University (Bundoora West Campus)",
}


def point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    x, y = point
    inside = False
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def project_points(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Transform longitude/latitude to GDA2020 / MGA zone 55 metres."""
    east, north = WGS84_TO_MGA55.transform(
        [point[0] for point in points], [point[1] for point in points]
    )
    return list(zip(east, north))


def safe_float(value: str | None, default: float) -> float:
    if value is None:
        return default
    try:
        parsed = float(value.split(";")[0].replace("m", "").strip())
    except ValueError:
        return default
    return parsed if math.isfinite(parsed) and parsed > 0 else default


def triangulate(points: list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    """Ear-clip a simple counter-clockwise ring; returned indices are zero-based."""
    if len(points) > 1 and points[0] == points[-1]:
        points = points[:-1]
    if len(points) < 3:
        return []
    area = sum(points[i][0] * points[(i + 1) % len(points)][1]
               - points[(i + 1) % len(points)][0] * points[i][1]
               for i in range(len(points)))
    order = list(range(len(points)))
    if area < 0:
        order.reverse()

    def cross(a: int, b: int, c: int) -> float:
        return ((points[b][0] - points[a][0]) * (points[c][1] - points[b][1])
                - (points[b][1] - points[a][1]) * (points[c][0] - points[b][0]))

    def in_triangle(p: tuple[float, float], a: tuple[float, float],
                    b: tuple[float, float], c: tuple[float, float]) -> bool:
        c1 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        c2 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0])
        c3 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0])
        return (c1 >= -1e-8 and c2 >= -1e-8 and c3 >= -1e-8) or (
            c1 <= 1e-8 and c2 <= 1e-8 and c3 <= 1e-8)

    triangles: list[tuple[int, int, int]] = []
    remaining = order[:]
    while len(remaining) > 3:
        found = False
        for j, current in enumerate(remaining):
            prev = remaining[j - 1]
            nxt = remaining[(j + 1) % len(remaining)]
            if cross(prev, current, nxt) <= 1e-10:
                continue
            if any(in_triangle(points[k], points[prev], points[current], points[nxt])
                   for k in remaining if k not in (prev, current, nxt)):
                continue
            triangles.append((prev, current, nxt))
            del remaining[j]
            found = True
            break
        if not found:
            return []
    triangles.append(tuple(remaining))
    return triangles


def write_obj(path: Path, ring: list[tuple[float, float]], height: float,
              base_e: float, base_n: float) -> bool:
    clean = ring[:-1] if ring and ring[0] == ring[-1] else ring
    tris = triangulate(clean)
    if not tris:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        stream.write("# OSM footprint extruded for simulation; not architectural survey data\n")
        for z in (0.0, height):
            for e, n in clean:
                stream.write(f"v {e - base_e:.4f} {n - base_n:.4f} {z:.4f}\n")
        count = len(clean)
        normal_index = 1

        def face(indices: tuple[int, int, int]) -> None:
            nonlocal normal_index
            p0, p1, p2 = (vertices[index] for index in indices)
            ab = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            ac = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
            normal = (ab[1] * ac[2] - ab[2] * ac[1],
                      ab[2] * ac[0] - ab[0] * ac[2],
                      ab[0] * ac[1] - ab[1] * ac[0])
            magnitude = math.sqrt(sum(value * value for value in normal))
            if magnitude < 1e-12:
                return
            normal = tuple(value / magnitude for value in normal)
            stream.write(f"vn {normal[0]:.7f} {normal[1]:.7f} {normal[2]:.7f}\n")
            stream.write("f " + " ".join(
                f"{index + 1}//{normal_index}" for index in indices) + "\n")
            normal_index += 1

        vertices = [(e - base_e, n - base_n, z)
                    for z in (0.0, height) for e, n in clean]
        for a, b, c in tris:
            face((c, b, a))
            face((a + count, b + count, c + count))
        for i in range(count):
            j = (i + 1) % count
            face((i, j, j + count))
            face((i, j + count, i + count))
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--osm", type=Path, default=DEFAULT_OSM)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    osm_path = args.osm.resolve()
    out = args.output.resolve()
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"Refusing to replace existing campus build output: {out}")
    out.mkdir(parents=True, exist_ok=True)
    root = ET.parse(osm_path).getroot()
    nodes = {node.attrib["id"]: (float(node.attrib["lat"]), float(node.attrib["lon"]))
             for node in root.findall("node")}
    ways = []
    boundaries = []
    for way in root.findall("way"):
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")}
        refs = [nd.attrib["ref"] for nd in way.findall("nd")]
        if len(refs) < 2 or any(ref not in nodes for ref in refs):
            continue
        coords = [nodes[ref] for ref in refs]
        record = (way.attrib["id"], tags, refs, coords)
        ways.append(record)
        if tags.get("name") in BOUNDARY_NAMES and tags.get("amenity") == "university":
            boundaries.append(record)
    if len(boundaries) != 2:
        raise RuntimeError(f"Expected the two mapped RMIT campus polygons; found {len(boundaries)}")

    campus_rings = [[(lat, lon) for lat, lon in item[3]] for item in boundaries]
    campus_names = [item[1]["name"] for item in boundaries]
    ref_e, ref_n = project_points([REFERENCE])[0]
    all_coords = [(lon, lat) for item in ways for lat, lon in item[3]]
    all_xy = project_points(all_coords)
    cursor = 0
    projected_ways = []
    for way in ways:
        count = len(way[3])
        projected_ways.append((way, [(all_xy[i][0] - ref_e, all_xy[i][1] - ref_n)
                                     for i in range(cursor, cursor + count)]))
        cursor += count

    # Transform the source campus rings separately and retain them in the manifest.
    campus_xy = []
    for boundary in boundaries:
        xy = project_points([(lon, lat) for lat, lon in boundary[3]])
        campus_xy.append([(e - ref_e, n - ref_n) for e, n in xy])

    selected = []
    for (way_id, tags, refs, coords), (_, xy) in zip(ways, projected_ways):
        centroid = (sum(p[0] for p in xy) / len(xy), sum(p[1] for p in xy) / len(xy))
        if "building" in tags and len(xy) >= 4 and any(
            point_in_polygon(centroid, ring) for ring in campus_xy
        ):
            selected.append((way_id, tags, xy))
    if not selected:
        raise RuntimeError("No campus building footprints fell inside the mapped campus boundaries")

    scene_lines = []
    scene_lines.extend([
        '<?xml version="1.0"?>', '<sdf version="1.9">', '<world name="rmit_bundoora_osm_twin">',
        '  <physics name="2ms" type="ignored"><max_step_size>0.002</max_step_size><real_time_factor>1.0</real_time_factor></physics>',
        '  <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>',
        '  <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>',
        '  <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>',
        '  <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>',
        '  <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>',
        '  <gravity>0 0 -9.81</gravity>',
        '  <light type="directional" name="sun"><cast_shadows>true</cast_shadows><pose>0 0 100 0 0 0</pose><diffuse>0.95 0.95 0.95 1</diffuse><direction>-0.4 0.3 -0.8</direction></light>',
        '  <model name="ground_plane"><static>true</static><link name="link"><collision name="collision"><geometry><plane><normal>0 0 1</normal><size>4000 4000</size></plane></geometry></collision><visual name="visual"><geometry><plane><normal>0 0 1</normal><size>4000 4000</size></plane></geometry><material><ambient>0.30 0.36 0.31 1</ambient><diffuse>0.30 0.36 0.31 1</diffuse></material></visual></link></model>',
        '  <model name="campus_camera"><static>true</static><pose>-50 -80 50 0 0.55 2.28</pose><link name="camera_link"><sensor name="arena_cam" type="camera"><always_on>1</always_on><update_rate>20</update_rate><topic>/aeronet/arena_cam/image</topic><camera><horizontal_fov>1.15</horizontal_fov><image><width>1280</width><height>720</height><format>R8G8B8</format></image><clip><near>0.2</near><far>600</far></clip></camera></sensor></link></model>',
    ])
    mesh_root = out / "models" / "campus" / "meshes"
    model_config = mesh_root.parent / "model.config"
    model_config.parent.mkdir(parents=True, exist_ok=True)
    model_config.write_text(
        "<?xml version=\"1.0\"?>\n"
        "<model><name>campus</name><version>1.0</version>"
        "<sdf version=\"1.9\">model.sdf</sdf>"
        "<author><name>ZeroPoint Systems</name></author>"
        "<description>Campus building mesh resources.</description></model>\n",
        encoding="utf-8",
    )
    heights_record = []
    skipped = []
    building_colours = {"yes": "0.72 0.68 0.60 1", "university": "0.79 0.76 0.69 1",
                        "school": "0.72 0.73 0.76 1", "industrial": "0.66 0.69 0.72 1"}
    for index, (way_id, tags, xy) in enumerate(selected):
        clean = xy[:-1] if xy[0] == xy[-1] else xy
        base_e = sum(p[0] for p in clean) / len(clean)
        base_n = sum(p[1] for p in clean) / len(clean)
        levels = safe_float(tags.get("building:levels"), 0)
        raw_height = tags.get("height") or tags.get("building:height")
        height = safe_float(raw_height, levels * 3.0 if levels else 9.0)
        height_basis = "OSM height tag" if raw_height else (
            "OSM building:levels × 3 m" if levels else "assumed 9 m; no height tag")
        mesh = mesh_root / f"building_{way_id}.obj"
        if not write_obj(mesh, clean, height, base_e, base_n):
            skipped.append(way_id)
            continue
        if not (mesh_root.parent / "model.sdf").exists():
            (mesh_root.parent / "model.sdf").write_text(
                "<?xml version=\"1.0\"?>\n"
                "<sdf version=\"1.9\"><model name=\"campus\"><static>true</static>"
                "<link name=\"resource_anchor\"><visual name=\"resource_anchor\">"
                "<geometry><mesh><uri>meshes/" + mesh.name + "</uri></mesh></geometry>"
                "</visual></link></model></sdf>\n",
                encoding="utf-8",
            )
        btype = tags.get("building", "yes")
        colour = building_colours.get(btype, building_colours["yes"])
        mesh_uri = f"model://campus/meshes/{mesh.name}"
        scene_lines.append(f'''  <model name="rmit_building_{way_id}">
    <static>true</static><pose>{base_e:.4f} {base_n:.4f} 0 0 0 0</pose>
    <link name="structure"><collision name="footprint"><geometry><mesh><uri>{mesh_uri}</uri></mesh></geometry></collision>
      <visual name="extruded_footprint"><geometry><mesh><uri>{mesh_uri}</uri></mesh></geometry><material><ambient>{colour}</ambient><diffuse>{colour}</diffuse><specular>0.08 0.08 0.08 1</specular></material></visual></link>
  </model>''')
        heights_record.append({"osm_way_id": way_id, "name": tags.get("name"),
                               "building": btype, "height_m": height,
                               "height_basis": height_basis, "mesh": mesh.relative_to(out).as_posix()})

    # Flat visual transport lines give map context. These are not collision surfaces.
    road_count = 0
    road_widths = {"motorway": 12.0, "trunk": 10.0, "primary": 9.0, "secondary": 7.0,
                   "tertiary": 6.0, "residential": 4.5, "service": 3.0,
                   "footway": 1.2, "path": 1.0, "cycleway": 1.6, "track": 2.0}
    for (way_id, tags, refs, coords), (_, xy) in zip(ways, projected_ways):
        highway = tags.get("highway")
        if highway not in road_widths or len(xy) < 2:
            continue
        centre = (sum(p[0] for p in xy) / len(xy), sum(p[1] for p in xy) / len(xy))
        if not any(point_in_polygon(centre, ring) for ring in campus_xy):
            continue
        colour = "0.26 0.27 0.27 1" if highway in road_widths and road_widths[highway] >= 4 else "0.57 0.56 0.51 1"
        width = road_widths[highway]
        for segment, (a, b) in enumerate(zip(xy, xy[1:])):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            if length < 0.1:
                continue
            yaw = math.atan2(b[1] - a[1], b[0] - a[0])
            x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            scene_lines.append(f'''  <model name="road_{way_id}_{segment}"><static>true</static><pose>{x:.3f} {y:.3f} 0.015 0 0 {yaw:.7f}</pose><link name="surface"><visual name="surface"><geometry><box><size>{length:.3f} {width:.2f} 0.025</size></box></geometry><material><ambient>{colour}</ambient><diffuse>{colour}</diffuse></material></visual></link></model>''')
            road_count += 1

    # Retain the tested multirotor body, actuators and sensors in this world.
    old_world = ROOT / "robotics/gazebo/worlds/aeronet_flight_arena.sdf"
    old_root = ET.parse(old_world).getroot()
    old_quad = next(m for m in old_root.findall(".//model") if m.attrib.get("name") == "aeronet_quadrotor")
    quad_xml = ET.tostring(old_quad, encoding="unicode")
    quad_root = ET.fromstring(quad_xml)
    pose = quad_root.find("pose")
    pose.text = "0 0 0.08 0 0 0"
    scene_lines.append(ET.tostring(quad_root, encoding="unicode"))
    scene_lines.append('</world></sdf>')
    world_path = out / "rmit_bundoora.sdf"
    world_path.write_text("\n".join(scene_lines) + "\n", encoding="utf-8")

    raw_hash = hashlib.sha256(osm_path.read_bytes()).hexdigest()
    summary = {
        "source": "OpenStreetMap API map extract",
        "source_url": "https://api.openstreetmap.org/api/0.6/map?bbox=145.050,-37.690,145.080,-37.670",
        "source_sha256": raw_hash,
        "licence": "Open Database Licence (ODbL); © OpenStreetMap contributors",
        "acquired_utc_date": "2026-12-09",
        "acquired_local": "2026-12-10 05:02 Australia/Sydney",
        "source_crs": "EPSG:4326 WGS 84",
        "simulation_crs": "EPSG:7855 GDA2020 / MGA zone 55; local x=easting-reference, y=northing-reference, z=height above an assumed flat datum",
        "reference_latitude_longitude": {"latitude_deg": REFERENCE[1], "longitude_deg": REFERENCE[0]},
        "reference_projected_m": {"easting_m": ref_e, "northing_m": ref_n},
        "campus_boundaries": campus_names,
        "building_footprints_written": len(heights_record),
        "building_footprints_skipped": skipped,
        "building_height_provenance": {
            "building_levels": sum("building:levels" in b["height_basis"] for b in heights_record),
            "explicit_height": sum(b["height_basis"] == "OSM height tag" for b in heights_record),
            "assumed": sum("assumed" in b["height_basis"] for b in heights_record),
        },
        "road_visual_segments": road_count,
        "terrain": "flat plane; no DEM is included",
        "building_geometry": "OSM way rings extruded to tagged heights, level-derived heights, or a documented 9 m assumption; not surveyed architectural geometry",
        "limitation": "OSM footprint completeness and positional accuracy are unverified; campus-map polygons are OSM features; relations, inner rings, terrain, facades and vegetation are not reconstructed.",
        "world": world_path.name,
        "world_sha256": hashlib.sha256(world_path.read_bytes()).hexdigest(),
        "buildings": heights_record,
    }
    (out / "world_manifest.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    features = []
    campus_ids = {item[0] for item in boundaries}
    for way_id, tags, refs, coords in ways:
        if way_id in campus_ids:
            category = "campus_boundary"
        else:
            centre = (sum(x[0] for x in coords) / len(coords),
                      sum(x[1] for x in coords) / len(coords))
            if not any(point_in_polygon(centre, ring) for ring in campus_rings):
                continue
            if "building" in tags:
                category = "building"
            elif "highway" in tags:
                category = "road_or_path"
            elif any(key in tags for key in ("landuse", "leisure", "natural")):
                category = "open_space_or_vegetation"
            else:
                continue
        ring = [[lon, lat] for lat, lon in coords]
        is_area = len(ring) >= 4 and ring[0] == ring[-1]
        geometry = {"type": "Polygon", "coordinates": [ring]} if is_area else {
            "type": "LineString", "coordinates": ring}
        features.append({"type": "Feature", "id": f"way/{way_id}",
                         "properties": {"osm_way_id": way_id, "category": category,
                                        "tags": tags}, "geometry": geometry})
    geojson = {"type": "FeatureCollection", "name": "RMIT Bundoora campus features",
               "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
               "features": features}
    (out / "campus_features.geojson").write_text(
        json.dumps(geojson, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("building_footprints_written", "building_footprints_skipped", "building_height_provenance", "road_visual_segments", "world_sha256")}, indent=2))


if __name__ == "__main__":
    main()
