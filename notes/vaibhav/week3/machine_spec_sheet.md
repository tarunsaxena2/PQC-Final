# Machine spec sheet (Vaibhav, timing machine candidate)

| Item | Value |
|---|---|
| date | 2026-12-05 13:03:57 |
| python | 3.14.5 |
| platform | Windows-11-10.0.26300-SP0 |
| cpu | 12th Gen Intel(R) Core(TM) i5-12450H |
| cores_physical | 8 |
| cores_logical | 12 |
| ram_gib | 15.73 |
| cryptography | 50.0.2 |
| numpy | 2.5.5 |
| scipy | 1.18.1 |
| psutil | 7.2.2 |
| liboqs_python | 0.16.0.2 |
| liboqs | True |
| liboqs_version | 0.16.0 |
| backend_filter | n/a |
| mem_mode | isolated |
| power_plan | Balanced |

## Pre-flight check
- WARNING: power plan is 'Balanced', not High performance
- WARNING: laptop is running on battery

## Manual steps before a timing window
- [ ] Plug in the charger (no battery power).
- [ ] Set the Windows power plan to High performance (Control Panel > Power Options).
- [ ] Close browsers, chat apps, editors and anything else running.
- [ ] Pause Windows Update (Settings > Windows Update > Pause for 1 week).
- [ ] Pause Defender scans: Windows Security > Virus & threat protection > Manage settings > Real-time protection off for the window; turn it back on afterwards.
- [ ] Do not touch the laptop while a run is going; do not run E1, E2 and E4 at the same time.
