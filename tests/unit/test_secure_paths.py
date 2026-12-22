
import pytest

from maintidoc.security.paths import resolve_asset_path


def test_asset_path_cannot_escape_processed_root(tmp_path):
    root = tmp_path / "processed"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("secret", encoding="utf-8")

    with pytest.raises(PermissionError):
        resolve_asset_path("../secret.txt", root)


def test_asset_path_resolves_inside_processed_root(tmp_path):
    root = tmp_path / "processed"
    asset = root / "doc" / "source.txt"
    asset.parent.mkdir(parents=True)
    asset.write_text("source", encoding="utf-8")

    assert resolve_asset_path("doc/source.txt", root) == asset.resolve()
