# Archived from design_ladybug_v2.gh on 2027-01-02, component 'spec_fingerprint' (55182a65-0bce-4972-bd08-9a7abb11d5cc)
"""
SPEC FINGERPRINT (Stage 3). A short hash of the room file (data/<spec_file>), so daylight_readings can tell that cached
results belong to an older version of the file (partitions, zones, windows ...), not only to other slider values.
Grasshopper does not watch the file: after editing it, recompute (F5) so room_spec and this component read it again.
"""

import os
import hashlib

folder = os.path.join(os.path.dirname(ghenv.Component.OnPingDocument().FilePath), "data")
path = spec_file if os.path.isabs(spec_file) else os.path.join(folder, spec_file)
with open(path, "rb") as f:
    fingerprint = f"{os.path.basename(path)} md5 {hashlib.md5(f.read()).hexdigest()[:12]}"
ghenv.Component.Message = fingerprint[-16:]
