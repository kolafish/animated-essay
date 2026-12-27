"""Round eyeballs with a chestnut iris, limbal ring and two studio glints."""

from math import asin

import numpy as np

from .clay import color_attribute, grid, material, rgb, smooth


class Eye:
    radius = 40

    def __init__(self, head, side, glass):
        self.head, self.side = head, side
        x, z = head.span, head.eye
        slope = (head.depth(x + 1, z) - head.depth(x - 1, z)) / 2
        self.cx = x - 32 * slope / np.sqrt(1 + slope * slope)
        self.cy = head.depth(x, z) + np.sqrt(self.radius**2 - (x - self.cx) ** 2) - 2
        self.yaw = asin((x - self.cx + 0.5) / self.radius)
        self.globe = self.build(glass)

    def front(self, x, z):
        r2 = (x - self.cx) ** 2 + (z - self.head.eye) ** 2
        return self.cy - np.sqrt(np.maximum(0, self.radius**2 - r2))

    def build(self, glass):
        # The polar axis runs through the pupil. Densely sample the front
        # of the sphere so that the two highlights stay round in close-ups.
        h = self.head
        cols = 144
        theta = np.r_[np.linspace(0.004, 0.53, 56), np.linspace(0.56, np.pi - 0.07, 31)]
        a, t = np.meshgrid(np.arange(cols) * 2 * np.pi / cols, theta)
        r = self.radius * np.sin(t)
        x, y, z = r * np.cos(a), -self.radius * np.cos(t), r * np.sin(a)
        xyz = np.stack((x, y, z), -1).reshape(-1, 3)
        xyz = np.vstack((xyz, [0, -self.radius, 0], [0, self.radius, 0]))
        n = len(theta) * cols
        faces = grid(len(theta), cols, wrap=True, reverse=True)
        for i in range(cols):
            j = (i + 1) % cols
            faces.append((n, i, j))
            faces.append((n + 1, n - cols + j, n - cols + i))
        pivot = np.array([self.side * self.cx, self.cy, h.eye])
        obj = h.model("眼球 · 转动", xyz + pivot, faces, glass, pivot, side=self.side)
        obj["初始偏角"] = self.side * self.yaw
        x, y, z = xyz.T
        r = np.where(y < 0, np.hypot(x, z), self.radius)
        iris = 14.8 if h.mom else 18.3

        def mix(a, b, fraction):
            return a + (b - a) * fraction[:, None]

        def color(s):
            return np.array(rgb(s))

        # The caramel crescent below a deep brown pupil catches the winter sun.
        light = smooth(5, -13, z) * (0.88 + 0.12 * np.cos(39 * np.arctan2(z, x)))
        coat = mix(color("30191B"), color("B56A36" if h.mom else "90502A"), light)
        coat = mix(coat, color("26161A"), smooth(iris - 3.5, iris - 1.5, r))
        coat = mix(coat, color("170F19"), smooth(iris * 0.72, iris * 0.64, r))
        coat = mix(coat, color("FFF6E9"), smooth(iris - 0.5, iris + 0.4, r))
        for dx, dz, size, strength in [(-4.1, 5.0, 3.2, 2.2), (4.9, -2.7, 1.45, 1.45)]:
            if h.mom:
                # Keep both catches visible in the shallower aperture.
                dz *= 0.77
                size *= 0.90
            spot = smooth(size + 0.5, size - 0.5, np.hypot(x - dx, z - dz)) * (y < 0)
            coat = mix(coat, np.array([strength, strength, strength, 1]), spot)
        color_attribute(obj, coat)
        return obj


def build(head):
    glass = material(head.prefix + "eyes · 琥珀", "57362B", vertex=True)
    return [Eye(head, s, glass) for s in (-1, 1)]
