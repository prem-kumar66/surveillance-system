"""
Zone Manager: defines restricted/monitored zones and checks whether
a point (e.g. a person's foot position) lies inside a zone polygon.
"""

import json
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import DEFAULT_ZONES


class ZoneManager:
    """Holds zone definitions in memory and provides containment checks."""

    def __init__(self, zones=None):
        """
        zones: list of dicts
        {
            "id": int,
            "name": str,
            "zone_type": str,
            "polygon": [[x, y], ...]
        }

        If None, loads DEFAULT_ZONES from config with auto-assigned ids.
        """
        if zones is None:
            zones = [
                {"id": i + 1, **z}
                for i, z in enumerate(DEFAULT_ZONES)
            ]

        self.zones = zones

    def reload_from_db(self, db_zones):
        """Replace in-memory zones with rows from the database."""
        zones = []

        for z in db_zones:
            zones.append(
                {
                    "id": z.id,
                    "name": z.name,
                    "zone_type": z.zone_type,
                    "polygon": json.loads(z.polygon_coords),
                }
            )

        self.zones = zones

    @staticmethod
    def _point_in_polygon(point, polygon):
        """
        Ray-casting algorithm for point-in-polygon test.
        Returns True if point lies inside polygon.
        """
        x, y = point
        n = len(polygon)

        inside = False
        j = n - 1

        for i in range(n):
            xi, yi = polygon[i]
            xj, yj = polygon[j]

            intersect = (
                ((yi > y) != (yj > y))
                and (
                    x
                    < (xj - xi) * (y - yi)
                    / ((yj - yi) + 1e-9)
                    + xi
                )
            )

            if intersect:
                inside = not inside

            j = i

        return inside

    def get_zone_for_point(self, point):
        """
        Returns the first zone whose polygon contains point.
        Returns None if point is not inside any zone.
        """
        for zone in self.zones:
            if self._point_in_polygon(point, zone["polygon"]):
                return zone

        return None

    @staticmethod
    def foot_point(bbox):
        """
        Approximate person's foot position using
        bottom-center of bounding box.

        bbox = (x1, y1, x2, y2)
        """
        x1, y1, x2, y2 = bbox

        return (
            (x1 + x2) / 2,
            y2,
        )

    def get_all_zones(self):
        """Return all configured zones."""
        return self.zones

    def add_zone(self, zone):
        """Add a new zone."""
        self.zones.append(zone)

    def remove_zone(self, zone_id):
        """Remove zone by id."""
        self.zones = [
            z for z in self.zones
            if z["id"] != zone_id
        ]