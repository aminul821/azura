import importlib
import inspect
import logging
from pathlib import Path

from core.registry import LOADED_PLUGINS

PLUGINS_DIR = Path(__file__).with_name("plugins")
LOG = logging.getLogger("Azura.plugins")


def load_plugins(client, helper_bot=None):
    """Load each plugin independently so one broken optional feature is isolated."""
    for path in sorted(PLUGINS_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue

        plugin_name = path.stem
        try:
            module = importlib.import_module(f"plugins.{plugin_name}")
            setup = getattr(module, "setup", None)
            if setup is None:
                LOG.warning("Skipping plugin %s: no setup() function", plugin_name)
                continue

            if "bot" in inspect.signature(setup).parameters:
                setup(client, bot=helper_bot)
            else:
                setup(client)
        except Exception:
            LOG.exception("Plugin %s failed to load; continuing startup", plugin_name)
            continue

        LOADED_PLUGINS[plugin_name] = module
        LOG.info("Loaded plugin %s", plugin_name)
