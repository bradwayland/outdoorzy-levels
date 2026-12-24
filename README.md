# outdoorzy-levels

Current lake levels and dam releases for U.S. Army Corps of Engineers reservoirs, refreshed every 3 hours
from the Corps' public [Access to Water](https://water.usace.army.mil/) service and used by
[outdoorzy.com](https://outdoorzy.com) lake pages.

`data/<district>.json` holds, for each dam: name, location, latest elevation, outflow, inflow, tailwater,
hydropower, the Corps' pool marks, and a 45-day daily history.

Data is provisional and comes from the U.S. Army Corps of Engineers. Always check official sources before
making safety decisions on the water.


`data/noaa.json` adds lakes the Corps doesn't run (TVA, utility and state reservoirs) from National Weather Service gauges listed in `data/nwps_gauges.json`, in the same format.
