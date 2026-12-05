# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/) (pre-1.0: breaking changes bump the minor).

## [0.4.0] - 2026-12-05

### Added

- Each extra, `all` and the image install the sources' feature releases, so the host serves
  139 read and 25 write tools where 0.3.0 served 114 and 19. xippios-comtrade 0.5.0 adds 8
  tools, xippios-x 0.4.0 6, xippios-google-mail 0.4.0 4 read and 6 write, xippios-eurostat
  0.5.0 3, xippios-usda-esmis 0.4.1 2, xippios-usda-nass 0.5.0 and xippios-usda-wasde 0.3.1
  one each, and xippios-faostat 0.4.0 three in place of the three that leave. With
  xippios-comtrade 0.5.0, `comtrade_get_data` takes up to 24 periods, where it took 12, sent
  in calls of 12 with at most 5 requests in all, as `xippios-comtrade-mcp` serves it without
  `--split-periods`.
  (https://github.com/xippios/xippios-mcp/issues/61)

### Changed

- The image is built on `python:3.12-slim` and uv 0.13.13 as their registries named them on
  2026-12-05, where the image of 0.3.0 was built on those of 2026-10-28 and uv 0.13.6. Each
  release now takes the newest digests of both bases, or says why it keeps the old ones.
  (https://github.com/xippios/xippios-mcp/issues/59)

### Breaking

- `faostat_list_areas`, `faostat_list_elements` and `faostat_list_items` leave with
  xippios-faostat 0.4.0, whose `faostat_list_codes` takes their place, so a config whose
  `include` or `exclude` names `list_areas`, `list_elements` or `list_items` for `faostat`
  stops the host with exit status 2. The changelogs of xippios-cashctrl 0.7.0,
  xippios-comtrade 0.5.0, xippios-eurostat 0.5.0, xippios-faostat 0.4.0, xippios-google-mail
  0.4.0, xippios-usda-esr 0.5.0, xippios-usda-nass 0.5.0, xippios-usda-psd 0.6.0 and xippios-x
  0.4.0 hold a `Breaking` group at their tags, while those of xippios-usda-esmis 0.4.1,
  xippios-usda-gats 0.4.1 and xippios-usda-wasde 0.3.1 hold none, and those three refuse
  nothing they answered before. The nine groups refuse calls answered before, such as a
  `fiscal_period_id` that `list_fiscal_periods` lacks in cashctrl, a product code that its
  classification lacks in comtrade, `page_number` without `page_size` in faostat, more than 500
  recipients in google-mail, a `commodity_desc` that its list lacks in usda-nass, a series past
  the newest market year released in usda-psd and the posts of a protected user or a private
  List in x, and change answers, such as snake_case keys for cashctrl's bank accounts and
  allocations, a page with its token from google-mail's search, the empty list and a note for
  a market year without data in usda-esr and other errors for an unknown codelist or a filter
  that is no dimension in eurostat.
  (https://github.com/xippios/xippios-mcp/issues/60,
  https://github.com/xippios/xippios-mcp/issues/61,
  https://github.com/xippios/sdk-cashctrl/blob/v0.7.0/CHANGELOG.md,
  https://github.com/xippios/sdk-comtrade/blob/v0.5.0/CHANGELOG.md,
  https://github.com/xippios/sdk-eurostat/blob/v0.5.0/CHANGELOG.md,
  https://github.com/xippios/sdk-faostat/blob/v0.4.0/CHANGELOG.md,
  https://github.com/xippios/sdk-google-mail/blob/v0.4.0/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-esr/blob/v0.5.0/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-nass/blob/v0.5.0/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-psd/blob/v0.6.0/CHANGELOG.md,
  https://github.com/xippios/sdk-x/blob/v0.4.0/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-esmis/blob/v0.4.1/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-gats/blob/v0.4.1/CHANGELOG.md,
  https://github.com/xippios/sdk-usda-wasde/blob/v0.3.1/CHANGELOG.md,
  https://github.com/xippios/sdk-core/issues/657)

## [0.3.0] - 2026-12-03

### Added

- `xippios-mcp[comtrade]`, `[eurostat]`, `[google-mail]`, `[usda-esmis]`, `[usda-gats]`,
  `[usda-nass]`, `[usda-psd]`, `[usda-wasde]` and `[x]` install the nine sources of the family
  that 0.2.0 had no extra for, each from its first release on core 0.5, beside `[cashctrl]`,
  `[faostat]` and `[usda-esr]`, whose lower bounds stay. `all` installs the twelve, and so does
  the image, at the versions that `uv.lock` pins. Both servers of sdk-google-mail are held to
  loopback, so `--http` serves an `auth = "none"` endpoint that names `google-mail` or
  `google-mail:write`, a group among them, on a loopback `--host` only unless it sets
  `allow_remote = true`.
  (https://github.com/xippios/xippios-mcp/issues/55)

## [0.2.0] - 2026-12-02

### Added

- Each release publishes the host's image to the GitHub Container Registry, tagged with its
  version alone and no `latest`, so an operator pulls `ghcr.io/xippios/xippios-mcp:0.2.0`
  where 0.1.0 had the image built from a checkout. The image carries the labels
  `org.opencontainers.image.source`, `.version` and `.revision`, which name the repository,
  the version and the commit that the release tagged.
  (https://github.com/xippios/xippios-mcp/issues/38)
- The host serves sdk-faostat, sdk-cashctrl and sdk-usda-esr as their own servers serve them,
  which a test proves wherever they are installed beside it: each loads by its `build()`, and
  every endpoint of them lists the tools under the names and with the input schemas of the
  source's own server. A dated report under `docs/reports/` records a run of it on
  xippios-core 0.5.0 before its release, with one call of each source during which the run
  counted no request.
  (https://github.com/xippios/xippios-mcp/issues/28)

### Changed

- The refusals of a malformed `include` or `exclude` table give `count_data` as their example
  of a task name, where they gave `get_counts`. sdk-usda-nass 0.4.0, its first release on
  core 0.5, renamed that task with no alias, so a list that still names `get_counts` is
  refused as naming no task of `usda-nass`.
  (https://github.com/xippios/xippios-mcp/issues/44,
  https://github.com/xippios/sdk-usda-nass/pull/97)
- The refusal of a group that mixes read and write servers cites
  `sdk-core ADR-0026, decision 4`, where it cited `ADR-0026, decision 4`, which read as a
  record of the host's own. A bare `ADR-NNNN` names a record of the host's `docs/adr/` alone,
  in the code and its messages.
  (https://github.com/xippios/xippios-mcp/issues/18)
- The host is a render of sdk-template v0.5.0's general shape, where 0.1.0 was scaffolded by
  hand, so a template release reaches it by `copier update`: its CI, release train, changelog
  fragments under `changelog/`, decision records under `docs/adr/` with their index, dated
  reports under `docs/reports/`, the organization's checks and `/release-prep` are the
  template's, and the image builds in a workflow of the host's own, `docker.yml`. The README
  lists the documents the host follows under `## Documents` and says what each workflow does
  under `## Workflows`, and `.claude/settings.json` allows no push, no pull request and no
  merge. The host depends on `xippios-core[mcp]~=0.5.0`, is updated to sdk-template v0.5.0
  and applies conventions 1.30.
  (https://github.com/xippios/sdk-template/releases/tag/v0.5.0,
  https://github.com/xippios/xippios-mcp/issues/16,
  https://github.com/xippios/xippios-mcp/issues/25)
- `.github/CODEOWNERS` gives the workflows, the agent instructions in `CLAUDE.md` and
  `.claude/`, and `pyproject.toml` an owner, so a change to them needs the owner's review.
  (https://github.com/xippios/xippios-mcp/pull/12)

### Removed

- The workflow `gates.yml` is gone: it called two checks of a repository that no longer
  exists and failed at its start on every pull request. `conventions.yml` and
  `adr-index.yml` call the organization's checks in its place, the `ci` check accepts a
  fragment under `changelog/` as the entry, and the pull request template asks what a change
  was checked against.
  (https://github.com/xippios/xippios-mcp/issues/13,
  https://github.com/xippios/xippios-mcp/issues/15)

### Breaking

- `xippios-mcp[faostat]`, `[cashctrl]` and `[usda-esr]` install the three sources that proved
  xippios-core 0.5.0 with the host, each from its first release on core 0.5 (`>=0.3.0`,
  `>=0.6.0` and `>=0.4.0`), and `all` installs the three, where 0.1.0 named nine extras on
  core 0.3: `comtrade`, `eurostat`, `usda-esmis`, `usda-gats`, `usda-nass` and `usda-psd`
  have no extra until the next release lists all twelve sources. The image installs `all`
  from `uv.lock` and serves the three. sdk-usda-esr brings `xippios-usda-fas` as its
  dependency, of which the host serves nothing.
  (https://github.com/xippios/xippios-mcp/issues/32)
- A call over a source's own MCP ceiling is refused through the host, where 0.1.0 served it:
  an endpoint applies each package's option hooks with the defaults that the package's entry
  point parses from an empty command line, so a `usda-nass` split of a twelfth year and a
  `usda-gats` series of a 25th month are refused, where 0.1.0 served the 20 years and 60
  months of their Python APIs. An endpoint of one package shows that package's instructions
  and version with an include or exclude list too, and a group's instructions give each
  package's own under a heading of its slug. A hook that refuses its defaults stops the host
  with exit status 2, naming the file, the endpoint and the package.
  (ADR-0001, https://github.com/xippios/xippios-mcp/issues/27,
  https://github.com/xippios/sdk-core/issues/485)
- The host adopts xippios-core 0.5.0 (`~=0.5.0`) and applies conventions 1.30, and serves
  each package from its tool set, `<path>.mcp.build()` or `mcp_write.build()` for
  `<slug>:write`, so it serves the sources released on core 0.5 and none before. Every
  endpoint builds a server of its own, one package alone with the package's instructions
  and version, and an `auth = "none"` endpoint whose package writes or holds its read
  server to loopback is served on loopback unless `allow_remote = true`. An installed package whose slug is lower-case letters and
  digits joined by hyphens is served, and in a group one source's key name no longer turns
  another source's data into `REDACTED`.
  (ADR-0001, https://github.com/xippios/sdk-core/issues/476,
  https://github.com/xippios/sdk-core/issues/485)

## [0.1.0] - 2026-10-29

The first release of xippios-mcp, the self-hosted MCP host of the xippios SDK family. It
serves the MCP tools of the family's packages from one process, by endpoint and group:
an endpoint serves one package's own server, or a server the host builds from one or
several packages' tools, never read and write tools together. It runs on stdio, or on
streamable HTTP, each endpoint with its own bearer token or none, and a Docker image
built from the repository serves it from a container.

### Added

- The scaffold, by hand from [sdk-template](https://github.com/xippios/sdk-template)
  v0.3.0: the package `xippios.mcp` on `xippios-core[mcp]` 0.3, the `xippios-mcp` entry
  point with `--config`, the host's package checks, CI, and the release workflow, in
  which the merge of a release pull request tags the version and publishes it to PyPI.
- One extra per source package, each with a lower bound and no upper bound, so that the
  host installs every package at its latest release, and `all` their union: `cashctrl`
  (`xippios-cashctrl>=0.3.0`), `comtrade` (`xippios-comtrade>=0.2.0`), `eurostat`
  (`xippios-eurostat>=0.2.0`), `faostat` (`xippios-faostat>=0.1.0`), `usda-esmis`
  (`xippios-usda-esmis>=0.2.0`), `usda-esr` (`xippios-usda-esr>=0.2.0`), `usda-gats`
  (`xippios-usda-gats>=0.2.0`), `usda-nass` (`xippios-usda-nass>=0.2.0`) and `usda-psd`
  (`xippios-usda-psd>=0.3.0`). `xippios-usda-wasde` joins in a later release, once its
  0.2.0 ships: its 0.1.1 needs `xippios-usda-esmis` below 0.2, so it does not install
  beside the other nine.
- The config, its startup checks and the mount: `xippios-mcp --config <path>` reads a
  TOML file of `[endpoints.<name>]` tables, checks every key, builds each endpoint's
  server and prints one line per endpoint; a refusal names the file, the endpoint and
  the key and exits with status 2. One package without a list serves the package's own
  server; a group or an endpoint with an `include` or `exclude` list is a server the
  host builds, named `xippios-<endpoint>`, with the packages' tools under their own
  names and their result caps. Read and write never share an endpoint, a list names
  exact task names, and `token_env` names a variable ending in `_TOKEN`. A sample config
  is in `docs/host.example.toml`.
- The transports and the bearer: `--stdio <endpoint>` serves one endpoint on stdio,
  without auth, and `--http` serves every endpoint at `/<name>/mcp` from one process on
  `--host` (default `127.0.0.1`) and `--port` (default 8000). An endpoint with
  `auth = "bearer"` answers a missing or wrong token with `401` and
  `WWW-Authenticate: Bearer realm="xippios-mcp"`; the token is read once from the
  variable `token_env` names, and an unset or empty one, or one with leading or trailing
  whitespace, stops the host with exit status 2. An `auth = "none"` write endpoint is
  served on a loopback host only, unless it sets `allow_remote = true`; a package's own
  server serves one HTTP endpoint; and an optional `[http]` table names the `Host` and
  `Origin` values accepted behind a reverse proxy.
- The Docker image: `docker build -t xippios-mcp .` installs this checkout with
  `uv.lock`, every package of `all`, on `python:3.12-slim` and uv 0.13.6, both pinned by
  digest. It runs as the non-root user `xippios`, reads the config the operator mounts
  at `/etc/xippios-mcp/host.toml`, serves `--http` on `0.0.0.0:8000`, and takes every
  token from the environment by name. CI builds the image and runs `--help` in a
  `docker` job that the `ci` check requires; no image is published to a registry.
