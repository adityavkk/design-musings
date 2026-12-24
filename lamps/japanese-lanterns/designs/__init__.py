"""One module per lamp. Each has a build() that returns a lampkit.model.Lamp."""
from importlib import import_module

ORDER = ["ariake", "hozuki", "bonbori", "usagi", "sudare", "teru", "yukimi", "odawara", "fugu", "hotaru", "kumo", "kotatsu", "kingyo", "koma", "yakata"]


def load(key):
    return import_module(f"designs.{key}").build()
