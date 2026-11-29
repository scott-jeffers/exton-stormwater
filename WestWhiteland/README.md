# West Whiteland Stormwater

Independent, volunteer-built site about flooding and stormwater in West Whiteland Township: the Valley Creek flood model by storm, a stormwater project tracker, grants and funding, the Stormwater Task Force record, and homeowner guides. Live at https://scott-jeffers.github.io/exton-stormwater/WestWhiteland/

Curated facts live in `tools/storm.py` (every entry cites a source). `data/flood.json` and `img/flood/` are exported from the Valley Creek Flood Watch scenarios. `tools/build.py` writes the pages.

## Earlier notes

An independent, resident-built guide to West Whiteland Township (Exton, Chester County, PA):
services, meetings, budget, projects, maps, flood safety and live conditions — readable on any phone.

**Live:** https://scott-jeffers.github.io/exton-stormwater/WestWhiteland/

This is **not** the official township website. The official site is https://www.westwhiteland.org.

## Pages
| Page | What it shows |
|---|---|
| `index.html` | Right now (weather, NWS alerts, river level, next meeting), top tasks, live PennDOT traffic cameras |
| `services.html` | "How do I…" — ~55 resident tasks, searchable, each linking to the official page or form |
| `meetings.html` | Every agenda and set of minutes from the Agenda Center, filterable, plus an openness check |
| `money.html` | 2026 budget (charts + department table), other funds, the 2022–2032 capital plan, bids |
| `projects.html` | Development tracker, transportation and capital projects, on a map |
| `maps.html` | One map: Valley Creek flood model, FEMA zones, parks, stations, projects, cameras |
| `flooding.html` | What the township is doing on stormwater, Task Force meetings, homeowner step-by-step guides |
| `about.html` | History, numbers, how township government works, sources and photo credits |
| `updates.html` | Daily log of what changed on westwhiteland.org |

## Keeping it current
`tools/scrape.py` runs once a day from GitHub Actions (`.github/workflows/westwhiteland-sync.yml`), then
`tools/build.py` rebuilds every page. The crawler:
- obeys the township's robots.txt for its own user agent, including the 10-second crawl delay;
- records **facts and links only** (titles, addresses, dates, agenda/minutes/bid links) and a fingerprint
  of each page to detect changes. The township's Terms of Use don't permit copying site content, so page
  text is never stored or republished — readers are always sent to the official page.

Hand-curated facts (services list, budget figures, capital plan, development tracker) live in
`tools/content.py`, each with its source.

## Sources
West Whiteland Township (Agenda Center, 2026 Preliminary Budget, 2025 Planning & Zoning Annual Report),
U.S. Census Bureau, FEMA NFHL, USGS, National Weather Service, Open-Meteo, PennDOT cameras via Windy,
the volunteer Valley Creek HEC-RAS model, and Wikimedia Commons photos (credited on the About page).
