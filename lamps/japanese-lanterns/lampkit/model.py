"""What a lamp is made of.

All lengths are millimetres. The finished lamp stands on z = 0, its middle on the z axis, its front
towards negative y.
"""
from dataclasses import dataclass, field

import numpy as np
from manifold3d import Manifold

COLOURS = ("white", "black")


def move(x=0.0, y=0.0, z=0.0, turn=0.0, tip=0.0, roll=0.0):
    """4x4 matrix: roll about x, then tip about y, then turn about z (degrees), then shift."""
    a, b, c = np.radians([roll, tip, turn])
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    m = np.eye(4)
    m[:3, :3] = rz @ ry @ rx
    m[:3, 3] = x, y, z
    return m


@dataclass
class Part:
    name: str  # file name, lower case with hyphens
    title: str  # what a person calls it
    colour: str  # "white" or "black"
    solid: Manifold  # as it lies on the print bed: z = 0 is the bed
    places: list = field(default_factory=lambda: [np.eye(4)])  # one matrix per copy, bed to lamp
    explode: tuple = (0, 0, 0)  # how far a copy moves when the lamp comes apart; a list gives one per copy
    note: str = ""  # one sentence on printing or fitting it
    bridge: float = 0.0  # widest gap in mm the printer has to span in this part; keep it under 12
    scatter: float = 0.0  # black parts up to this many mm before it throw no shadow on it, because light comes in from all sides

    @property
    def count(self):
        return len(self.places)

    def placed(self):
        """Every copy where it belongs on the finished lamp."""
        return [self.solid.transform(np.asarray(m, float)[:3]) for m in self.places]

    def explodes(self):
        e = self.explode
        return [tuple(v) for v in e] if e and not np.isscalar(e[0]) else [tuple(e)] * self.count


@dataclass
class Move:
    """Something the finished lamp can do. At amount 1 the parts have made the whole turn and the whole shift."""

    title: str  # what a person does: "Turn the cover"
    parts: tuple  # names of the parts that move together
    turn: float = 0.0  # degrees around `axis`, which runs through `pivot`
    shift: tuple = (0, 0, 0)
    axis: tuple = (0, 0, 1)
    pivot: tuple = (0, 0, 0)  # the point that stays in place while the parts turn, a hinge for example
    share: tuple = ()  # how much of the move each part makes, in the order of `parts`; empty means all of it

    def at(self, amount, part=None):
        """4x4 matrix of one part (or of a part that makes the whole move) at this amount."""
        if self.share and part is not None:
            amount = amount * self.share[self.parts.index(part)]
        k = np.asarray(self.axis, float) / np.linalg.norm(self.axis)
        a, cross = np.radians(amount * self.turn), np.cross(np.eye(3), k)
        m = np.eye(4)
        m[:3, :3] = np.eye(3) + np.sin(a) * cross + (1 - np.cos(a)) * cross @ cross
        m[:3, 3] = np.asarray(self.pivot) - m[:3, :3] @ self.pivot + amount * np.asarray(self.shift, float)
        return m


@dataclass
class Lamp:
    key: str  # folder and file name
    name: str
    japanese: str
    parts: list
    flame: tuple  # where the light is, on the finished lamp
    moves: list = field(default_factory=list)
    # For the small line drawing: `lines` are thin parts as (colour, radius, points), where radius 0 means the edge
    # of a thin sheet. `solids` replace the parts that are cut into layers, as (colour, solid).
    sketch: dict = field(default_factory=dict)
    stem: tuple = (0, 0, 1)  # from the foot of the light to its flame: up, unless it lies on its side
    trial: Manifold = None  # a small print that shows whether a fit is right before the long prints start; becomes fit-test.stl

    def solids(self, colour=None):
        return [m for p in self.parts if colour in (None, p.colour) for m in p.placed()]

    def bounds(self):
        b = np.array([m.bounding_box() for m in self.solids()])
        return np.r_[b[:, :3].min(0), b[:, 3:].max(0)]
