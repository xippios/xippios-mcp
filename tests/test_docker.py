"""The host's image: the workflow ``docker.yml``, its three steps run against stubs, and its bases.

Its one job, ``docker``, builds the image, smoke-tests it and, for a release alone, publishes it
to ``ghcr.io/xippios/xippios-mcp`` under the manifest's version without a ``v`` (the
maintainer's decisions of 2026-11-26 and 2026-11-27,
https://github.com/xippios/xippios-mcp/issues/38 and
https://github.com/xippios/xippios-mcp/issues/42). Each step's script runs here under
``bash -e``, as the runner runs it, with ``docker``, ``gh``, ``git`` and ``curl`` replaced by
stubs that record their arguments, so no test builds an image or reaches a registry. The
``Dockerfile`` is read for the images it builds on, each pinned by digest under its tag and the
day the tag named it (https://github.com/xippios/xippios-mcp/issues/59).
"""

import os
import re
import subprocess
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from importlib.util import find_spec
from itertools import takewhile
from pathlib import Path

import pytest
from packaging.version import Version

from xippios.mcp.config import PackageRef, load_config
from xippios.mcp.packages import import_path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
DOCKER = WORKFLOWS / "docker.yml"
DOCKERFILE = ROOT / "Dockerfile"
PINNED = re.compile(
    r"(?P<repository>[a-z0-9][a-z0-9./-]*)(?::(?P<tag>\w[\w.-]*))?"
    r"@(?P<digest>sha256:[0-9a-f]{64})"
)
"""An image the build reads, by its digest: ``python:3.12-slim@sha256:…``."""
NOTED = re.compile(
    r"# (?P<repository>[a-z0-9][a-z0-9./-]*):(?P<tag>\w[\w.-]*), (?P<day>[0-9-]{10})\b"
)
"""The comment above it: ``# ghcr.io/astral-sh/uv:0.13.13, 2026-12-05``, the tag and its day."""
IMAGE = "ghcr.io/xippios/xippios-mcp"
SOURCE = "https://github.com/xippios/xippios-mcp"
LABEL = "org.opencontainers.image"
HEAD = "a" * 40
"""The commit that the stub of ``git`` names as the one checked out."""
OTHER = "b" * 40
RELEASE = {
    "EVENT": "workflow_run",
    "RUN_EVENT": "push",
    "RUN_ID": "7",
    "STUB_PUBLISH": "success",
    "STUB_TAGGED": HEAD,
}
"""A run after a push's run of Publish whose job ``publish`` succeeded, its tag on the commit."""

STUBS = {
    "docker": """printf 'docker\\t%s\\n' "$*" >> "$CALLS"
case "$1" in
  login) cat >> "$CALLS.stdin" ;;
  run) case "$*" in *--detach*) echo 0123 ;; esac ;;
esac
""",
    "gh": """printf 'gh\\t%s\\n' "$*" >> "$CALLS"
printf '%s\\n' "$STUB_PUBLISH"
""",
    "git": """printf 'git\\t%s\\n' "$*" >> "$CALLS"
case "$1" in
  rev-parse) echo "$STUB_HEAD" ;;
  ls-remote) if [ -n "$STUB_TAGGED" ]; then printf '%s\\t%s\\n' "$STUB_TAGGED" "$3"; fi ;;
esac
exit 0
""",
    "curl": """printf 'curl\\t%s\\n' "$*" >> "$CALLS"
while [ "$#" -gt 0 ]; do
  if [ "$1" = "--dump-header" ]; then headers="$2"; fi
  shift
done
printf 'HTTP/1.1 %s\\r\\n%s\\r\\n' "$STUB_STATUS" "$STUB_CHALLENGE" > "$headers"
printf '%s' "$STUB_STATUS"
""",
}
"""Each stub records its arguments, one call a line, joined by tabs."""


@dataclass(frozen=True)
class Step:
    condition: str | None
    env: dict[str, str]
    script: str


@dataclass(frozen=True)
class Ran:
    status: int
    stdout: str
    calls: list[list[str]]
    output: dict[str, str]
    stdin: str


def _step(name: str) -> Step:
    """The step ``name`` of the job: its ``if``, its ``env`` and its script, dedented."""
    lines = DOCKER.read_text(encoding="utf-8").splitlines()
    assert f"      - name: {name}" in lines, f"docker.yml has no step {name}"
    start = lines.index(f"      - name: {name}") + 1
    end = next(
        (
            n
            for n in range(start, len(lines))
            if lines[n].startswith("      - ") or (lines[n] and not lines[n].startswith(" " * 8))
        ),
        len(lines),
    )
    block = lines[start:end]
    run = block.index("        run: |")
    condition = next((line[12:] for line in block[:run] if line.startswith("        if: ")), None)
    env = dict(re.findall(r"^ {10}([A-Z][A-Z0-9_]*): (.+)$", "\n".join(block[:run]), re.M))
    return Step(condition, env, "".join(f"{line[10:]}\n" for line in block[run + 1 :]))


def _run(name: str, tmp_path: Path, **env: str) -> Ran:
    """Step ``name``'s script under ``bash -e`` in the checkout, its commands stubbed."""
    work = tmp_path / name
    stubs = work / "bin"
    stubs.mkdir(parents=True)
    for command, body in STUBS.items():
        stub = stubs / command
        stub.write_text(f"#!/bin/sh\nIFS='\t'\n{body}", encoding="utf-8")
        stub.chmod(0o755)
    script = work / "step.sh"
    script.write_text(_step(name).script, encoding="utf-8")
    calls, output, stdin = work / "calls", work / "output", work / "calls.stdin"
    calls.touch()
    output.touch()
    done = subprocess.run(
        ["bash", "-e", str(script)],
        cwd=ROOT,
        env={
            "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}",
            "CALLS": str(calls),
            "GITHUB_OUTPUT": str(output),
            "GITHUB_REPOSITORY": "xippios/xippios-mcp",
            "GITHUB_ACTOR": "a-maintainer",
            "RUNNER_TEMP": str(work),
            "STUB_HEAD": HEAD,
            "STUB_STATUS": "401",
            "STUB_CHALLENGE": 'www-authenticate: Bearer realm="xippios-mcp"',
            **env,
        },
        capture_output=True,
        text=True,
        check=False,
    )
    return Ran(
        status=done.returncode,
        stdout=done.stdout,
        calls=[line.split("\t") for line in calls.read_text(encoding="utf-8").splitlines()],
        output=dict(
            line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines() if line
        ),
        stdin=stdin.read_text(encoding="utf-8") if stdin.exists() else "",
    )


def _jobs(workflow: str) -> dict[str, str]:
    """Each job of a workflow by its key, the text of its block."""
    jobs: dict[str, list[str]] = {}
    for line in workflow.split("\njobs:\n", 1)[1].splitlines():
        if re.fullmatch(r"  [a-z][a-z0-9-]*:", line):
            jobs[line.strip()[:-1]] = []
        elif jobs:
            jobs[list(jobs)[-1]].append(line)
    return {key: "\n".join(lines) for key, lines in jobs.items()}


def _build(ran: Ran) -> list[str]:
    [build] = [call for call in ran.calls if call[:2] == ["docker", "build"]]
    return build


def _values(call: list[str], option: str) -> list[str]:
    return [call[n + 1] for n, arg in enumerate(call) if arg == option]


def _labels(call: list[str]) -> dict[str, str]:
    labels = _values(call, "--label")
    found = dict(label.split("=", 1) for label in labels)
    assert len(found) == len(labels)
    return found


@pytest.fixture(scope="module")
def version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as file:
        found: str = tomllib.load(file)["project"]["version"]
    return found


@pytest.mark.parametrize("started", ["push", "workflow_dispatch"])
def test_a_release_pushes_its_image_tagged_with_the_manifests_version(
    started: str, version: str, tmp_path: Path
) -> None:
    assert str(Version(version)) == version
    assert not version.startswith("v")
    built = _run("build", tmp_path, **{**RELEASE, "RUN_EVENT": started})
    assert built.status == 0, built.stdout
    jobs = '.jobs[] | select(.name == "publish") | .conclusion'
    assert ["gh", "api", "repos/xippios/xippios-mcp/actions/runs/7/jobs", "--jq", jobs] in (
        built.calls
    )
    assert ["git", "ls-remote", "origin", f"refs/tags/v{version}^{{}}"] in built.calls
    build = _build(built)
    assert _values(build, "--tag") == ["xippios-mcp:ci", f"{IMAGE}:{version}"]
    assert build[-1] == "."
    assert built.output == {"image": f"{IMAGE}:{version}"}

    token = "a-test-value"  # pragma: allowlist secret
    published = _run("publish", tmp_path, IMAGE=built.output["image"], TOKEN=token)
    assert published.status == 0, published.stdout
    assert published.calls == [
        ["docker", "login", "ghcr.io", "--username", "a-maintainer", "--password-stdin"],
        ["docker", "push", f"{IMAGE}:{version}"],
        ["docker", "logout", "ghcr.io"],
    ]
    assert published.stdin == f"{token}\n"


def test_the_released_image_carries_its_source_version_and_revision(
    version: str, tmp_path: Path
) -> None:
    assert _labels(_build(_run("build", tmp_path, **RELEASE))) == {
        f"{LABEL}.source": SOURCE,
        f"{LABEL}.revision": HEAD,
        f"{LABEL}.version": version,
    }


@pytest.mark.parametrize(
    "event",
    [
        pytest.param({"EVENT": "pull_request"}, id="a pull request"),
        pytest.param({"EVENT": "workflow_dispatch"}, id="a dispatch"),
        pytest.param(
            {
                "EVENT": "workflow_run",
                "RUN_EVENT": "push",
                "RUN_ID": "8",
                "STUB_PUBLISH": "skipped",
            },
            id="a run of Publish that released nothing",
        ),
    ],
)
def test_a_build_of_no_release_publishes_nothing(event: dict[str, str], tmp_path: Path) -> None:
    built = _run("build", tmp_path, **event)
    assert built.status == 0, built.stdout
    build = _build(built)
    assert _values(build, "--tag") == ["xippios-mcp:ci"]
    assert _labels(build) == {f"{LABEL}.source": SOURCE, f"{LABEL}.revision": HEAD}
    assert built.output == {"image": ""}
    assert _step("publish").condition == "steps.build.outputs.image != ''"
    assert not [call for call in built.calls if call[:2] == ["git", "ls-remote"]]
    if event["EVENT"] != "workflow_run":
        assert not [call for call in built.calls if call[0] == "gh"]


@pytest.mark.parametrize("started", ["pull_request", "schedule", ""])
def test_a_run_of_publish_from_another_event_builds_nothing(started: str, tmp_path: Path) -> None:
    """A token that writes packages builds no commit of a run that another event started."""
    built = _run("build", tmp_path, **{**RELEASE, "RUN_EVENT": started})
    assert built.status == 1
    assert "not on a push or a dispatch" in built.stdout
    assert not [call for call in built.calls if call[0] in {"docker", "gh"}]
    assert built.output == {}


@pytest.mark.parametrize("tagged", [OTHER, ""], ids=["another commit", "no tag"])
def test_a_release_whose_tag_names_another_commit_builds_nothing(
    tagged: str, tmp_path: Path
) -> None:
    built = _run("build", tmp_path, **{**RELEASE, "STUB_TAGGED": tagged})
    assert built.status == 1
    assert "does not name the commit built" in built.stdout
    assert not [call for call in built.calls if call[0] == "docker"]
    assert built.output == {}


@pytest.mark.parametrize(
    ("status", "challenge", "passes"),
    [
        pytest.param("401", 'www-authenticate: Bearer realm="xippios-mcp"', True, id="401"),
        pytest.param("401", "www-authenticate: Basic", False, id="401 without the bearer"),
        pytest.param("200", "", False, id="200"),
    ],
)
def test_the_smoke_step_expects_the_bearers_401_and_removes_its_container(
    status: str, challenge: str, passes: bool, tmp_path: Path
) -> None:
    smoked = _run("smoke", tmp_path, STUB_STATUS=status, STUB_CHALLENGE=challenge)
    assert (smoked.status == 0) is passes, smoked.stdout
    docker = [call[1:] for call in smoked.calls if call[0] == "docker"]
    assert docker[0] == ["run", "--rm", "xippios-mcp:ci", "--help"]
    assert docker[1][:2] == ["run", "--detach"]
    assert docker[1][-1] == "xippios-mcp:ci"
    assert docker[-2:] == [["logs", "xippios-mcp-smoke"], ["rm", "--force", "xippios-mcp-smoke"]]
    assert len([call for call in smoked.calls if call[0] == "curl"]) == (2 if passes else 1)


def _writes(slug: str) -> bool:
    """Whether the source an extra installs has a write server, ``mcp_write``, beside its read one.

    It fails where the source is not installed: ``uv sync --all-extras`` installs each, as CI runs
    it, and a source missing here would leave its write server out of the comparison.
    """
    try:
        return find_spec(f"{import_path(slug)}.mcp_write") is not None
    except ModuleNotFoundError:
        pytest.fail(f"{slug} is not installed; uv sync --all-extras installs every extra's source")


def test_the_smoke_step_serves_every_tool_set_of_all_behind_a_bearer(tmp_path: Path) -> None:
    """The read tool sets of ``all`` on one endpoint and its write ones on another.

    Both are held against the sources that the extras install: a new extra fails it until its
    read tool set is in ``all-read`` and, where it has a write server, its write one in
    ``all-write`` (https://github.com/xippios/xippios-mcp/issues/57). The host answers once it has
    built every endpoint, so the step's ``401`` tells that the image holds each of them. Each
    token is the run's own, masked in its log and passed by its name.
    """
    smoked = _run("smoke", tmp_path)
    endpoints = load_config(tmp_path / "smoke" / "host.toml").endpoints
    with (ROOT / "pyproject.toml").open("rb") as file:
        manifest = tomllib.load(file)["project"]["optional-dependencies"]
    extras = [extra for extra in manifest if extra != "all"]
    assert {name: list(map(str, served.packages)) for name, served in endpoints.items()} == {
        "all-read": extras,
        "all-write": [str(PackageRef(extra, write=True)) for extra in extras if _writes(extra)],
    }
    [serve] = [call for call in smoked.calls if call[:3] == ["docker", "run", "--detach"]]
    assert _values(serve, "--env") == [served.token_env for served in endpoints.values()]
    asked = [call[-1] for call in smoked.calls if call[0] == "curl"]
    assert asked == [f"http://127.0.0.1:8000/{name}/mcp" for name in endpoints]
    tokens = re.findall(r"^::add-mask::([0-9a-f]{64})$", smoked.stdout, re.MULTILINE)
    assert len(set(tokens)) == len(endpoints)
    assert not [call for call in smoked.calls if any(token in "\t".join(call) for token in tokens)]


def test_the_workflow_runs_after_publish_on_its_commit_with_the_jobs_token() -> None:
    """No paths filter on ``pull_request``: the organization's ruleset requires ``docker``.

    A run on ``main`` has a concurrency group of its own, so no release's run waits behind
    another run of ``main`` or is cancelled by one.
    """
    workflows = {path.name: path.read_text(encoding="utf-8") for path in WORKFLOWS.glob("*.yml")}
    docker = workflows["docker.yml"]
    assert workflows["publish.yml"].startswith("name: Publish\n")
    assert (
        "\non:\n  pull_request:\n  workflow_run:\n    workflows: [Publish]\n"
        "    types: [completed]\n  workflow_dispatch:\n\npermissions:\n  contents: read\n"
    ) in docker
    assert (
        "\n  group: ${{ github.workflow }}-"
        "${{ github.ref == 'refs/heads/main' && github.run_id || github.ref }}\n"
    ) in docker
    assert "\n  docker:\n    name: docker\n" in docker
    assert (
        "\n    permissions:\n      contents: read\n      actions: read\n      packages: write\n"
    ) in docker
    assert (
        "\n          ref: ${{ github.event.workflow_run.head_sha }}\n"
        "          persist-credentials: false\n"
    ) in docker
    for marker in ("packages: write", "docker login", "docker push"):
        assert {name for name, text in workflows.items() if marker in text} == {"docker.yml"}
        assert docker.count(marker) == 1, marker
    assert _step("build").env == {
        "EVENT": "${{ github.event_name }}",
        "RUN_EVENT": "${{ github.event.workflow_run.event }}",
        "RUN_ID": "${{ github.event.workflow_run.id }}",
        "GH_TOKEN": "${{ github.token }}",
    }
    assert _step("smoke").env == {}
    assert _step("publish").env == {
        "IMAGE": "${{ steps.build.outputs.image }}",
        "TOKEN": "${{ secrets.GITHUB_TOKEN }}",
    }


def test_build_reads_the_job_that_publishes_to_pypi() -> None:
    """The job whose success makes a release is the one of Publish at the environment pypi.

    ``publish.yml`` is the template's render, which an update writes again: a job renamed there
    would leave every release without an image and every check green.
    """
    jobs = _jobs((WORKFLOWS / "publish.yml").read_text(encoding="utf-8"))
    [pypi] = [job for job in jobs.values() if "\n    environment: pypi\n" in f"\n{job}\n"]
    [name] = re.findall(r"^    name: (.+)$", pypi, re.MULTILINE)
    assert re.findall(r'select\(\.name == "([^"]+)"\)', _step("build").script) == [name]


def _instructions(lines: list[str]) -> Iterator[tuple[int, str]]:
    """Each instruction of a Dockerfile, by the index of its first line, its continued lines joined.

    A comment or a blank line inside an instruction is dropped, as the builder drops it, and a
    comment's own line ends it, whatever it ends with.
    """
    number = 0
    while number < len(lines):
        start, text = number, lines[number].strip()
        while not text.startswith("#") and text.endswith("\\") and number + 1 < len(lines):
            number += 1
            line = lines[number].strip()
            if line and not line.startswith("#"):
                text = f"{text[:-1]} {line}"
        number += 1
        if text and not text.startswith("#"):
            yield start, text


def _images(instruction: str, stages: set[str]) -> list[str]:
    """The images an instruction reads, each reference as it stands, the build's stages left out.

    A ``FROM``'s base after its flags, every ``--from=`` among a ``COPY``'s flags and every
    ``from=`` of a ``RUN``'s mounts; the instruction's word and its flags are read in any case.
    """
    word, *words = instruction.split()
    flags = list(takewhile(lambda each: each.startswith("--"), words))
    values = [flag.partition("=") for flag in flags]
    keyword = word.upper()
    if keyword == "FROM":
        sources = words[len(flags) : len(flags) + 1]
    elif keyword == "COPY":
        sources = [value for name, _, value in values if name.lower() == "--from"]
    elif keyword == "RUN":
        options = [value.split(",") for name, _, value in values if name.lower() == "--mount"]
        found = [option.partition("=") for mount in options for option in mount]
        sources = [value for key, _, value in found if key.strip().lower() == "from"]
    else:
        sources = []
    return [
        source
        for source in sources
        if source.lower() not in stages and not source.isdigit() and source != "scratch"
    ]


def _bases(text: str) -> dict[str, set[tuple[str, str, str]]]:
    """Each image that a Dockerfile's text reads, by repository: the tag, day and digest it pins.

    It fails on an image read by no digest, on one without a comment right above its instruction
    that names its tag and the day on which the tag named that digest, and on an instruction that
    reads two images under one comment.
    """
    lines = text.splitlines()
    instructions = list(_instructions(lines))
    stages: set[str] = set()
    for _, instruction in instructions:
        words = instruction.split()
        if words[0].upper() == "FROM" and len(words) > 2 and words[-2].upper() == "AS":
            stages.add(words[-1].lower())
    bases: dict[str, set[tuple[str, str, str]]] = {}
    for number, instruction in instructions:
        images = _images(instruction, stages)
        assert len(images) <= 1, f"Dockerfile:{number + 1} reads {len(images)} images: {images}"
        for image in images:
            pinned = PINNED.fullmatch(image)
            assert pinned, f"Dockerfile:{number + 1} names no digest: {image}"
            above = lines[number - 1] if number else ""
            noted = NOTED.match(above)
            assert noted, f"Dockerfile:{number} names no tag and day above it: {above}"
            assert noted["repository"] == pinned["repository"]
            assert pinned["tag"] in {None, noted["tag"]}
            assert date.fromisoformat(noted["day"]).isoformat() == noted["day"]
            base = (noted["tag"], noted["day"], pinned["digest"])
            bases.setdefault(pinned["repository"], set()).add(base)
    return bases


def test_each_base_of_the_image_is_pinned_by_digest_under_its_tag_and_day() -> None:
    """Every image the build reads names a digest, never a tag alone.

    The comment above it names the tag and the day on which the tag named that digest, so that a
    pull request before a release can compare both with what ``python:3.12-slim`` and uv's
    newest release name then (``CLAUDE.md``, The image). The two stages build on one base, so the
    venv that the builder makes finds its Python in the final stage.
    """
    bases = _bases(DOCKERFILE.read_text(encoding="utf-8"))
    assert {repository: len(found) for repository, found in bases.items()} == {
        "python": 1,
        "ghcr.io/astral-sh/uv": 1,
    }


UV_NOTED = "# ghcr.io/astral-sh/uv:0.13.13, 2026-12-05\n"
TAG_ALONE = {
    "a FROM": "# python:3.12-slim, 2026-12-05\nFROM python:3.12-slim",
    "a lower-case from": "# python:3.12-slim, 2026-12-05\nfrom python:3.12-slim",
    "a COPY --from": f"{UV_NOTED}COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv",
    "a COPY with a flag before --from": (
        f"{UV_NOTED}COPY --chmod=755 --from=ghcr.io/astral-sh/uv:0.13.13 /uvx /usr/local/bin/uvx"
    ),
    "a RUN that mounts an image": (
        f"{UV_NOTED}RUN --mount=type=bind,from=ghcr.io/astral-sh/uv:0.13.13,source=/uv,"
        "target=/tmp/uv /tmp/uv --version"
    ),
    "a mount on a continued line": (
        f"{UV_NOTED}RUN --mount=type=cache,target=/root/.cache/uv \\\n"
        "    --mount=type=bind,from=ghcr.io/astral-sh/uv:0.13.13,source=/uv,target=/tmp/uv \\\n"
        "    /tmp/uv --version"
    ),
}
"""Each way an instruction reads an image, here by a tag alone, under a comment of tag and day."""


@pytest.mark.parametrize("instruction", list(TAG_ALONE.values()), ids=list(TAG_ALONE))
def test_an_image_read_by_a_tag_alone_fails_the_check_of_the_bases(instruction: str) -> None:
    """Whatever instruction reads it, a tag alone fails, where the pin's digest would hold it.

    The Dockerfile's own text with the instruction added: a ``COPY`` whose ``--from=`` follows
    another flag, a ``RUN`` that mounts an image, an instruction in lower case and one continued
    over lines read an image as a ``FROM`` and a ``COPY --from=`` do
    (https://github.com/xippios/xippios-mcp/issues/59).
    """
    text = f"{DOCKERFILE.read_text(encoding='utf-8')}\n{instruction}\n"
    with pytest.raises(AssertionError, match="names no digest"):
        _bases(text)
