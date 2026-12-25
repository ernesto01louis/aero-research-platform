"""scripts/rotate_dvc_key.py: the edit touches one remote's keys, and a failure rolls everything back."""

from __future__ import annotations

import importlib.util
import stat
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.stage_23

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "rotate_dvc_key.py"
CONFIG = """\
[cache]
    dir = /somewhere/cache
['remote "aero-minio"']
    access_key_id = OLDID
    secret_access_key = OLDSECRET
['remote "aero-nas"']
    access_key_id = NASID
    secret_access_key = NASSECRET
"""


@pytest.fixture
def mod(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("rotate_dvc_key", SCRIPT)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    main, second = tmp_path / "a.local", tmp_path / "b.local"
    for path in (main, second):
        path.write_text(CONFIG, encoding="utf-8")
        path.chmod(0o644)
    monkeypatch.setattr(m, "MAIN_CONFIG", main)
    monkeypatch.setattr(m, "CONFIGS", (main, second))
    monkeypatch.setattr(m, "OTHER_HOLDERS", ())
    monkeypatch.setattr(m, "accounts", lambda: ["OLDID", "MLFLOWID"])
    monkeypatch.setattr(m, "create", lambda: ("NEWID", "NEWSECRET"))
    return m


def test_only_the_named_remotes_keys_change(mod: ModuleType) -> None:
    out = mod.replace_keys(CONFIG, "NEWID", "NEWSECRET")
    assert out == CONFIG.replace("OLDID", "NEWID").replace("OLDSECRET", "NEWSECRET")
    assert mod.read_keys(out, "aero-nas")["access_key_id"] == "NASID"


def test_a_section_without_both_keys_is_refused(mod: ModuleType) -> None:
    with pytest.raises(mod.RotationError, match="does not hold both keys"):
        mod.replace_keys(CONFIG.replace("    secret_access_key = OLDSECRET\n", ""), "N", "S")


def test_a_rotation_updates_both_files_and_prints_no_key(
    mod: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    done: list[tuple[str, ...]] = []
    monkeypatch.setattr(mod, "prove", lambda step: None)
    monkeypatch.setattr(
        mod, "call", lambda step, argv, stdin="", env=None: done.append((step, stdin))
    )
    monkeypatch.setattr(mod, "set_account", lambda verb, key: done.append((verb, key)))
    mod.rotate()
    assert done == [
        ("set AERO_DVC_ACCESS_KEY_ID", "NEWID"),
        ("set AERO_DVC_SECRET_ACCESS_KEY", "NEWSECRET"),
        ("disable", "OLDID"),
    ]
    for path in mod.CONFIGS:
        assert mod.read_keys(path.read_text())["secret_access_key"] == "NEWSECRET"
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    printed = capsys.readouterr()
    assert not any(
        k in printed.out + printed.err for k in ("OLDID", "NEWID", "SECRET ", "NEWSECRET")
    )


def test_a_failed_check_restores_the_files_and_the_old_account(
    mod: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    done: list[tuple[str, str]] = []

    def prove(step: str) -> None:
        if "new key" in step:
            raise mod.RotationError(step)

    monkeypatch.setattr(mod, "prove", prove)
    monkeypatch.setattr(mod, "call", lambda *a, **k: pytest.fail("no secret may be set"))
    monkeypatch.setattr(mod, "set_account", lambda verb, key: done.append((verb, key)))
    with pytest.raises(mod.RotationError):
        mod.rotate()
    assert done == [("enable", "OLDID"), ("rm", "NEWID")]
    assert [p.read_text() for p in mod.CONFIGS] == [CONFIG, CONFIG]


def test_a_failed_command_never_shows_its_output(mod: ModuleType) -> None:
    with pytest.raises(mod.RotationError) as err:
        mod.call("a step", ["sh", "-c", "echo TOPSECRET; echo TOPSECRET >&2; exit 3"])
    assert str(err.value) == "a step: exit 3"


def test_the_new_account_reaches_one_bucket(mod: ModuleType) -> None:
    resources = {r for s in mod.POLICY["Statement"] for r in s["Resource"]}
    assert resources == {"arn:aws:s3:::aero-dvc", "arn:aws:s3:::aero-dvc/*"}
