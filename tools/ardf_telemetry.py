"""Convert decoded SARCNET ARDF telemetry to GeoJSON."""
import argparse
import binascii
import json
import math
import re
import sys
from dataclasses import dataclass
from datetime import datetime

FRAME = re.compile(
    r"([A-Z0-9/]{1,16},[0-9/]+,[0-9:]+,[+\-0-9.]+,[+\-0-9.]+,"
    r"[+\-0-9.]+,[+\-0-9.]+,[+\-0-9.]+)\*([0-9A-F]{4})(?![0-9A-F])",
    re.IGNORECASE | re.ASCII,
)
EARTH_RADIUS = 6_371_000


@dataclass(frozen=True)
class Observation:
    callsign: str
    date: str
    time: str
    latitude: float
    longitude: float
    altitude: float
    azimuth: float
    elevation: float


def coordinate(value, limit):
    number = float(value)
    degrees, minutes = divmod(abs(number), 100)
    result = degrees + minutes / 60
    if minutes >= 60 or result > limit:
        raise ValueError("invalid NMEA coordinate")
    return math.copysign(result, number)


def parse_frame(frame):
    match = FRAME.fullmatch(frame.strip())
    if match is None:
        raise ValueError("invalid telemetry frame")
    payload, checksum = match.groups()
    if binascii.crc_hqx(payload.encode("ascii"), 0xFFFF) != int(checksum, 16):
        raise ValueError("CRC-16 mismatch")
    callsign, date, time, lat, lon, altitude, azimuth, elevation = payload.split(",")
    datetime.strptime(f"{date} {time}", "%d/%m/%y %H:%M:%S")
    altitude, azimuth, elevation = map(float, (altitude, azimuth, elevation))
    if not math.isfinite(altitude) or not (-360 <= azimuth <= 360 and -90 <= elevation <= 90):
        raise ValueError("invalid altitude or direction")
    return Observation(callsign, date, time, coordinate(lat, 90),
                       coordinate(lon, 180), altitude, azimuth % 360, elevation)


def triangulate(observations):
    """Fit true bearing rays on a local tangent plane."""
    if len({(obs.latitude, obs.longitude) for obs in observations}) < 3:
        return None
    origin = observations[0]
    scale = math.pi * EARTH_RADIUS / 180
    east_scale = scale * math.cos(math.radians(origin.latitude))
    if abs(east_scale) < 1:
        return None
    xx = xy = yy = bx = by = 0.0
    rays = []
    for obs in observations:
        longitude_delta = (obs.longitude - origin.longitude + 180) % 360 - 180
        east = longitude_delta * east_scale
        north = (obs.latitude - origin.latitude) * scale
        angle = math.radians(obs.azimuth)
        dx, dy = math.sin(angle), math.cos(angle)
        nx, ny = dy, -dx
        offset = nx * east + ny * north
        xx += nx * nx
        xy += nx * ny
        yy += ny * ny
        bx += nx * offset
        by += ny * offset
        rays.append((east, north, dx, dy))
    determinant = xx * yy - xy * xy
    if determinant <= 0.002 * (xx + yy) ** 2:
        return None
    x = (yy * bx - xy * by) / determinant
    y = (xx * by - xy * bx) / determinant
    if any((x - east) * dx + (y - north) * dy < -1 for east, north, dx, dy in rays):
        return None
    latitude = origin.latitude + y / scale
    if not -90 <= latitude <= 90:
        return None
    return latitude, (origin.longitude + x / east_scale + 180) % 360 - 180


def bearing_endpoint(obs, meters):
    latitude, longitude, azimuth = map(math.radians, (obs.latitude, obs.longitude, obs.azimuth))
    delta = meters / EARTH_RADIUS
    end_lat = math.asin(math.sin(latitude) * math.cos(delta)
                        + math.cos(latitude) * math.sin(delta) * math.cos(azimuth))
    end_lon = longitude + math.atan2(
        math.sin(azimuth) * math.sin(delta) * math.cos(latitude),
        math.cos(delta) - math.sin(latitude) * math.sin(end_lat),
    )
    return [(math.degrees(end_lon) + 180) % 360 - 180, math.degrees(end_lat)]


def feature(kind, coordinates, properties):
    return {"type": "Feature", "geometry": {"type": kind, "coordinates": coordinates},
            "properties": properties}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=argparse.FileType("r", encoding="utf-8"),
                        help="FLDIGI RX text log, or - for standard input")
    parser.add_argument("--ray-meters", type=float, default=2000)
    args = parser.parse_args()
    if not math.isfinite(args.ray_meters) or args.ray_meters <= 0:
        parser.error("--ray-meters must be positive and finite")
    observations = {}
    for match in FRAME.finditer(args.input.read()):
        try:
            obs = parse_frame(match[0])
        except ValueError as exc:
            print(f"Ignored telemetry frame: {exc}", file=sys.stderr)
            continue
        observations[obs] = None
    if not observations:
        print("No valid ARDF telemetry frames found.", file=sys.stderr)
        return 1
    features = []
    for obs in observations:
        start = [obs.longitude, obs.latitude]
        properties = {"callsign": obs.callsign, "date_utc": obs.date, "time_utc": obs.time,
                      "altitude_m": obs.altitude, "azimuth_deg": obs.azimuth,
                      "elevation_deg": obs.elevation}
        features.append(feature("Point", start, {"kind": "observation", **properties}))
        features.append(feature("LineString", [start, bearing_endpoint(obs, args.ray_meters)],
                                {"kind": "bearing", **properties}))
    estimate = triangulate(list(observations))
    if estimate is not None:
        lat, lon = estimate
        features.append(feature("Point", [lon, lat], {"kind": "target_estimate"}))
    else:
        print("No target estimate: need three distinct positions and consistent bearings.",
              file=sys.stderr)
    json.dump({"type": "FeatureCollection", "features": features}, sys.stdout)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
