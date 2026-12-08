# Defect classes (provisional)

Status: **demonstration list — To Be Confirmed with the mill's quality department.**
These are the names seeded into `DEFECT_TYPE` for development. They are common woven-fabric
defects, not an approved mill standard. When the mill confirms its list, update this file,
the seed data and the annotation guidelines together.

| Class folder | DEFECT_TYPE name | Short description (for annotators) |
|---|---|---|
| hole | Hole | Opening in the fabric where yarns are broken or missing over an area. |
| stain | Stain | Discoloured area from dirt, grease or dye; no yarn damage. |
| broken_end | Broken End | A warp yarn that is broken and missing along a length of fabric. |
| missing_pick | Missing Pick | A weft yarn missing across part or all of the width. |
| slub | Slub | A thick, short section of yarn woven into the fabric. |
| oil_spot | Oil Spot | Small dark spot of machine oil. |
| no_defect | — | Clean fabric; needed to measure false alarms. |

Severity and points are **not** labels: they come from the versioned quality rules (UC-11),
using the defect type and its size.
