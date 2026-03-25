from __future__ import annotations

import os.path as osp
from os import PathLike


def resolve_matching_stl_path(
    image_path: str | PathLike[str] | None,
) -> str | None:
    if image_path is None:
        return None
    return f"{osp.splitext(str(image_path))[0]}.stl"
