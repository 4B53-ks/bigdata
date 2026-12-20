import math


def validate_coordinates(longitude: object, latitude: object) -> tuple[float, float]:
    try:
        lon = float(longitude)
        lat = float(latitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("Coordinates must be numeric") from exc
    if not (math.isfinite(lon) and math.isfinite(lat)):
        raise ValueError("Coordinates must be finite")
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError(
            f"Coordinates out of range: longitude={lon}, latitude={lat}"
        )
    return lon, lat


def point_in_ring(longitude: float, latitude: float, ring: list) -> bool:
    inside = False
    for index in range(len(ring)):
        x1, y1 = ring[index][0], ring[index][1]
        x2, y2 = ring[(index + 1) % len(ring)][0], ring[(index + 1) % len(ring)][1]
        if ((y1 > latitude) != (y2 > latitude)) and (
            longitude
            < (x2 - x1) * (latitude - y1) / (y2 - y1) + x1
        ):
            inside = not inside
    return inside


def point_in_polygon(longitude: float, latitude: float, polygon: list) -> bool:
    if not isinstance(polygon, list) or not polygon:
        return False
    if not point_in_ring(longitude, latitude, polygon[0]):
        return False
    for hole in polygon[1:]:
        if point_in_ring(longitude, latitude, hole):
            return False
    return True


def point_in_geometry(longitude: float, latitude: float, geometry: dict) -> bool:
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if geometry_type == "Polygon":
        return point_in_polygon(longitude, latitude, coordinates)
    if geometry_type == "MultiPolygon":
        return any(
            point_in_polygon(longitude, latitude, polygon)
            for polygon in coordinates
        )
    return False
