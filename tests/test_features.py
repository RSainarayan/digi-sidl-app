import pytest

import features
from features import create_feature, next_feature_id, slugify


def test_slugify():
    assert slugify("Vendor: live power view!") == "vendor-live-power-view"
    assert slugify("  Multiple   spaces -- and dashes ") == "multiple-spaces-and-dashes"
    assert len(slugify("x" * 100)) <= 40
    assert slugify("!!!") == "feature"


def test_next_id_empty_dir(tmp_path):
    assert next_feature_id(tmp_path, "Hello dashboard") == "F-001-hello-dashboard"


def test_next_id_skips_existing(tmp_path):
    (tmp_path / "F-000-x").mkdir()
    (tmp_path / "F-001-hello-dashboard").mkdir()
    (tmp_path / ".gitkeep").write_text("")
    assert next_feature_id(tmp_path, "Hello dashboard") == "F-002-hello-dashboard"


def test_create_refuses_existing(tmp_path):
    create_feature(tmp_path, "F-001-a")
    with pytest.raises(FileExistsError):
        create_feature(tmp_path, "F-001-a")


def test_cli_new_creates_folder(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(features, "branch_feature_ids", lambda repo: [])  # ignore this repo's real feat/F-* branches
    assert features.main(["--dir", str(tmp_path), "new", "Hello dashboard"]) == 0
    out = capsys.readouterr().out.strip()
    assert out == "F-001-hello-dashboard"
    assert (tmp_path / out).is_dir()


def test_next_id_counts_branch_ids(tmp_path):
    (tmp_path / "F-001-a").mkdir()
    assert next_feature_id(tmp_path, "b", extra_ids=["F-003-x", "feature-junk"]) == "F-004-b"
