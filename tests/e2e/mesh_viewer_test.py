from __future__ import annotations

from pathlib import Path

import pytest
from PyQt5 import QtWidgets
from pytestqt.qtbot import QtBot

import labelme.app

from .conftest import show_window_and_wait_for_imagedata


class FakeMeshViewerWidget(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.load_calls: list[str] = []
        self.clear_calls: list[bool] = []
        self.mesh_loaded = False

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QtWidgets.QPushButton("Reset View", self))

    def load_mesh(self, mesh_path: str) -> None:
        self.load_calls.append(mesh_path)
        self.mesh_loaded = True

    def clear_mesh(self, preserve_camera: bool = False) -> None:
        self.clear_calls.append(preserve_camera)
        self.mesh_loaded = False

    def is_mesh_loaded(self) -> bool:
        return self.mesh_loaded

    def reset_view(self) -> None:
        return

    def get_camera_state(self) -> None:
        return None

    def set_camera_state(self, _state) -> bool:
        return True


@pytest.mark.gui
def test_mesh_viewer_loads_matching_stl_only_after_toggle(
    qtbot: QtBot,
    data_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(labelme.app, "MeshViewerWidget", FakeMeshViewerWidget)
    mesh_path = data_path / "raw" / "2011_000003.stl"
    mesh_path.write_text("solid test\nendsolid test\n")

    win: labelme.app.MainWindow = labelme.app.MainWindow(
        filename=str(data_path / "raw" / "2011_000003.jpg")
    )
    qtbot.addWidget(win)
    show_window_and_wait_for_imagedata(qtbot=qtbot, win=win)

    viewer = win._canvas_widgets.mesh_viewer
    assert viewer.load_calls == []
    assert not win._actions.toggle_mesh_viewer.isChecked()
    assert not viewer.isVisible()

    win._actions.toggle_mesh_viewer.trigger()
    assert viewer.isVisible()
    assert win._actions.toggle_mesh_viewer.isChecked()
    assert viewer.load_calls == [str(mesh_path)]
    assert win._canvas_widgets.splitter.sizes()[1] > 0

    win._actions.toggle_mesh_viewer.trigger()
    assert not viewer.isVisible()
    assert not win._actions.toggle_mesh_viewer.isChecked()

    win._actions.toggle_mesh_viewer.trigger()
    assert viewer.isVisible()
    assert win._actions.toggle_mesh_viewer.isChecked()
    assert viewer.load_calls == [str(mesh_path)]

    win.close()


@pytest.mark.gui
def test_mesh_viewer_refreshes_on_image_change_once_enabled(
    qtbot: QtBot,
    data_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(labelme.app, "MeshViewerWidget", FakeMeshViewerWidget)
    first_mesh_path = data_path / "raw" / "2011_000003.stl"
    second_mesh_path = data_path / "raw" / "2011_000006.stl"
    first_mesh_path.write_text("solid test\nendsolid test\n")
    second_mesh_path.write_text("solid test\nendsolid test\n")

    win: labelme.app.MainWindow = labelme.app.MainWindow(
        filename=str(data_path / "raw")
    )
    qtbot.addWidget(win)
    show_window_and_wait_for_imagedata(qtbot=qtbot, win=win)

    viewer = win._canvas_widgets.mesh_viewer
    assert viewer.load_calls == []

    win._actions.toggle_mesh_viewer.trigger()
    assert viewer.load_calls == [str(first_mesh_path)]

    win._open_next_image()
    qtbot.waitUntil(
        lambda: win._image_path is not None
        and win._image_path.endswith("2011_000006.jpg")
    )

    assert viewer.load_calls[-1] == str(second_mesh_path)

    win.close()


@pytest.mark.gui
def test_mesh_viewer_skips_missing_mesh_warning_until_enabled(
    qtbot: QtBot,
    data_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(labelme.app, "MeshViewerWidget", FakeMeshViewerWidget)
    first_mesh_path = data_path / "raw" / "2011_000003.stl"
    first_mesh_path.write_text("solid test\nendsolid test\n")

    win: labelme.app.MainWindow = labelme.app.MainWindow(
        filename=str(data_path / "raw")
    )
    qtbot.addWidget(win)
    show_window_and_wait_for_imagedata(qtbot=qtbot, win=win)

    viewer = win._canvas_widgets.mesh_viewer
    assert viewer.load_calls == []

    win._open_next_image()
    qtbot.waitUntil(
        lambda: win._image_path is not None
        and win._image_path.endswith("2011_000006.jpg")
    )

    assert viewer.load_calls == []
    assert "No matching STL found" not in win.statusBar().currentMessage()

    win._actions.toggle_mesh_viewer.trigger()
    assert viewer.isVisible()
    assert not viewer.load_calls
    assert viewer.clear_calls[-1] is True
    assert "No matching STL found" in win.statusBar().currentMessage()

    win.close()
