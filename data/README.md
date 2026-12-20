# Source data

The source file is not redistributed in this repo. IMF terms apply to
PortWatch data, so this repo carries the derived results, the method,
and the manifest, not a bulk copy of the source.

- Source: IMF PortWatch daily port activity (AIS derived estimates),
  aggregated to monthly sums by port.
- Source site: https://portwatch.imf.org/
- Attribution: Sources: Kpler; UN Global Platform; IMF PortWatch
  (portwatch.imf.org).
- Downloaded: 2026-12-15. Full detail, port list, row count and the
  SHA-256 checksum of the pinned local file are in `manifest.json`
  in this folder.
- Analysis window: complete years 2019 to 2025, 29 Nigerian ports and
  terminals, 84 months. The scripts filter to that window and assert
  the 29 by 84 panel before calculating.

To reproduce: save your monthly aggregate as
`data/nigeria_portwatch_monthly.csv` in this repo, or set the
`PORTWATCH_CSV` environment variable to its path, then run the two
scripts in `scripts/`. Expected columns include `port_name`, `year`,
`year_month`, `portcalls`, and the vessel type call columns
`portcalls_container`, `portcalls_dry_bulk`,
`portcalls_general_cargo`, `portcalls_roro` and `portcalls_tanker`.
