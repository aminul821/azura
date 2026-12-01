import importlib
import inspect
from pathlib import Path

from core.registry import LOADED_PLUGINS

PLUGINS_DIR = Path(__file__).with_name("plugins")


def load_plugins(client, helper_bot=None):
    for path in sorted(PLUGINS_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue

        plugin_name = path.stem
        module = importlib.import_module(f"plugins.{plugin_name}")
        setup = getattr(module, "setup", None)
        if setup is None:
            continue
        if "bot" in inspect.signature(setup).parameters:
            setup(client, bot=helper_bot)
        else:
            setup(client)
        LOADED_PLUGINS[plugin_name] = module
