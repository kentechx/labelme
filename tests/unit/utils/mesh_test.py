from pathlib import Path

from labelme.utils.mesh import resolve_matching_stl_path


def test_resolve_matching_stl_path_uses_same_basename(tmp_path: Path) -> None:
    image_path = tmp_path / "example.png"

    assert resolve_matching_stl_path(image_path) == str(tmp_path / "example.stl")


def test_resolve_matching_stl_path_returns_none_for_missing_image() -> None:
    assert resolve_matching_stl_path(None) is None
