"""The plugin glue against py4D-browser 1.6's versioned plugin API.

The API is faked: these tests pin what the plugin asks of the browser
(set_datacube, dialog parenting, status messages), not the browser itself.
"""

import numpy as np
import pytest

QtWidgets = pytest.importorskip("PyQt5.QtWidgets")

from py4d_browser_plugin.flexloader import flexloader as fl  # noqa: E402
from py4d_browser_plugin.flexloader.selection import (  # noqa: E402
    ROLE_DETECTOR_X,
    ROLE_DETECTOR_Y,
    ROLE_SCAN_X,
    ROLE_SCAN_Y,
    DimensionSelection,
)


@pytest.fixture(scope="module")
def qapp():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


class _StatusBar:
    def __init__(self):
        self.messages = []

    def showMessage(self, message, timeout=0):
        self.messages.append((message, timeout))


class _API:
    """Just the PluginAPI1 surface flexloader may use."""

    def __init__(self):
        self.qt_window = QtWidgets.QWidget()
        self.status_bar = _StatusBar()
        self.set_datacube_calls = []

    def set_datacube(self, datacube, refresh=True):
        self.set_datacube_calls.append((datacube, refresh))


class _Node:
    def __init__(self, path, shape):
        self.path = path
        self.shape = shape
        self.is_array = True


class _Source:
    def __init__(self, arrays):
        self.arrays = arrays

    def get_array(self, path):
        return self.arrays[path]


class _AcceptedDialog:
    """Stand-in for FlexLoaderDialog that has already picked a 4D dataset."""

    Accepted = 1
    created_with = []

    def __init__(self, filepath, parent=None):
        _AcceptedDialog.created_with.append((filepath, parent))
        self.data = np.arange(2 * 3 * 4 * 5, dtype=np.float32).reshape(2, 3, 4, 5)
        self.selected_node = _Node("/entry/data", self.data.shape)
        self.source = _Source({"/entry/data": self.data})
        self.closed = False

    def exec_(self):
        return self.Accepted

    def get_selection(self):
        return DimensionSelection(
            (ROLE_SCAN_Y, ROLE_SCAN_X, ROLE_DETECTOR_Y, ROLE_DETECTOR_X), (0, 0, 0, 0)
        )

    def close_source(self):
        self.closed = True


def _plugin(api):
    return fl.FlexLoaderPlugin(api=api, plugin_menu=QtWidgets.QMenu())


def test_declares_plugin_api_1_6_without_full_access():
    assert fl.FlexLoaderPlugin.api_version == (1, 6)
    assert not getattr(fl.FlexLoaderPlugin, "full_access", False)


def test_loads_with_the_1_6_loader_kwargs(qapp):
    # py4D-browser 1.6 calls Plugin(api=..., plugin_menu=..., plugin_action=None)
    api = _API()
    menu = QtWidgets.QMenu()
    plugin = fl.FlexLoaderPlugin(api=api, plugin_menu=menu, plugin_action=None)
    assert plugin.api is api
    assert [a.text() for a in menu.actions()] == [
        "Load HDF5 File...",
        "Load Zarr Directory...",
        "Load Zarr Zip File...",
    ]


def test_file_pickers_are_parented_on_the_api_window(qapp, monkeypatch):
    api = _API()
    plugin = _plugin(api)
    seen = []
    for picker in ("select_hdf5_file", "select_zarr_directory", "select_zarr_zip_file"):
        monkeypatch.setattr(
            fl.FlexLoaderDialog, picker, classmethod(lambda cls, parent: seen.append(parent))
        )
    plugin.launch_hdf5_file_loader()
    plugin.launch_zarr_directory_loader()
    plugin.launch_zarr_zip_loader()
    assert seen == [api.qt_window] * 3


def test_loading_installs_the_datacube_through_the_api(qapp, monkeypatch):
    api = _API()
    plugin = _plugin(api)
    _AcceptedDialog.created_with = []
    monkeypatch.setattr(fl, "FlexLoaderDialog", _AcceptedDialog)

    plugin.launch_loader("/data/scan.h5")

    assert _AcceptedDialog.created_with == [("/data/scan.h5", api.qt_window)]
    assert len(api.set_datacube_calls) == 1
    datacube, refresh = api.set_datacube_calls[0]
    assert refresh is True  # the browser resets both views and emits the change signal
    np.testing.assert_array_equal(
        datacube.data, np.arange(2 * 3 * 4 * 5, dtype=np.float32).reshape(2, 3, 4, 5)
    )
    assert datacube.calibration.get_R_pixel_units() == "pixels"
    assert datacube.calibration.get_Q_pixel_units() == "pixels"


def test_loading_reports_the_source_on_the_status_bar(qapp, monkeypatch):
    # The API cannot set the window title, so the loaded source goes to the status bar.
    api = _API()
    plugin = _plugin(api)
    monkeypatch.setattr(fl, "FlexLoaderDialog", _AcceptedDialog)

    plugin.launch_loader("/data/scan.h5")

    assert any("/data/scan.h5:/entry/data" in m for m, _ in api.status_bar.messages)


def test_load_errors_are_shown_on_the_api_window(qapp, monkeypatch):
    api = _API()
    plugin = _plugin(api)
    monkeypatch.setattr(fl, "FlexLoaderDialog", _AcceptedDialog)

    def _reject(datacube, refresh=True):
        raise ValueError("bad cube")

    api.set_datacube = _reject
    shown = []
    monkeypatch.setattr(
        fl.QMessageBox, "critical", staticmethod(lambda parent, *a: shown.append(parent))
    )
    with pytest.raises(ValueError):
        plugin.launch_loader("/data/scan.h5")
    assert shown == [api.qt_window]


def test_cancelled_pick_does_nothing(qapp):
    api = _API()
    plugin = _plugin(api)
    plugin.launch_loader(None)
    assert api.set_datacube_calls == []
