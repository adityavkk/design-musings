"""One module per lamp. Each has a build() that returns a lampkit.model.Lamp."""
import pathlib
from importlib import import_module

ORDER = ["ariake", "hozuki", "noren", "bonbori", "goban", "usagi", "sudare", "yukiguni", "teru", "yukimi", "chahakobi", "odawara", "fugu", "musubibumi", "hotaru", "kumo", "kotatsu", "kingyo", "kiridansu", "koma", "yakata"]

# The first twelve, plain paper lanterns. They have a page of their own, and their files are in studies/.
TWELVE = ["drum", "pear", "gourd", "saucer", "pebble", "stack", "egg", "dome", "orchard", "handbell", "square", "waist"]

HERE = pathlib.Path(__file__).parents[1]


def home(key):
    """The folder with the print files and the page of a lamp."""
    return HERE / "studies" if key in TWELVE else HERE


def load(key):
    return import_module(f"designs.{key}").build()
