import os
import importlib.util

from core.registry import LOADED_PLUGINS

PLUGINS_DIR = "plugins"


def load_plugins(client):
    for file in os.listdir(PLUGINS_DIR):
        if not file.endswith(".py") or file.startswith("_"):
            continue

        plugin_name = file[:-3]  # admin.py → admin
        path = os.path.join(PLUGINS_DIR, file)

        try:
            spec = importlib.util.spec_from_file_location(
                f"plugins.{plugin_name}", path
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            if hasattr(module, "setup"):
                module.setup(client)

            # 🔥 THIS IS THE KEY LINE
            LOADED_PLUGINS[plugin_name] = module

            print(f"[PLUGIN] Loaded: {plugin_name}")

        except Exception as e:
            print(f"[PLUGIN] Failed: {plugin_name}")
            raise e
