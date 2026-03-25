from __future__ import annotations

import copy
import os
from typing import Any

from loguru import logger
from PyQt5 import QtCore
from PyQt5 import QtWidgets


class MeshViewerWidget(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent=parent)

        self._plotter: Any = None
        self._plotter_import_error: Exception | None = None
        self._pyvista: Any = None
        self._is_mesh_loaded: bool = False
        self._pending_camera_state: dict[str, Any] | None = None
        self._default_camera_state: dict[str, Any] | None = None

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        header = QtWidgets.QWidget(self)
        header_layout = QtWidgets.QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.addWidget(QtWidgets.QLabel(self.tr("Mesh Viewer")))
        header_layout.addStretch(1)

        self._reset_button = QtWidgets.QPushButton(self.tr("Reset View"))
        self._reset_button.clicked.connect(self.reset_view)
        self._reset_button.setEnabled(False)
        header_layout.addWidget(self._reset_button)
        layout.addWidget(header)

        self._viewer_container = QtWidgets.QWidget(self)
        self._viewer_layout = QtWidgets.QVBoxLayout(self._viewer_container)
        self._viewer_layout.setContentsMargins(0, 0, 0, 0)
        self._viewer_layout.setSpacing(0)
        layout.addWidget(self._viewer_container, 1)

        self._placeholder_label = QtWidgets.QLabel(
            self.tr("Mesh viewer backend unavailable")
        )
        self._placeholder_label.setAlignment(QtCore.Qt.AlignCenter)
        self._placeholder_label.hide()
        self._viewer_layout.addWidget(self._placeholder_label)

    def _ensure_plotter(self) -> bool:
        if self._plotter is not None:
            return True
        if self._plotter_import_error is not None:
            return False

        app = QtWidgets.QApplication.instance()
        if (
            os.environ.get("QT_QPA_PLATFORM") == "offscreen"
            or (app is not None and app.platformName() == "offscreen")
        ):
            self._plotter_import_error = RuntimeError(
                "Mesh viewer backend is unavailable with the offscreen Qt platform"
            )
            logger.warning("{}", self._plotter_import_error)
            self._placeholder_label.show()
            return False

        try:
            import pyvista
            from pyvistaqt import QtInteractor
        except Exception as e:
            self._plotter_import_error = e
            logger.warning("Mesh viewer backend is unavailable: {}", e)
            self._placeholder_label.show()
            return False

        self._pyvista = pyvista
        self._plotter = QtInteractor(
            parent=self._viewer_container,
            off_screen=False,
            auto_update=False,
        )
        self._viewer_layout.insertWidget(0, self._plotter, 1)
        self._placeholder_label.hide()

        self._configure_scene()
        self._configure_interaction()
        self._clear_plotter()
        return True

    def _configure_scene(self) -> None:
        if self._plotter is None:
            return

        try:
            self._plotter.set_background("#e7edf5", top="#ccd7e5")
        except Exception:
            logger.debug("Failed to set mesh viewer background", exc_info=True)

        try:
            self._plotter.enable_anti_aliasing("fxaa")
        except Exception:
            logger.debug("Failed to enable anti-aliasing", exc_info=True)

        self._configure_lighting()

    def _configure_lighting(self) -> None:
        if self._plotter is None:
            return

        try:
            self._plotter.remove_all_lights()
        except Exception:
            logger.debug("Failed to clear mesh lights", exc_info=True)

        try:
            self._plotter.enable_3_lights()
        except Exception:
            logger.debug("Failed to enable 3-light setup", exc_info=True)

    def _configure_interaction(self) -> None:
        if self._plotter is None:
            return

        try:
            self._plotter.enable_custom_trackball_style(right="pan")
        except Exception:
            logger.debug("Failed to enable trackball interaction", exc_info=True)

    def _clear_plotter(self) -> None:
        if self._plotter is None:
            return

        try:
            self._plotter.clear_actors()
            self._plotter.render()
        finally:
            self._is_mesh_loaded = False
            self._default_camera_state = None
            self._reset_button.setEnabled(False)

    def load_mesh(self, mesh_path: str) -> None:
        if not self._ensure_plotter():
            raise RuntimeError("PyVistaQt/VTK mesh viewer backend is unavailable")

        previous_camera_state = self.get_camera_state() or self._pending_camera_state
        self._pending_camera_state = copy.deepcopy(previous_camera_state)
        self._clear_plotter()

        mesh = self._pyvista.read(mesh_path)
        if getattr(mesh, "n_points", 0) == 0:
            raise ValueError(f"Empty STL mesh: {mesh_path}")
        if hasattr(mesh, "compute_normals"):
            mesh = mesh.compute_normals(
                cell_normals=False,
                point_normals=True,
                split_vertices=True,
                auto_orient_normals=True,
                feature_angle=35.0,
                inplace=False,
            )

        self._configure_lighting()
        self._plotter.add_mesh(
            mesh,
            color="#7a8794",
            smooth_shading=False,
            split_sharp_edges=True,
            lighting=True,
            ambient=0.05,
            diffuse=1.0,
            specular=0.35,
            specular_power=24.0,
        )
        self._plotter.reset_camera()
        self._plotter.camera.parallel_projection = False
        self._is_mesh_loaded = True
        self._default_camera_state = self.get_camera_state()
        self._reset_button.setEnabled(True)
        if previous_camera_state is not None and not self.set_camera_state(
            previous_camera_state
        ):
            self.reset_view()
        self._plotter.render()

    def clear_mesh(self, preserve_camera: bool = False) -> None:
        if preserve_camera:
            self._pending_camera_state = self.get_camera_state()
        else:
            self._pending_camera_state = None
        if self._plotter is not None:
            self._clear_plotter()

    def is_mesh_loaded(self) -> bool:
        return self._is_mesh_loaded

    def reset_view(self) -> None:
        if self._default_camera_state is None:
            return
        self.set_camera_state(self._default_camera_state)

    def get_camera_state(self) -> dict[str, Any] | None:
        if self._plotter is None or not self._is_mesh_loaded:
            return None

        try:
            camera = self._plotter.camera
            state = {
                "camera_position": tuple(
                    tuple(point) for point in self._plotter.camera_position
                ),
                "parallel_projection": bool(camera.parallel_projection),
                "parallel_scale": float(camera.parallel_scale),
            }
        except Exception:
            logger.debug("Failed to capture mesh camera state", exc_info=True)
            return None

        return copy.deepcopy(state)

    def set_camera_state(self, state: dict[str, Any] | None) -> bool:
        if state is None or self._plotter is None or not self._is_mesh_loaded:
            return False

        try:
            self._plotter.camera_position = state["camera_position"]
            camera = self._plotter.camera
            camera.parallel_projection = state["parallel_projection"]
            camera.parallel_scale = state["parallel_scale"]
            self._plotter.render()
        except Exception:
            logger.debug("Failed to restore mesh camera state", exc_info=True)
            return False
        return True
