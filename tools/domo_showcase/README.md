# Domo showcase provisioning (scratch scripts, internal only)

These scripts built the Beacon objects in the Domo developer instance. They drive the signed-in
Chromium over CDP (port 9333) and call Domo's internal content APIs from inside that session, so they
carry no credentials. `desc.py` reads `DOMO_CLIENT_ID` and `DOMO_CLIENT_SECRET` from the environment.

- `meta.py` sets column descriptions and the AI Dictionary on each dataset.
- `desc.py` sets dataset descriptions through the public API.
- `build.py` tears down and rebuilds all five dashboards. Rebuilding deletes the cards the two
  card alerts and the Workspace point at, so recreate the alerts afterwards. Run it with no arguments.
- `patch_live.py` replaces the three KPI cards on the Live insight feed page in place.
- `shot.py`, `shotall.py` screenshot dashboards at 1920px (the fixed-width layout overflows at 1440px
  with the pinned sidebar).

Internal, undocumented Domo endpoints: expect them to change.
