"""The twelve sources of the host's extras, each served from the release that the lock pins.

The run installs them, ``uv sync --all-extras`` as CI runs it, and the first test fails where
one is missing, so CI never skips the rest. Every other test runs where the sources it names
are installed and skips where one is not, so a run on the invented sources of ``tests/example``
alone fails that one test, passes the two that read the README and the manifest alone, and
skips the rest. A source loads by its ``build()``, and every endpoint the host builds of it
lists its tools under the names and with the input schemas of the source's own ``server``, both
reached through ``mcp.Client`` in-process, as a client reaches them. Each call is one that the
source answers or refuses before any request: it runs inside a recorder that counts the requests
reaching httpcore's connection pools and the audit events of CPython's ``socket`` module, and
the test asserts that it counted none. The README's table of the extras is held against the
manifest and the tool sets installed. The report of 2026-11-25 under ``docs/reports/`` records
the first run of this module, over three of the sources before their releases.
"""

import json
import os
import re
import socket
import sys
import tomllib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cache
from importlib import import_module
from importlib.metadata import metadata, version
from importlib.util import find_spec
from itertools import takewhile
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from mcp import Client
from mcp.server.mcpserver import MCPServer
from packaging.requirements import Requirement
from xippios.core import ConfigError, tool_name
from xippios.core.mcp import ToolSet
from xippios.core.testing import mcp_call_text

from xippios.mcp.cli import main
from xippios.mcp.config import PackageRef, load_config
from xippios.mcp.packages import import_path, load_package
from xippios.mcp.servers import Built, build_endpoint

SOURCES = (
    "cashctrl",
    "comtrade",
    "eurostat",
    "faostat",
    "google-mail",
    "usda-esmis",
    "usda-esr",
    "usda-gats",
    "usda-nass",
    "usda-psd",
    "usda-wasde",
    "x",
)
"""The slugs of the family's sources, each an extra of the host."""
WRITERS = ("cashctrl", "google-mail")
"""The sources with a write server beside their read one."""
TOOL_SETS = (
    *(PackageRef(slug) for slug in SOURCES),
    *(PackageRef(slug, write=True) for slug in WRITERS),
)
"""Each tool set of the sources: the twelve read ones and the two write ones."""
HELD = {"cashctrl:write", "google-mail", "google-mail:write"}
"""The tool sets held to loopback: the write ones, and sdk-google-mail's read one."""

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "docs" / "host.example.toml"
"""The README's sample config."""


def _endpoint(ref: PackageRef) -> str:
    """The endpoint of ``ENDPOINTS`` that serves ``ref`` alone."""
    return f"{ref.slug}-write" if ref.write else ref.slug


GROUPS = {
    "agriculture": (PackageRef("faostat"), PackageRef("usda-esr")),
    "every-read": tuple(ref for ref in TOOL_SETS if not ref.write),
    "every-write": tuple(ref for ref in TOOL_SETS if ref.write),
}
"""The groups: two read tool sets, every read one and both write ones."""
ENDPOINTS = {_endpoint(ref): (ref,) for ref in TOOL_SETS} | GROUPS
"""The config of the tests, each endpoint by its packages: one for each tool set, and the groups."""

_SOCKET_EVENTS = frozenset(
    {
        "socket.connect",
        "socket.getaddrinfo",
        "socket.gethostbyname",
        "socket.sendmsg",
        "socket.sendto",
    }
)
"""The audit events of a connection opened, a name resolved or a datagram sent."""
_RECORDING: list[list[str]] = []
"""The socket events of the recorder that runs, if one does."""


def _installed(slug: str) -> bool:
    try:
        return find_spec(import_path(slug)) is not None
    except ModuleNotFoundError:  # a parent of a nested path, xippios.usda say, is missing
        return False


def _needs(*slugs: str) -> pytest.MarkDecorator:
    """Skip the test unless every source of ``slugs`` is installed beside the host."""
    missing = [slug for slug in slugs if not _installed(slug)]
    return pytest.mark.skipif(bool(missing), reason=f"not installed: {', '.join(missing)}")


REFS = [pytest.param(ref, id=str(ref), marks=_needs(ref.slug)) for ref in TOOL_SETS]


def _adapter(ref: PackageRef) -> Any:
    """The source's own ``mcp`` module, or ``mcp_write`` for ``<slug>:write``."""
    return import_module(f"{import_path(ref.slug)}.{'mcp_write' if ref.write else 'mcp'}")


def _own(ref: PackageRef) -> MCPServer:
    """The source's own ``server``, the one its entry point serves."""
    server: MCPServer = _adapter(ref).server
    return server


async def _schemas(server: MCPServer) -> dict[str, dict[str, Any]]:
    """The tools that ``server`` lists, by name in its order, each with its input schema."""
    async with Client(server) as client:
        listed = await client.list_tools()
    return {tool.name: tool.input_schema for tool in listed.tools}


def _config(tmp_path: Path) -> Path:
    """``ENDPOINTS`` as the host's config, every endpoint without authentication."""
    path = tmp_path / "host.toml"
    tables = [
        f'[endpoints.{name}]\nauth = "none"\npackages = {json.dumps(list(map(str, refs)))}\n'
        for name, refs in ENDPOINTS.items()
    ]
    path.write_text("\n".join(tables), encoding="utf-8")
    return path


def _build(tmp_path: Path, name: str) -> Built:
    return build_endpoint(load_config(_config(tmp_path)).endpoints[name])


def _without_variables(slug: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove every variable that the source's ``ENV_VARS`` names, a pattern's by its form.

    Only the names are read: a key is removed where one is set, and never read.
    """
    for entry in _adapter(PackageRef(slug)).ENV_VARS:
        form = re.sub(r"<[A-Z]+>", "[A-Z0-9_]+", re.escape(entry.name_or_pattern))
        for name in [name for name in os.environ if re.fullmatch(form, name)]:
            monkeypatch.delenv(name)


def _audit(event: str, args: tuple[Any, ...]) -> None:
    if _RECORDING and event in _SOCKET_EVENTS:
        _RECORDING[-1].append(event)


@cache
def _hooked() -> None:
    """Add the audit hook, once: Python offers no way to remove one."""
    sys.addaudithook(_audit)


@dataclass
class Sent:
    """What a recorded block handed over, by the two means the recorder counts.

    Attributes:
        requests: The requests that reached httpcore's connection pools, where httpx's
            default transports hand a request over; respx answers each without sending it.
        sockets: The audit events that CPython's ``socket`` module raised for a connection,
            a lookup or a datagram, e.g. ``["socket.getaddrinfo"]``.
    """

    requests: int = 0
    sockets: list[str] = field(default_factory=list)


@contextmanager
def _recorded() -> Iterator[Sent]:
    """Count what the block hands over: at httpcore's pools by respx, and the socket events."""
    _hooked()
    sent = Sent()
    with respx.mock(assert_all_mocked=False) as router:
        _RECORDING.append(sent.sockets)
        try:
            yield sent
        finally:
            _RECORDING.pop()
            sent.requests = router.calls.call_count


def test_the_run_installs_every_source_of_the_extras() -> None:
    """The host's extras are the twelve sources, and the run installs each of them."""
    extras = metadata("xippios-mcp").get_all("Provides-Extra") or []
    assert sorted(extra for extra in extras if extra != "all") == sorted(SOURCES)
    missing = [slug for slug in SOURCES if not _installed(slug)]
    assert missing == [], "uv sync --all-extras installs xippios-mcp[all]"


@pytest.mark.skipif(
    not any(_installed(slug) for slug in SOURCES), reason="no source of the extras is installed"
)
def test_the_recorder_counts_a_request_and_a_lookup() -> None:
    """The zeros of the calls below count: a request and a lookup are recorded here."""
    with _recorded() as sent:
        httpx.get("https://example.invalid/")  # answered by respx, never sent
        socket.getaddrinfo("127.0.0.1", 443)  # a numeric host: no resolver is asked
    assert (sent.requests, sent.sockets) == (1, ["socket.getaddrinfo"])


# Each tool set by its build(), and an endpoint of it as the source's own server lists it.


@pytest.mark.parametrize("ref", REFS)
def test_a_source_loads_by_its_build(ref: PackageRef) -> None:
    package = load_package(ref)
    assert isinstance(package.tool_set, ToolSet)
    assert package.tool_set.read_only is not ref.write
    own: ToolSet = _adapter(ref).build()
    assert package.tools == tuple(tool_name(own.source, fn) for fn in own.tasks)


@pytest.mark.anyio
@pytest.mark.parametrize("ref", REFS)
async def test_an_endpoint_lists_the_tools_of_the_sources_own_server(
    ref: PackageRef, tmp_path: Path
) -> None:
    built = _build(tmp_path, _endpoint(ref))
    own = _own(ref)
    assert built.server is not own
    assert (built.server.name, built.server.version, built.server.instructions) == (
        own.name,
        own.version,
        own.instructions,
    )
    assert (built.write, built.held) == (ref.write, str(ref) in HELD)
    ours, theirs = await _schemas(built.server), await _schemas(own)
    assert list(ours) == list(theirs)
    assert ours == theirs
    assert list(ours) == list(built.tools)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "name",
    [
        pytest.param(name, marks=_needs(*(ref.slug for ref in refs)))
        for name, refs in GROUPS.items()
    ],
)
async def test_a_group_lists_every_tool_of_its_packages(name: str, tmp_path: Path) -> None:
    """In the packages' order, no tool name twice, and held to loopback with one that is."""
    refs = GROUPS[name]
    own = [_own(ref) for ref in refs]
    built = _build(tmp_path, name)
    write, held = refs[0].write, any(str(ref) in HELD for ref in refs)
    assert (built.server.name, built.write, built.held) == (f"xippios-{name}", write, held)
    theirs = [tool for server in own for tool in (await _schemas(server)).items()]
    ours = await _schemas(built.server)
    assert list(ours.items()) == theirs
    assert list(ours) == list(built.tools)
    instructions = built.server.instructions or ""
    assert instructions.startswith(
        f"The xippios-mcp endpoint {name} serves {len(theirs)} "
        f"{'write' if write else 'read-only'} tools of {refs[0].slug} "
    )
    assert instructions.endswith(
        "".join(
            f"\n\n## {ref.slug}\n\n{server.instructions}"
            for ref, server in zip(refs, own, strict=True)
        )
    )


@pytest.mark.anyio
@_needs(*SOURCES)
async def test_the_list_mode_prints_each_endpoint_with_its_tool_count(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    count = {ref: len(await _schemas(_own(ref))) for ref in TOOL_SETS}
    main(["--config", str(_config(tmp_path))])
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.splitlines() == [
        f"{name}: {'write' if refs[0].write else 'read'}, {sum(count[ref] for ref in refs)} "
        f"tools of {', '.join(ref.slug for ref in refs)}"
        for name, refs in ENDPOINTS.items()
    ]


@_needs("faostat", "usda-esr", "cashctrl")
def test_the_sample_config_builds_from_the_extras(capsys: pytest.CaptureFixture[str]) -> None:
    """The README's sample, ``docs/host.example.toml``, names sources of the extras alone.

    So an operator who installs ``xippios-mcp[all]`` checks it as the README says, and it
    builds every endpoint.
    """
    endpoints = load_config(SAMPLE).endpoints.values()
    assert {ref.slug for endpoint in endpoints for ref in endpoint.packages} <= set(SOURCES)
    main(["--config", str(SAMPLE)])
    captured = capsys.readouterr()
    assert captured.err == ""
    assert [line.partition(",")[0] for line in captured.out.splitlines()] == [
        "agriculture: read",
        "accounting-write: write",
    ]


@_needs("usda-esr")
def test_an_endpoint_of_the_shared_package_is_refused(tmp_path: Path) -> None:
    """``xippios-usda-fas`` comes as a dependency and runs no server, so the host serves none."""
    assert _installed("usda-fas")
    path = tmp_path / "host.toml"
    path.write_text('[endpoints.fas]\npackages = ["usda-fas"]\nauth = "none"\n', encoding="utf-8")
    with pytest.raises(ConfigError) as refused:
        build_endpoint(load_config(path).endpoints["fas"])
    assert str(refused.value).endswith(
        "endpoints.fas.packages: usda-fas: xippios.usda.fas has no xippios.usda.fas.mcp, "
        "the module of a source's MCP server"
    )


# The README's table of the extras, a row for each.

TABLE = ["Extra", "Distribution", "Lower bound", "Servers", "Tools"]


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip("|").split("|")]


def _readme() -> str:
    return (ROOT / "README.md").read_text(encoding="utf-8")


def _table() -> dict[str, list[str]]:
    """The rows of the README's table by the extra, each the cells after it."""
    lines = _readme().splitlines()
    [head] = [number for number, line in enumerate(lines) if _cells(line) == TABLE]
    rows = [_cells(line) for line in takewhile(lambda line: line[:1] == "|", lines[head + 2 :])]
    table = {extra.strip("`"): cells for extra, *cells in rows}
    assert len(table) == len(rows)
    return table


@cache
def _extras() -> dict[str, Requirement]:
    """The manifest's extras but ``all``, each by the one package it installs."""
    with (ROOT / "pyproject.toml").open("rb") as file:
        extras: dict[str, list[str]] = tomllib.load(file)["project"]["optional-dependencies"]
    return {extra: Requirement(specs[0]) for extra, specs in extras.items() if extra != "all"}


def test_the_readmes_table_has_one_row_for_each_extra() -> None:
    assert list(_table()) == list(_extras())


@pytest.mark.parametrize("slug", [pytest.param(slug, marks=_needs(slug)) for slug in SOURCES])
def test_a_row_of_the_readmes_table_is_its_extra_and_its_tool_sets(slug: str) -> None:
    """The bound is the manifest's, and the servers are those of the release installed.

    A row counts the tools of the release at its lower bound, which a later release may add
    to, so the count is compared where the lock holds that release: it was right when the
    bound was set, and a later lock leaves it so.
    """
    distribution, bound, servers, tools = _table()[slug]
    requirement = _extras()[slug]
    assert (distribution, bound) == (f"`{requirement.name}`", f"`{requirement.specifier}`")
    read = len(load_package(PackageRef(slug)).tools)
    writes = find_spec(f"{import_path(slug)}.mcp_write") is not None
    assert writes is (slug in WRITERS)
    assert servers == ("read and write" if writes else "read")
    if str(requirement.specifier) == f">={version(requirement.name)}":
        write = len(load_package(PackageRef(slug, write=True)).tools) if writes else 0
        assert tools == (f"{read} read, {write} write" if writes else f"{read}")


def test_the_readme_counts_the_tools_of_a_group_of_every_read_tool_set() -> None:
    """The sum of the table's read counts, so the sentence moves with the rows."""
    sentence = r"A group of the twelve read tool sets lists (\d+) tools, so an endpoint "
    [stated] = re.findall(sentence, " ".join(_readme().split()))
    assert int(stated) == sum(int(tools.partition(" ")[0]) for *_, tools in _table().values())


# One call for each source, with nothing counted: an answer from a table the package carries,
# or a refusal before any request, with none of the source's variables set. sdk-x's answers are
# billed, sdk-google-mail's are a mailbox's, and sdk-faostat carries no table from 0.4.0 on, so
# each of the three refuses its call.


@dataclass(frozen=True)
class Answered:
    """A call that the source answers from a table it carries.

    Attributes:
        tool: The tool called.
        arguments: Its arguments; a ``search`` keeps ``row`` alone.
        endpoint: The answer's ``meta.endpoint``, the operation that the table copies.
        row: A row of the answer, whole, whose fields are every row's.
    """

    tool: str
    arguments: dict[str, Any]
    endpoint: str
    row: dict[str, Any] | str


@dataclass(frozen=True)
class Refused:
    """A call that the source refuses with ``InvalidRequestError`` before any request.

    Attributes:
        tool: The tool called.
        arguments: Its arguments, e.g. a tenant that no variable declares.
        says: What the refusal opens with, after the error's class.
    """

    tool: str
    arguments: dict[str, Any]
    says: str


CALLS: dict[str, Answered | Refused] = {
    "cashctrl": Refused(
        "cashctrl_list_currencies", {"org": "demo"}, "unknown tenant 'demo'; no tenant is "
    ),
    "comtrade": Answered(
        "comtrade_list_codes",
        {"param": "flowCode"},
        "files/v1/app/reference/tradeRegimes.json",
        {"flow_code": "X", "text": "Export"},
    ),
    "eurostat": Answered(
        "eurostat_list_codes",
        {"codelist": "geo", "search": "austria"},
        "sdmx/2.1/codelist/ESTAT/GEO",
        {"code": "AT", "label": "Austria"},
    ),
    "faostat": Refused(
        "faostat_get_data",
        {"domain_code": "QCL", "area": "79", "page_number": 2},
        "page_number=2 pages nothing without page_size, ",
    ),
    "google-mail": Refused(
        "google_mail_list_labels", {"account": "demo"}, "unknown tenant 'demo'; no tenant is "
    ),
    "usda-esmis": Answered(
        "usda_esmis_list_publications",
        {"search": "wasde"},
        "esmis_api_publication_findAll",
        {
            "id": "1659",
            "identifier": ["wasde"],
            "title": "World Agricultural Supply and Demand Estimates",
            "agency_acronym": ["WAOB"],
            "publication_agency_export_1": None,
            "frequency": "Monthly",
            "status": "Active",
            "resource_type": "Report",
        },
    ),
    "usda-esr": Answered(
        "usda_esr_list_regions",
        {},
        "ESRData_GetRegions",
        {"region_id": 11, "region_name": "WESTERN HEMISPHERE"},
    ),
    "usda-gats": Answered(
        "usda_gats_list_regions",
        {},
        "GATSData_GetRegions",
        {"region_code": "R05", "region_name": "North America"},
    ),
    "usda-nass": Answered(
        "usda_nass_list_param_values", {"param": "sector_desc"}, "get_param_values", "CROPS"
    ),
    "usda-psd": Answered(
        "usda_psd_list_regions",
        {},
        "PSDData_GetRegions",
        {"region_code": "R01", "region_name": "North America"},
    ),
    "usda-wasde": Refused(
        "usda_wasde_list_tables", {"year": 2010, "month": 6}, "2010-06 is before July 2010, "
    ),
    "x": Refused("x_get_users", {"usernames": ["@USDA"]}, "usernames: '@USDA' does not match "),
}
"""Each source's call."""

CEILINGS = {
    "comtrade": Refused(
        "comtrade_get_data",
        {
            "type_code": "C",
            "freq_code": "M",
            "cl_code": "HS",
            # 25 months, 2022-01 to 2024-01; "TOTAL" fetches no classification file.
            "period": [f"{year}{month:02}" for year in (2022, 2023) for month in range(1, 13)]
            + ["202401"],
            "cmd_code": "TOTAL",
            "flow_code": "X",
        },
        "25 periods asked; one call fetches at most 24 periods, ",
    ),
    "usda-gats": Refused(
        "usda_gats_get_census_export_series",
        {
            "partner_code": "CH",
            "start_year": 2022,
            "start_month": 1,
            "end_year": 2024,
            "end_month": 1,
        },
        "2022-01 to 2024-01 is 25 months; one call fetches at most 24 months, ",
    ),
    "usda-nass": Refused(
        "usda_nass_get_data",
        {
            "filters": {"commodity_desc": "CORN", "year__GE": 2012, "year__LE": 2023},
            "split_by_year": True,
        },
        "split_by_year from 2012 to 2023 is 12 years; one call fetches at most 11 years, ",
    ),
    "usda-psd": Refused(
        "usda_psd_get_time_series",
        {
            "commodity_code": "0410000",
            "country_code": "US",
            "start_year": 2000,
            "end_year": 2024,
        },
        "2000 to 2024 is 25 market years; one call fetches at most 24 market years, ",
    ),
}
"""The sources whose MCP server starts with a ceiling of its own, each with a call just over it."""


async def _recorded_call(
    tmp_path: Path,
    slug: str,
    call: Answered | Refused,
    record_property: Callable[[str, object], None],
) -> str:
    """Make ``call`` inside the recorder, assert that it counted nothing, and return its text.

    The text is kept as the test's property ``answer``, which ``--junitxml`` writes, so a
    run records what each call answered.
    """
    built = _build(tmp_path, slug)
    with _recorded() as sent:
        text = await mcp_call_text(built.server, call.tool, call.arguments)
    record_property("answer", text)
    assert (sent.requests, sent.sockets) == (0, [])
    return text


def _fields(row: dict[str, Any] | str) -> list[str]:
    """A row's field names, none for a plain value."""
    return list(row) if isinstance(row, dict) else []


@pytest.mark.anyio
@pytest.mark.parametrize("slug", [pytest.param(slug, marks=_needs(slug)) for slug in SOURCES])
async def test_a_source_answers_or_refuses_a_call_before_any_request(
    slug: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    record_property: Callable[[str, object], None],
) -> None:
    _without_variables(slug, monkeypatch)
    call = CALLS[slug]
    text = await _recorded_call(tmp_path, slug, call, record_property)
    if isinstance(call, Refused):
        assert text.startswith(f"error: InvalidRequestError: {call.says}"), text
        assert text.endswith("Nothing was sent."), text
        return
    assert not text.startswith("error:"), text
    answer = json.loads(text)
    rows, meta = answer["data"], answer["meta"]
    assert call.row in rows
    assert all(_fields(row) == _fields(call.row) for row in rows)
    if "search" in call.arguments:
        assert rows == [call.row]
    assert (meta["source"], meta["endpoint"]) == (slug, call.endpoint)


@_needs(*SOURCES)
def test_the_readme_names_the_sources_with_a_ceiling() -> None:
    """The heading of its section names each source whose tool set has an option hook."""
    hooked = {ref.slug for ref in TOOL_SETS if load_package(ref).tool_set.apply_options}
    [heading] = re.findall(r"^### The ceilings of (.+)$", _readme(), re.MULTILINE)
    assert hooked == set(re.split(", | and ", heading)) == set(CEILINGS)


@pytest.mark.anyio
@pytest.mark.parametrize("slug", [pytest.param(slug, marks=_needs(slug)) for slug in CEILINGS])
async def test_a_call_over_a_sources_mcp_ceiling_is_refused_before_any_request(
    slug: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    record_property: Callable[[str, object], None],
) -> None:
    """The ceilings that the README states, each the default of the source's entry point."""
    _without_variables(slug, monkeypatch)
    call = CEILINGS[slug]
    text = await _recorded_call(tmp_path, slug, call, record_property)
    assert text.startswith(f"error: InvalidRequestError: {call.says}"), text
    assert "Nothing was sent." in text, text
