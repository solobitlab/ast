"""Brazilian Portuguese catalog: English source text -> Portuguese.

Split by area so each part stays readable; the parts are merged here.
"""

from .core import MESSAGES as _core
from .system import MESSAGES as _system
from .cli import MESSAGES as _cli
from .tui import MESSAGES as _tui
from .docs import MESSAGES as _docs

MESSAGES = {**_core, **_system, **_cli, **_tui, **_docs}
