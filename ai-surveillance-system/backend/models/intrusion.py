"""
Intrusion Detector: flags when a tracked person enters a restricted zone.
Fires once per (track_id, zone_id) entry, with cooldown handled by AlertManager.
"""


class IntrusionDetector:
    """Detects zone-entry events (edge-triggered: fires on entry, not every frame)."""

    def __init__(self):
        # key: track_id -> last zone_id the person was in (or None)
        self._last_zone = {}

    def update(self, track_id: int, zone: dict | None):
        """
        Call once per frame per tracked person.

        zone: zone dict if currently inside a zone (must be type 'restricted'
              for this to count as intrusion), else None.

        Returns an event dict if the person just entered a restricted zone,
        else None.
        """
        current_zone_id = zone["id"] if zone else None
        previous_zone_id = self._last_zone.get(track_id)

        event = None
        if (
            zone is not None
            and zone.get("zone_type") == "restricted"
            and current_zone_id != previous_zone_id
        ):
            event = {
                "type": "intrusion",
                "track_id": track_id,
                "zone_id": current_zone_id,
            }

        self._last_zone[track_id] = current_zone_id
        return event

    def remove_stale(self, active_track_ids: set):
        stale = set(self._last_zone.keys()) - active_track_ids
        for tid in stale:
            del self._last_zone[tid]
