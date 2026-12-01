__version__ = "0.1.0"

try:
    from .flexloader import FlexLoaderPlugin
except ModuleNotFoundError as exc:
    if exc.name != "PyQt5":
        raise
    __all__ = []
else:
    __all__ = ["FlexLoaderPlugin"]
