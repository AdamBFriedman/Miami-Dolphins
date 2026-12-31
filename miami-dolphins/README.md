# Miami Dolphins roster archive

Browse Miami Dolphins season rosters from 1966 onward. A season includes players
listed at different times during that year, not necessarily a single game-day
roster. First- and second-team filters are available where depth charts exist,
starting in 2001. They use the latest regular-season chart containing both teams
where possible; the displayed week or date identifies the snapshot. Depth
charts and rosters can be incomplete. The original player photos are used for
matching players in 2021; other cards use initials.

## Development

Use Node.js 24 (`nvm use`) and Python 3:

```sh
npm ci
npm run serve
```

Run `npm run lint`, `python3 -m unittest discover -s tests -p 'test_*.py'`,
`npm run build`, and `npm test` to validate changes. The browser tests first
require `npx playwright install chromium`.

## Roster updates

The site includes a snapshot and attempts to load a newer one from this
repository's `roster-data` branch. If it cannot, the included snapshot remains
available and the page reports that live updates are unavailable.

The scheduled GitHub Actions workflow refreshes the current and previous seasons
weekly and writes data only to the `roster-data` branch. A newly published season
is added automatically. To refresh all seasons locally, run:

```sh
npm run update-rosters
```

Use `python3 scripts/update_rosters.py --recent` to refresh only the current
and previous seasons, or `--from-year 2001` to refresh from a particular year.
The workflow requires GitHub Actions write permission for repository contents.

Dependabot checks npm packages and GitHub Actions weekly. Its pull requests,
including major-version updates, are set to merge automatically after the
required CI check passes.

## Data attribution

Roster and depth chart data are adapted from
[nflverse/nflverse-data](https://github.com/nflverse/nflverse-data).
Schedules are maintained by [Lee Sharpe / nflverse](https://github.com/nflverse/nfldata).
The data is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
