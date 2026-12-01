import os

# Plugin tests build real Qt widgets; run headless.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
