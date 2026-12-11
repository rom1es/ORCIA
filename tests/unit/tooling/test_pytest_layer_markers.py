"""Unit tests for directory-based pytest layer markers and `--collect-only` hook guard."""

from __future__ import annotations

import tomllib
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest
from tests import conftest as root_conftest

REPO_ROOT = Path(__file__).resolve().parents[3]
EXPECTED_LAYER_MARKERS: tuple[str, ...] = ("unit", "security", "contract", "eval", "integration")


class _FakeItem:
    def __init__(self, path: Path, existing: set[str] | None = None) -> None:
        self.path = path
        self.existing = set(existing or ())
        self.added: list[str] = []

    def get_closest_marker(self, name: str) -> object | None:
        return object() if name in self.existing else None

    def add_marker(self, marker: pytest.MarkDecorator) -> None:
        self.added.append(marker.name)


def _base_collect_args(*extra: str) -> list[str]:
    base = ["--strict-markers", "--collect-only", "-q", "-o", "addopts="]
    warn = ["-W", "ignore::pytest.PytestConfigWarning", "-p", "no:cacheprovider"]
    return [*base, *warn, "-c", str(REPO_ROOT / "pyproject.toml"), *extra]


def test_pyproject_registers_all_five_layer_markers_with_strict_markers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    declared = pyproject["tool"]["pytest"]["ini_options"]["markers"]
    declared_names = {entry.split(":", 1)[0].strip() for entry in declared}
    assert set(EXPECTED_LAYER_MARKERS).issubset(declared_names)

    sample = tmp_path / "test_marker_probe.py"
    marks = "".join(f"@pytest.mark.{m}\n" for m in EXPECTED_LAYER_MARKERS)
    sample.write_text(f"import pytest\n{marks}def test_ok():\n    assert True\n", encoding="utf-8")
    assert pytest.main(_base_collect_args("--noconftest", str(sample))) == 0


@pytest.mark.story("AD17-03")
def test_pyproject_registers_resilience_marker_with_strict_markers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    declared = pyproject["tool"]["pytest"]["ini_options"]["markers"]
    declared_names = {entry.split(":", 1)[0].strip() for entry in declared}
    assert "resilience" in declared_names

    sample = tmp_path / "test_resilience_probe.py"
    sample.write_text(
        "@pytest.mark.integration\n@pytest.mark.resilience\ndef test_ok():\n    assert True\n",
        encoding="utf-8",
    )
    probe = f"import pytest\n{sample.read_text(encoding='utf-8')}"
    sample.write_text(probe, encoding="utf-8")
    assert pytest.main(_base_collect_args("--noconftest", str(sample))) == 0


@pytest.mark.parametrize(
    ("rel_path", "expected_marker"),
    [
        ("tests/unit/tooling/test_sample.py", "unit"),
        ("tests/security/test_sample.py", "security"),
        ("tests/contract/test_sample.py", "contract"),
        ("tests/conformance/test_sample.py", "contract"),
        ("tests/evals/test_sample.py", "eval"),
        ("tests/integration/api/test_sample.py", "integration"),
        ("tests/fixtures/helper.py", None),
        ("outside/unit/test_sample.py", None),
    ],
)
def test_pytest_collection_modifyitems_maps_directories_and_skips_duplicates(
    rel_path: str,
    expected_marker: str | None,
) -> None:
    cfg = cast(pytest.Config, SimpleNamespace(rootpath=REPO_ROOT))
    item = _FakeItem(REPO_ROOT / rel_path)
    root_conftest.pytest_collection_modifyitems(cfg, cast(list[pytest.Item], [item]))

    assert item.added == ([expected_marker] if expected_marker is not None else [])

    if expected_marker is not None:
        pre_marked = _FakeItem(REPO_ROOT / rel_path, existing={expected_marker})
        root_conftest.pytest_collection_modifyitems(cfg, cast(list[pytest.Item], [pre_marked]))
        assert pre_marked.added == []


@pytest.mark.story("AD17-03")
@pytest.mark.parametrize(
    ("rel_path", "pre_existing", "expected_added"),
    [
        ("tests/integration/resilience/test_sample.py", set(), ["integration", "resilience"]),
        (
            "tests/integration/resilience/nested/test_sample.py",
            set(),
            ["integration", "resilience"],
        ),
        ("tests/integration/resilience/test_sample.py", {"integration"}, ["resilience"]),
        ("tests/integration/resilience/test_sample.py", {"integration", "resilience"}, []),
        ("tests/integration/api/test_sample.py", set(), ["integration"]),
    ],
)
def test_pytest_collection_modifyitems_attaches_resilience_only_under_resilience_dir(
    rel_path: str,
    pre_existing: set[str],
    expected_added: list[str],
) -> None:
    cfg = cast(pytest.Config, SimpleNamespace(rootpath=REPO_ROOT))
    item = _FakeItem(REPO_ROOT / rel_path, existing=pre_existing)
    root_conftest.pytest_collection_modifyitems(cfg, cast(list[pytest.Item], [item]))
    assert item.added == expected_added


def test_pytest_collection_finish_skips_seeded_app_when_collectonly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(
        "tests.unit.fakes.test_app_helpers.ensure_seeded_test_app",
        lambda: calls.append("booted"),
    )

    items = [SimpleNamespace(fixturenames=("seeded_test_app",))]
    for collectonly, expected in ((True, []), (False, ["booted"])):
        session = cast(
            pytest.Session,
            SimpleNamespace(
                config=SimpleNamespace(option=SimpleNamespace(collectonly=collectonly)),
                items=items,
            ),
        )
        root_conftest.pytest_collection_finish(session)
        assert calls == expected


class _Recorder:
    def __init__(self) -> None:
        self.nodeids: list[str] = []

    @pytest.hookimpl(trylast=True)
    def pytest_collection_finish(self, session: pytest.Session) -> None:
        self.nodeids = [item.nodeid for item in session.items]


@pytest.fixture(scope="module")
def mini_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("layer_mini_repo")
    tests_dir = root / "tests"
    tests_dir.mkdir()
    (tests_dir / "conftest.py").write_text(
        "from tests.conftest import ("
        "pytest_collection_finish, pytest_collection_modifyitems, seeded_test_app)\n",
        encoding="utf-8",
    )
    mini_files: dict[str, str] = {
        "unit/test_u.py": "def test_u(seeded_test_app):\n    assert seeded_test_app is not None\n",
        "evals/test_e_live.py": (
            "import pytest\n\n@pytest.mark.eval_live\ndef test_e_live():\n    assert True\n"
        ),
        **{
            p: f"def {fn}():\n    assert True\n"
            for p, fn in (
                ("security/test_s.py", "test_s"),
                ("contract/test_c.py", "test_c"),
                ("conformance/test_cf.py", "test_cf"),
                ("evals/test_e.py", "test_e"),
                ("integration/test_i.py", "test_i"),
                ("integration/resilience/test_r.py", "test_r"),
            )
        },
    }
    for rel_file, source in mini_files.items():
        target = tests_dir / rel_file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8")
    return root


def _collect_args(mini_repo: Path, marker: str, target: Path) -> list[str]:
    flags = [
        f"--rootdir={mini_repo}",
        f"--confcutdir={mini_repo}",
        "-p",
        "no:xdist",
        "-p",
        "no:cov",
    ]
    return _base_collect_args(*flags, "-m", marker, str(target))


@pytest.mark.parametrize(
    ("marker", "expected_basenames"),
    [
        ("unit", {"test_u.py"}),
        ("security", {"test_s.py"}),
        ("contract", {"test_c.py", "test_cf.py"}),
        ("eval", {"test_e.py"}),
        ("integration", {"test_i.py", "test_r.py"}),
        ("resilience", {"test_r.py"}),
        ("integration and not resilience", {"test_i.py"}),
    ],
)
def test_real_pytest_collect_only_applies_layer_markers_with_conftest(
    marker: str,
    expected_basenames: set[str],
    mini_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setattr(
        "tests.unit.fakes.test_app_helpers.ensure_seeded_test_app",
        lambda: calls.append("booted"),
    )
    recorder = _Recorder()
    rc = pytest.main(_collect_args(mini_repo, marker, mini_repo / "tests"), plugins=[recorder])
    assert rc == 0
    assert {Path(nid.split("::")[0]).name for nid in recorder.nodeids} == expected_basenames
    assert calls == []


def test_real_pytest_collect_only_filters_mismatched_layer_marker(
    mini_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    target = mini_repo / "tests" / "unit" / "test_u.py"
    assert pytest.main(_collect_args(mini_repo, "security", target)) == 5


@pytest.mark.story("AD17-06")
def test_pyproject_registers_eval_live_and_excludes_eval_auto_marker(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    declared = pyproject["tool"]["pytest"]["ini_options"]["markers"]
    assert "eval_live" in {entry.split(":", 1)[0].strip() for entry in declared}

    sample = tmp_path / "test_eval_live_probe.py"
    sample.write_text(
        "import pytest\n@pytest.mark.eval_live\ndef test_ok():\n    assert True\n",
        encoding="utf-8",
    )
    assert pytest.main(_base_collect_args("--noconftest", str(sample))) == 0

    cfg = cast(pytest.Config, SimpleNamespace(rootpath=REPO_ROOT))
    live_item = _FakeItem(
        REPO_ROOT / "tests" / "evals" / "test_live_probe.py", existing={"eval_live"}
    )
    root_conftest.pytest_collection_modifyitems(cfg, cast(list[pytest.Item], [live_item]))
    assert live_item.added == []


@pytest.mark.story("AD17-06")
@pytest.mark.parametrize(
    ("extra", "rel_target", "expected"),
    [
        ([], ("tests", "evals"), {"test_e.py"}),
        (["-m", "eval and not eval_live"], ("tests",), {"test_e.py"}),
        (["-m", "eval"], ("tests",), {"test_e.py"}),
        (["-m", "eval_live"], ("tests",), {"test_e_live.py"}),
    ],
)
def test_real_pytest_collection_with_pyproject_addopts_excludes_eval_live(
    extra: list[str],
    rel_target: tuple[str, ...],
    expected: set[str],
    mini_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setattr("tests.unit.fakes.test_app_helpers.ensure_seeded_test_app", lambda: None)
    base_real = [
        "--strict-markers",
        "--collect-only",
        "-W",
        "ignore::pytest.PytestConfigWarning",
        "-p",
        "no:cacheprovider",
        "-p",
        "no:xdist",
        "-p",
        "no:cov",
        "-c",
        str(REPO_ROOT / "pyproject.toml"),
        f"--rootdir={mini_repo}",
        f"--confcutdir={mini_repo}",
    ]
    target = mini_repo.joinpath(*rel_target)
    recorder = _Recorder()
    rc = pytest.main([*base_real, *extra, str(target)], plugins=[recorder])
    assert rc == 0
    assert {Path(nid.split("::")[0]).name for nid in recorder.nodeids} == expected
