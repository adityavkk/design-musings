"""One module per lamp. Each has a build() that returns a lampkit.model.Lamp."""
from importlib import import_module

ORDER = ["ariake", "hozuki", "noren", "bonbori", "goban", "usagi", "sudare", "yukiguni", "teru", "yukimi", "chahakobi", "odawara", "fugu", "musubibumi", "hotaru", "kumo", "kotatsu", "kingyo", "kiridansu", "koma", "yakata"]


def load(key):
    return import_module(f"designs.{key}").build()
