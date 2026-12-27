"""Shared Blender sculpt with individually fitted everyday outfits.

Coordinates for templates are the 1024 x 1536 source illustrations.
The four regular looks share the winter sculpt and keep their own
animated brows, lids and lashes.
"""

import argparse
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import heads
import studio
from face_rig.clay import color_attribute, material

BASE = Path(__file__).resolve().parent
LINEUP_ASPECT = 2.28
FINAL_HEIGHT = 1536
NAMES = [
    "00-grey-sweatshirt",
    "01-striped-knit",
    "02-olive-cargo",
    "03-grey-cardigan",
    "04-white-parka",
]
DESIGNS = [
    "猫咪卫衣 · 青绿运动裤",
    "条纹针织衫 · 米白牛仔裤",
    "白色长袖 · 橄榄绿工装裤",
    "麻花开衫 · 深蓝牛仔裤",
    "白羽绒服 · 米黄雪地靴",
]
SKIN = "eead87"
TOP = ["b9a6ab", "a89173", "f3e9ee", "c5bbbe"]
PANTS = ["205460", "e7d5c6", "736d58", "273651"]
BAGS = ["b7af80", "e8d4bf", "e8d4bf", "e8d4bf"]
SLIDE = [-1.63, -0.82, 0, 0.82, 1.63]
NECK = [
    (267, 444, 547, -9, 50),
    (300, 433, 537, -11, 54),
    (327, 430, 525, -13, 54),
    (351, 426, 518, -14, 53),
    (365, 415, 524, -14, 57),
    (378, 402, 537, -13, 63),
    (391, 389, 552, -11, 73),
    (409, 382, 566, -10, 84),
    (433, 380, 575, -8, 101),
    (464, 379, 580, -7, 115),
]


def power(x, k):
    return np.sign(x) * np.abs(x) ** k


def make_copy(source, target, base, offset):
    variants = {}
    sections = list(source.children)[:2]
    for group in sections:
        child = studio.group(target, group.name.split(".")[0])
        for item in group.objects:
            clone = item.copy()
            # The winter hold is bound to a specific parka. A daily outfit
            # must remain self-contained when appended on its own.
            hold = clone.modifiers.get("发尾随肩")
            if hold:
                clone.modifiers.remove(hold)

            # Key blocks belong to the mesh. Keep each outfit's expressions
            # independent while sharing the shell, globes, ears and hair.
            if item.type == "MESH" and item.data.shape_keys:
                clone.data = item.data.copy()
            variants[item] = clone
            child.objects.link(clone)
    for src, ob in variants.items():
        ob.parent = variants.get(src.parent, base)
        if ob.parent == base:
            ob.location.x += offset
    return variants


class Look:
    def __init__(self, scene, k, master):
        self.k = k
        self.shade = TOP[k]
        self.pants = PANTS[k]
        self.bag = BAGS[k]
        source = (
            studio.REF / "mother.png"
            if k == 0
            else studio.REF / "mother-outfits" / (NAMES[k] + ".png")
        )
        image = bpy.data.images.load(str(source), check_existing=True)
        if image.packed_file is None:
            image.pack()
        studio.TEXTURES[True] = image
        self.image = image
        self.top = studio.group(scene.collection, f"0{k} · {DESIGNS[k]}")
        self.top.asset_mark()
        self.top.asset_data.description = "妈妈 · 黏土脸与八种口型 · " + DESIGNS[k]
        self.base = studio.link(self.top, f"妈妈 · {DESIGNS[k]}", None)
        self.base.empty_display_type = "CIRCLE"
        self.base.empty_display_size = 0.221
        self.base.location.x = SLIDE[k]
        self.top.instance_offset = self.base.location
        self.base["源文件"] = source.name
        self.scale = studio.HEIGHT[True] / (studio.ORIGIN[True][1] - 12)
        self.base["五官定稿"] = "winter-pair.blend / 妈妈"
        self.mom = True
        self.parents = {}
        self.offset = (-14, -11, -11, -11)[k]
        make_copy(master, self.top, self.base, self.offset * self.scale)
        self.section = "look-" + str(k)
        self.i = 0

    def next(self, title):
        self.i += 1
        self.collection = studio.group(self.top, chr(66 + self.i) + " · " + title)
        o = studio.link(self.collection, title, None)
        o.parent = self.base
        o.empty_display_size = 0.025
        self.parents[self.section] = o

    def neckline(self, a):
        """Height of the binding around the shared neck surface."""
        side = power(np.sin(a), 0.88)
        front = np.maximum(0, np.cos(a))
        if self.k == 1:
            # The point of the knitted V sits to the right of centre.
            u = side - 0.215
            dip = 1 - (np.sqrt(u * u + 0.001) + 0.215 * u) / (1 - 0.215**2)
            return 382 + 6 * side + 69 * dip * heads.smooth(0, 0.5, front)
        depth = 31 if self.k == 2 else 26
        return 375 + 7 * side + (depth + 8 * side) * front**1.6

    def bodypart(
        self,
        label,
        rows,
        color,
        *,
        exponent=0.88,
        n=52,
        curve=None,
        step=4,
        tilt=0,
        tex=1.0,
        rough=0.68,
    ):
        """Swept contours in (height,left,right,depth,half-thickness)."""
        y = np.linspace(
            rows[0][0], rows[-1][0], max(11, int((rows[-1][0] - rows[0][0]) / step) + 1)
        )[:, None]
        l, r, dp, rd = heads.hermite(rows, y)
        theta = np.arange(n) * np.pi * 2 / n
        sn, cs = np.sin(theta), np.cos(theta)
        x = 0.5 * (l + r) + 0.5 * (r - l) * power(sn, exponent)
        d = dp - rd * power(cs, exponent)
        y = y + tilt * sn
        x, y, d = np.broadcast_arrays(x, y, d)
        if curve is not None:
            x, y, d, tex = curve(x, y, d, theta)
        if label == DESIGNS[self.k].split(" ·")[0]:
            # Turn the cut edge under the binding. Close the torso on a flat
            # ring inside the chest instead of triangulating across the V.
            x = np.vstack((470 + (x[:1] - 470) * 0.72, x))
            y = np.vstack((np.full_like(y[:1], 460), y))
            d = np.vstack((d[:1] * 0.72, d))
            tex = np.vstack((np.zeros_like(tex[:1]), tex))
        points = np.stack([x, d, y], axis=-1).reshape(-1, 3)
        weight = np.broadcast_to(tex, x.shape).ravel()
        facets = heads.net(n, len(x)) + [
            tuple(range(n - 1, -1, -1)),
            tuple(range(len(points) - n, len(points))),
        ]
        ob = studio.Dressing.put(self, label, points, facets, color, weight, rough)
        if color == self.shade:
            self.woven(ob, x, y, d, a=theta, label=label)
        if label == "颈肩":
            # One skin surface from the shadow under the jaw to the clavicle.
            ob.active_material = bpy.data.materials.get("M • heads • 颈肩") or material(
                "M • heads • 颈肩", "F4B998", vertex=True
            )
            base = np.array(studio.linear("F4B998"))
            tone = np.broadcast_to(base, (*y.shape, 4)).copy()
            jaw = 0.82 + 0.18 * heads.smooth(303, 345, y)
            contact = 1 - 0.105 * heads.smooth(8, 0, self.neckline(theta) - y)
            tone[..., :3] *= (jaw * contact)[..., None]
            color_attribute(ob, tone)
        if label == "左手 · 插兜":
            arm = np.interp(y, [668, 726, 756, 784], [655, 656, 645, 636])
            self.rethread(
                ob, arm + 9 * np.sin(theta), 742 + 13 * np.tanh((y - 739) / 33)
            )
        return ob

    def rethread(self, ob, x, y):
        me = ob.data
        ids = np.empty(len(me.loops), dtype="i")
        me.loops.foreach_get("vertex_index", ids)
        xy = np.column_stack((x.ravel() / 1024, 1 - y.ravel() / 1536)).astype("f")
        me.uv_layers["Cut"].uv.foreach_set("vector", xy[ids].ravel())

    def woven(self, ob, x, y, d, a, label):
        """Extra fabric on deeply folded or hidden areas of the sweater."""
        k = self.k
        me = ob.data
        ids = np.empty(len(me.loops), dtype="i")
        me.loops.foreach_get("vertex_index", ids)
        u = (490, 551, 537, 560)[k] + (32 if k != 3 else 24) * np.sin(a * 4 + y * 0.001)
        v = 488 + np.abs((y - 488 + 179) % 358 - 179)
        if k == 0:
            u = 500 + 16 * np.sin(a * 3.3 + y * 0.001)
        if k == 1:
            u = 553 + 32 * np.sin(a * 4) + 0 * y
            v = np.where(y > 447, y, y + 74)
            v = np.where(v > 704, v - 66, v)
            if label == "领边":
                # The V has a narrow, uninterrupted knit facing.
                u = 470 + np.abs(x - 470)
                v = 457 + y - self.neckline(a)
            elif label == DESIGNS[k].split(" ·")[0]:
                # Continue the horizontal stripes under the edge of the V.
                u = np.where(y < 461, 565 + 7 * np.sin(a * 9), u)
                v = np.where(y < 461, np.maximum(y, 410 + 5 * np.sin(a * 11)), v)
        studio.uv(me, "Twill", u.ravel(), v.ravel(), 1024, 1536, ids)
        m = me.materials[0]
        graph = m.node_tree
        if not graph.nodes.get("Twill"):
            node = graph.nodes.new("ShaderNodeUVMap")
            node.name = "Twill"
            node.location = (-1040, -268)
            node.uv_map = "Twill"
            pic = graph.nodes.new("ShaderNodeTexImage")
            pic.image = self.image
            pic.location = (-810, -311)
            graph.links.new(node.outputs[0], pic.inputs[0])
            blend = next(t for t in graph.nodes if t.label == "边缘过渡")
            graph.links.new(pic.outputs["Color"], blend.inputs[1])
        if label == "领边":
            weight = np.ones_like(x)
        else:
            # Avoid imprinting the gripping hand and visible forearm twice.
            q = np.hypot((y - 518 + 0.82 * (x - 396)) / 60, (x - 380) / 86)
            weight = heads.smooth(0.79, 1.2, q)
            line = np.interp(
                y,
                [458, 501, 536, 603, 682, 744, 780],
                [416, 421, 424, 402, 367, 341, 325],
            )
            weight *= 1.0 - heads.smooth(464, 509, y) * heads.smooth(
                778, 727, y
            ) * heads.smooth(25, 14, abs(x - line))
            q = np.hypot((y - 591 + 1.36 * (x - 354)) / 79, (x - 354) / 45)
            if k != 3:
                weight *= heads.smooth(0.81, 1.1, q)
            if label == "右 · 蓬袖":
                weight *= heads.smooth(
                    1,
                    12,
                    x
                    - np.interp(
                        y,
                        [387, 408, 445, 471, 512, 536, 573, 618, 653, 678],
                        [340, 308, 294, 282, 264, 249, 242, 237, 248, 263],
                    ),
                )
            if label == "左 · 挽袖":
                weight *= heads.smooth(
                    0,
                    12,
                    np.interp(
                        y,
                        [410, 468, 528, 568, 588, 606, 649, 709],
                        [558, 572, 598, 620, 659, 681, 699, 675],
                    )
                    - x,
                )
        if label != "右 · 蓬袖":
            # The right neckline is obscured by curls in the source.
            edge = np.interp(
                y,
                [366, 387, 399, 425, 456, 490, 532, 563, 587, 610],
                [525, 538, 562, 575, 582, 589, 616, 628, 657, 690],
            )
            weight *= heads.smooth(-2, 9, edge - x)
            weight *= heads.smooth(-2, 4, y - 366 - 0.13 * (x - 395))
            if label == "领边":
                weight *= heads.smooth(0, 9, x - 393)
        if label == "右 · 翻起袖口" and k == 3:
            weight = np.ones_like(y)
        if label == "左 · 挽袖" and k == 3:
            weight *= heads.smooth(713, 694, y)
        mask = me.attributes["Pigment"]
        old = np.empty(len(me.vertices), dtype="f")
        mask.data.foreach_get("value", old)
        old[:] = np.minimum(old, weight.ravel())
        if label in (DESIGNS[k].split(" ·")[0], "领边"):
            # Keep every clothing sample on the fabric side of the plate.
            # The exposed neckline is modelled skin, never a second portrait.
            edge = np.interp(
                x,
                [382, 404, 420, 440, 460, 480, 500, 510, 520, 530, 540, 553, 575],
                [
                    [370, 369, 377, 387, 395, 401, 404, 403, 400, 395, 398, 403, 411],
                    [383, 395, 408, 420, 433, 444, 453, 450, 444, 437, 429, 413, 410],
                    [370, 371, 384, 395, 403, 408, 409, 408, 406, 400, 397, 402, 409],
                    [370, 370, 381, 395, 401, 405, 406, 404, 401, 396, 395, 403, 409],
                ][k],
            )
            if k == 1:
                old[:] *= heads.smooth(1, 12, y - edge).ravel()
                if label == "领边":
                    old[:] = 0
            else:
                self.rethread(ob, x, np.maximum(y, edge + 2))
                old[:] *= (
                    1 - heads.smooth(514, 543, x) * heads.smooth(410, 383, y)
                ).ravel()
        mask.data.foreach_set("value", old)

    def oval(self, label, cx, y, depth, w, h, rad, col, tex=1.0, tilt=0, rough=0.54):
        t = np.linspace(-1.56, 1.56, 19)
        rows = np.stack(
            [
                y + h * np.sin(t),
                cx - w * np.cos(t),
                cx + w * np.cos(t),
                np.full_like(t, depth),
                rad * np.cos(t),
            ],
            axis=1,
        )
        return self.bodypart(
            label,
            rows,
            col,
            n=24,
            exponent=0.95,
            tilt=tilt,
            tex=tex,
            step=h / 10,
            rough=rough,
        )

    def knit(self):
        self.next("上衣与衣领")
        k = self.k

        # Neck and upper chest flow into the open round or V neckline.
        self.bodypart("颈肩", NECK, SKIN, tex=0.0, n=112, step=2)
        # A shoulder yoke and a shaped lower edge settling around the belt.
        rows = [
            (368, 399, 499, -5, 49),
            (379, 374, 552, -6, 71),
            (393, 341, 591, -4, 89),
            (413, 329, 608, -3, 107),
            (443, 309, 618, -3, 122),
            (482, 301, 625, -6, 137),
            (520, 305, 628, -9, 147),
            (557, 315, 618, -4, 139),
            (590, 321, 604, -1, 125),
            (619, 322, 600, -1, 119),
            (639, 321, 607, -2, 127),
        ]
        rows += [
            [
                (659, 315, 618, -5, 136),
                (675, 314, 625, -6, 140),
                (695, 316, 616, -3, 133),
                (722, 316, 631, -2, 140),
                (740, 307, 626, 0, 141),
                (752, 302, 614, 0, 140),
                (763, 303, 614, 0, 134),
                (794, 310, 616, 0, 130),
                (800, 323, 609, 0, 123),
            ],
            [
                (671, 315, 614, -5, 135),
                (690, 301, 624, -5, 140),
                (715, 293, 631, -4, 142),
                (734, 289, 628, -5, 142),
                (754, 295, 624, -3, 137),
                (764, 301, 618, -3, 130),
                (767, 309, 611, -2, 123),
            ],
            [
                (658, 321, 611, -4, 132),
                (685, 317, 621, -6, 132),
                (703, 309, 626, -7, 139),
                (717, 313, 622, -6, 137),
                (730, 314, 626, -6, 137),
                (746, 321, 622, -3, 130),
                (753, 326, 611, -3, 122),
            ],
            [
                (651, 320, 608, -5, 132),
                (666, 323, 605, -4, 134),
                (675, 329, 602, -3, 131),
                (685, 331, 604, -4, 130),
                (702, 330, 608, -3, 129),
                (713, 332, 603, -3, 127),
                (716, 340, 595, -1, 121),
            ],
        ][k]

        def yoke(y, a, distance):
            # Both the shirt and the binding follow the neck at the seam.
            # Ease them onto the full shoulder contour below that curve.
            sn, cs = power(np.sin(a), 0.88), power(np.cos(a), 0.88)
            l, r, dp, rd = heads.hermite(NECK, y)
            x = (l + r + (r - l) * sn) * 0.5
            d = dp - rd * cs
            l, r, dp, rd = heads.hermite(rows, y)
            fit = 1 - (1 - np.clip(distance / 30, 0, 1)) ** 2
            x += fit * ((l + r + (r - l) * sn) * 0.5 - x)
            d += fit * (dp - rd * cs - d)
            return x, d

        def cut(x, y, d, a):
            opening = self.neckline(a)
            y = y + (opening + 3 - rows[0][0]) * heads.smooth(535, rows[0][0], y)
            x, d = yoke(y, a, y - opening)
            front = np.cos(a)
            gather = 2.1 * np.sin(a * 12 + y * 0.022) + 1.9 * np.sin(a * 19 - y * 0.023)
            gather += 3.5 * np.cos(y * 0.18 + a * 5) * np.exp(-(((y - 670) / 70) ** 2))
            gather += 0.84 * np.cos(a * 72) * heads.smooth(665, 692, y) if k == 3 else 0
            d = d - gather * front * heads.smooth(5, 28, y - opening)
            hem = np.interp(
                x,
                [285, 352, 429, 497, 544, 597, 636],
                [
                    [30, 42, 34, 16, -2, -31, -58],
                    [26, 38, 1, -36, -46, -26, 4],
                    [37, 49, 28, -17, -34, -19, 2],
                    [-8, -3, 0, 2, 0, -5, -11],
                ][k],
            )
            y = y + heads.smooth(639, rows[-1][0], y) * hem
            # Fade to fabric in occluded strips beneath the hair and hand.
            mask = heads.smooth(
                0,
                12,
                np.interp(
                    y,
                    [368, 385, 401, 428, 482, 541, 603],
                    [495, 542, 566, 588, 609, 620, 622],
                )
                - x,
            )
            mask *= heads.smooth(-6, 5, y - 366 - 0.12 * np.abs(x - 414))
            mask *= heads.smooth(0.67, 0.96, np.hypot((x - 413) / 59, (y - 501) / 65))
            if k == 3:
                for x0, y0 in [
                    (500, 416),
                    (508, 466),
                    (517, 526),
                    (518, 586),
                    (518, 642),
                    (516, 694),
                ]:
                    mask *= heads.smooth(8, 12, np.hypot(x - x0, y - y0))
            return x, y, d, mask

        self.bodypart(
            DESIGNS[k].split(" ·")[0], rows, self.shade, curve=cut, n=108, step=3.1
        )
        if k == 3:
            for j, (x, y, d) in enumerate(
                [
                    (500, 416, -112),
                    (508, 466, -137),
                    (517, 526, -152),
                    (518, 586, -125),
                    (518, 642, -131),
                    (516, 694, -132),
                ]
            ):
                self.oval(
                    f"椰壳扣 {j + 1}",
                    x,
                    y,
                    d - 3,
                    7.45,
                    7.3,
                    5.5,
                    "423635",
                    0.97,
                    rough=0.4,
                )

        # Roll the ribbing inwards around a real opening. A cap spanning
        # the whole ring would cut a polygon across the exposed clavicle.
        n = 160
        a = np.arange(n) * (2 * np.pi / n)
        offset, lift = np.array(
            [
                (0, -1),
                (0.3, 1),
                (1, 2.3),
                (2.2, 2.9),
                (4, 3),
                (6, 2.5),
                (8, 1.3),
                (9, -0.5),
                (9, -3),
                (6, -4),
                (3, -4),
                (1, -3),
            ]
        ).T[:, :, None]
        y = self.neckline(a) + offset
        x, d = yoke(y, a, offset)
        x += lift * np.sin(a)
        d -= lift * np.cos(a)
        points = np.stack([x, d, y], axis=-1).reshape(-1, 3)
        facets = heads.net(n, len(y) + 1)
        facets[-n:] = [tuple(i % len(points) for i in face) for face in facets[-n:]]
        trim = studio.Dressing.put(self, "领边", points, facets, self.shade)
        self.woven(trim, x, y, d, a, "领边")

    def arms(self):
        self.next("衣袖和手")
        k = self.k

        def folds(x, y, d, a):
            sn, cs = np.sin(a), np.cos(a)
            z = y - 0.14 * (x - 312)
            p = (
                3.9 * np.cos(0.17 * z + sn * 2)
                + 2.8 * np.cos(z * 0.23 - 3 * sn)
                + 1.4 * np.sin(a * 9 + y * 0.08)
            ) * np.exp(-(((y - 615) / 90) ** 2))
            x = x + p * sn
            d = d - p * cs
            outer = np.where(
                x < 500,
                x
                - np.interp(
                    y,
                    [385, 413, 451, 500, 526, 556, 594, 641, 664, 676, 692],
                    [335, 306, 286, 262, 257, 244, 232, 236, 245, 255, 287],
                ),
                np.interp(
                    y,
                    [421, 497, 536, 564, 581, 608, 645, 688, 710, 735],
                    [593, 612, 640, 650, 666, 686, 700, 697, 683, 655],
                )
                - x,
            )
            mask = heads.smooth(-5, 5, outer)
            mask *= heads.smooth(0.73, 1.03, np.hypot((x - 416) / 56, (y - 503) / 62))
            return x, y, d, mask

        left = [
            (392, 329, 364, 1, 23),
            (410, 305, 384, -2, 49),
            (436, 289, 390, -5, 60),
            (478, 274, 383, -11, 61),
            (511, 259, 379, -14, 63),
            (532, 258, 370, -17, 61),
            (550, 242, 366, -27, 64),
            (580, 241, 361, -60, 65),
            (605, 235, 356, -91, 66),
            (628, 237, 352, -112, 68),
            (652, 246, 359, -117, 66),
            (672, 262, 349, -115, 57),
            (684, 289, 326, -111, 22),
        ]
        if k == 1:
            left = [(y, l - 5, r + 3, d, w) for y, l, r, d, w in left]
        self.bodypart("右 · 蓬袖", left, self.shade, curve=folds, n=60, step=3)
        right = [
            (409, 566, 599, 20, 18),
            (444, 552, 618, 16, 39),
            (497, 552, 643, 9, 51),
            (533, 565, 654, 6, 49),
            (580, 585, 675, -12, 50),
            (607, 591, 691, -19, 53),
            (628, 602, 689, -27, 52),
            (647, 603, 699, -36, 55),
            (662, 610, 703, -46, 51),
            (685, 613, 698, -53, 46),
            (707, 626, 686, -53, 35),
            (714, 646, 668, -50, 18),
        ]
        if k == 1:
            right = [
                (y + max(0, (y - 570) * 0.14), l, r + 9, d, w + 2)
                for y, l, r, d, w in right
            ]
        if k == 3:
            right = [
                (y + max(0, (y - 580) * 0.23), l, r - 6, d, w)
                for y, l, r, d, w in right
            ]
        self.bodypart("左 · 挽袖", right, self.shade, curve=folds, n=60, step=3)
        wrist = [
            (663, 642, 675, -83, 23),
            (681, 634, 684, -86, 31),
            (704, 629, 682, -83, 31),
            (737, 626, 675, -84, 30),
            (762, 621, 669, -87, 31),
            (775, 604, 664, -88, 34),
            (787, 600, 660, -71, 32),
            (800, 597, 654, -54, 31),
            (819, 593, 640, -35, 26),
            (830, 590, 619, -24, 18),
            (838, 593, 604, -19, 6),
        ]
        if k == 3:
            wrist = [(y - 12, l - 6, r - 7, d, w) for y, l, r, d, w in wrist]

        def tucked(x, y, d, a):
            weight = heads.smooth(9, 23, y - 666) * heads.smooth(
                1,
                9,
                np.interp(y, [661, 709, 778, 817, 852], [697, 706, 670, 651, 648]) - x,
            )
            cover = (679, 686, 681, 720)[k]
            d = d + 62 * heads.smooth(cover + 14, cover - 6, y)
            d = d + 27 * heads.smooth(786 if k == 3 else 805, 830, y)
            return x, y, d, weight

        self.bodypart("左手 · 插兜", wrist, SKIN, n=45, step=2.9, curve=tucked)
        # Raised forearm and cuff, with a hand folded around the canvas strap.
        sleeve = [
            (512, 383, 414, -205, 13),
            (524, 373, 429, -205, 27),
            (550, 344, 412, -196, 36),
            (579, 313, 398, -180, 47),
            (607, 275, 382, -161, 53),
            (635, 254, 361, -148, 48),
            (653, 248, 346, -140, 45),
            (667, 260, 333, -128, 38),
            (677, 280, 314, -117, 21),
        ]
        if k != 3:
            sleeve = [
                (568, 322, 349, -168, 14),
                (582, 300, 362, -171, 33),
                (603, 284, 373, -167, 48),
                (625, 277, 366, -164, 49),
                (651, 276, 357, -153, 42),
                (666, 284, 340, -137, 35),
                (670, 295, 324, -120, 20),
            ]
        self.bodypart("右 · 翻起袖口", sleeve, self.shade, n=54, step=3)
        if k != 3:
            arm = [
                (493, 392, 431, -250, 24),
                (512, 377, 431, -242, 29),
                (543, 351, 411, -235, 30),
                (585, 313, 386, -218, 33),
                (606, 303, 376, -209, 38),
                (623, 306, 362, -204, 33),
                (645, 319, 348, -185, 15),
                (650, 329, 337, -180, 5),
            ]
            if k in (1, 2):
                arm = [
                    (
                        y - max(0, (y - 550) * 0.22),
                        l + max(0, (y - 550) * 0.18),
                        r + 7,
                        d,
                        w,
                    )
                    for y, l, r, d, w in arm
                ]
            self.bodypart("右 · 前臂", arm, SKIN, n=44, step=3)
        palm = [
            (455, 412, 444, -251, 17),
            (469, 395, 453, -253, 31),
            (483, 386, 457, -253, 33),
            (510, 374, 453, -252, 36),
            (530, 368, 435, -244, 34),
            (542, 374, 422, -235, 31),
            (556, 387, 402, -223, 17),
            (559, 393, 398, -219, 6),
        ]
        self.bodypart("右手 · 握包带", palm, SKIN, n=56, step=2.5)
        for j, (cx, cy, w, h) in enumerate(
            [
                (430, 467, 29, 13),
                (436, 484, 29, 14),
                (439, 503, 26, 14),
                (442, 518, 20, 11),
            ],
            1,
        ):
            self.oval(
                "握指 " + str(j), cx, cy, -272 + 1.8 * j, w, h, 18, SKIN, 0.985, tilt=-3
            )

    def tote(self):
        self.next("帆布包与挂饰")
        k = self.k

        def bend(x, y, d, a):
            gathers = np.sin(a * 7 - y * 0.0075) + np.sin(a * 5 + y * 0.03)
            weight = heads.smooth(727, 807, y)
            return x + 0.9 * gathers * weight, y, d + gathers * 3.35 * weight, 0.99

        # The long curved section goes across the shoulder and around
        # behind it. Its two ends are sewn into different sides of the tote.
        back = [
            (389, 320, 346, -32, 20),
            (395, 317, 362, -26, 41),
            (405, 317, 360, -26, 58),
            (426, 321, 351, 38, 33),
            (474, 314, 348, 67, 18),
            (620, 262, 310, 14, 11),
            (677, 255, 299, -18, 12),
            (730, 242, 288, -47, 10),
            (787, 224, 269, -84, 12),
        ]
        if k == 2:
            back = [(y, l - 6, r - 4, d, w) for y, l, r, d, w in back]
        if k == 3:
            back = [(y, l + 11, r + 9, d, w) for y, l, r, d, w in back]
        self.bodypart("包带 · 肩后", back, self.bag, exponent=0.55, n=30, step=5)
        front = [
            (387, 335, 362, -60, 19),
            (393, 333, 376, -76, 26),
            (406, 357, 390, -104, 21),
            (439, 380, 411, -129, 14),
            (465, 396, 425, -159, 12),
            (491, 404, 437, -181, 14),
            (529, 406, 440, -179, 13),
            (555, 400, 432, -171, 12),
            (590, 385, 418, -163, 11),
            (650, 361, 398, -163, 11),
            (706, 344, 376, -158, 13),
            (738, 330, 365, -153, 14),
            (774, 316, 349, -151, 13),
        ]
        if k == 1:
            front = [(y, l + 7, r + 6, d, w) for y, l, r, d, w in front]
        if k == 3:
            front = [(y, l + 9, r + 7, d, w) for y, l, r, d, w in front]
        self.bodypart("包带 · 胸前", front, self.bag, exponent=0.49, n=32, step=2.9)
        bag = [
            [
                (741, 238, 336, -103, 43),
                (753, 231, 354, -105, 50),
                (790, 218, 353, -110, 62),
                (835, 198, 348, -112, 70),
                (877, 182, 342, -114, 76),
                (910, 174, 339, -112, 74),
                (939, 176, 335, -109, 70),
                (965, 191, 329, -108, 62),
                (985, 215, 320, -111, 53),
                (1001, 249, 304, -109, 42),
                (1007, 267, 291, -112, 21),
            ],
            [
                (750, 211, 362, -104, 36),
                (762, 209, 361, -111, 46),
                (810, 198, 358, -113, 45),
                (920, 171, 344, -115, 46),
                (1001, 157, 333, -113, 48),
                (1008, 165, 329, -113, 42),
                (1011, 181, 311, -113, 30),
            ],
            [
                (717, 199, 364, -104, 34),
                (729, 196, 363, -115, 44),
                (780, 183, 356, -115, 47),
                (900, 152, 340, -116, 51),
                (980, 136, 319, -115, 46),
                (991, 146, 310, -113, 45),
                (1000, 176, 286, -110, 41),
                (1004, 215, 251, -109, 26),
            ],
            [
                (710, 229, 389, -103, 38),
                (738, 223, 382, -112, 43),
                (790, 209, 375, -112, 44),
                (923, 171, 349, -114, 49),
                (979, 161, 332, -113, 49),
                (992, 167, 325, -116, 42),
                (998, 197, 310, -115, 32),
            ],
        ][k]
        self.bodypart(
            "帆布袋 · 软折底",
            bag,
            self.bag,
            curve=bend,
            tilt=[7, 16, 15, 15][k],
            exponent=0.52,
            n=64,
            step=3.4,
        )
        if k in (1, 2):
            bx, by = (307, 830) if k == 1 else (313, 805)
            self.oval("小熊 · 脸", bx, by, -172, 24, 22, 21, "b87e52")
            self.oval("小熊 · 鼻", bx - 4, by + 4, -190, 9, 6, 8, "966340")
            self.oval("小熊 · 身体", bx - 4, by + 24, -171, 18, 21, 20, "bd7d47")
            for s in [-1, 1]:
                self.oval("熊耳", bx + 16 * s, by - 15, -171, 9, 10, 11, "c08b5d")
                self.oval("熊脚", bx + 14 * s - 4, by + 34, -186, 11, 11, 12, "bf8853")
            self.oval(
                "绿色钩织挂件",
                354,
                867 if k == 1 else 843,
                -172,
                24,
                29,
                24,
                "686429",
                0.95,
            )
            self.bodypart(
                "挂绳",
                [
                    (737, 330, 337, -174, 3),
                    (764, 327, 335, -177, 5),
                    (801, 329, 337, -185, 5),
                    (834, 341, 352, -180, 6),
                ],
                "80503a",
                n=18,
                step=3,
            )

    def lower(self):
        k = self.k
        self.next("裤装")
        # Back and front yoke bridge the separate articulated legs.
        hip = [
            [
                (742, 366, 569, 3, 89),
                (773, 325, 627, 6, 104),
                (813, 299, 652, 6, 119),
                (844, 288, 651, 8, 133),
                (875, 284, 650, 9, 135),
                (900, 278, 657, 11, 127),
                (925, 289, 656, 11, 110),
                (949, 307, 628, 10, 92),
                (962, 386, 562, 8, 71),
            ],
            [
                (695, 364, 562, 2, 93),
                (722, 329, 596, 3, 108),
                (746, 324, 608, 4, 119),
                (772, 306, 632, 6, 120),
                (816, 293, 656, 6, 124),
                (854, 289, 661, 7, 119),
                (897, 291, 671, 7, 112),
                (912, 332, 617, 7, 91),
                (918, 376, 571, 7, 68),
            ],
            [
                (697, 351, 565, 3, 88),
                (719, 338, 591, 6, 115),
                (742, 323, 609, 4, 118),
                (778, 300, 641, 6, 118),
                (816, 291, 651, 8, 120),
                (864, 287, 662, 10, 128),
                (890, 286, 664, 9, 119),
                (920, 306, 625, 8, 103),
                (942, 343, 588, 7, 74),
                (958, 407, 536, 9, 52),
            ],
            [
                (693, 356, 587, 6, 104),
                (709, 341, 604, 4, 114),
                (747, 327, 623, 2, 117),
                (788, 307, 655, 4, 123),
                (826, 292, 659, 5, 127),
                (871, 282, 673, 6, 122),
                (888, 287, 674, 7, 116),
                (907, 332, 632, 9, 108),
                (916, 389, 578, 7, 86),
            ],
        ][k]

        def hip_mask(x, y, d, a):
            q = np.hypot((x - 640) / 51, (y - 770) / 48)
            mask = heads.smooth(0.12, 0.88, q)
            # Keep the outer hand visible on the forward pocket rim.
            d = d + 21 * (1 - heads.smooth(0.24, 1.27, q))
            if k:
                mask *= heads.smooth(341, 377, x)
            return x, y, d, mask

        self.bodypart("裤腰与前襟", hip, self.pants, curve=hip_mask, n=96, step=3.75)
        if k:
            cx, cy = [(0, 0), (528, 740), (523, 738), (527, 731)][k]
            self.oval("裤腰扣", cx, cy, -119, 8, 8, 6, "9f8874", rough=0.23)
        legs = [
            [
                [
                    (837, 335, 487, 8, 66),
                    (882, 277, 509, 15, 89),
                    (938, 275, 495, 15, 112),
                    (974, 278, 484, 16, 116),
                    (1010, 288, 477, 17, 110),
                    (1066, 302, 465, 16, 98),
                    (1116, 295, 460, 9, 98),
                    (1157, 298, 453, 3, 92),
                    (1194, 308, 456, 5, 88),
                    (1245, 299, 459, 12, 89),
                    (1283, 305, 467, 18, 90),
                    (1319, 328, 463, 21, 84),
                    (1343, 320, 475, 22, 83),
                    (1369, 317, 479, 20, 78),
                    (1383, 325, 473, 18, 75),
                    (1402, 339, 458, 15, 66),
                    (1417, 351, 429, 13, 57),
                ],
                [
                    (829, 489, 617, 13, 68),
                    (871, 464, 643, 14, 84),
                    (911, 465, 658, 15, 96),
                    (948, 471, 669, 13, 108),
                    (986, 479, 678, 8, 111),
                    (1042, 491, 687, 4, 112),
                    (1116, 508, 687, 4, 102),
                    (1159, 520, 704, 4, 103),
                    (1192, 530, 728, 10, 107),
                    (1236, 539, 733, 13, 103),
                    (1296, 548, 733, 22, 98),
                    (1327, 553, 741, 21, 101),
                    (1345, 565, 755, 18, 102),
                    (1370, 579, 758, 9, 99),
                    (1395, 577, 745, 7, 89),
                    (1417, 591, 715, 6, 75),
                    (1432, 610, 695, 6, 60),
                ],
            ],
            [
                [
                    (786, 348, 478, 2, 75),
                    (849, 305, 510, 6, 92),
                    (912, 289, 504, 7, 106),
                    (970, 286, 492, 3, 113),
                    (1031, 288, 483, -4, 111),
                    (1102, 280, 472, -8, 104),
                    (1170, 276, 468, -3, 98),
                    (1250, 276, 466, 3, 99),
                    (1308, 281, 463, 10, 98),
                    (1358, 289, 460, 10, 99),
                    (1386, 295, 455, 9, 96),
                ],
                [
                    (797, 485, 620, 7, 77),
                    (848, 468, 661, 9, 97),
                    (901, 488, 673, 12, 103),
                    (972, 506, 685, 17, 102),
                    (1038, 517, 696, 14, 108),
                    (1108, 526, 705, 11, 109),
                    (1181, 534, 715, 12, 109),
                    (1254, 542, 723, 17, 107),
                    (1329, 550, 729, 20, 104),
                    (1384, 559, 732, 19, 98),
                ],
            ],
            [
                [
                    (803, 349, 489, 4, 65),
                    (856, 302, 508, 4, 98),
                    (899, 281, 499, 4, 111),
                    (951, 275, 488, 8, 113),
                    (982, 277, 481, 11, 111),
                    (1043, 275, 475, 8, 112),
                    (1098, 271, 467, 1, 109),
                    (1141, 265, 464, -5, 106),
                    (1192, 261, 459, -8, 108),
                    (1233, 265, 463, -4, 106),
                    (1263, 274, 467, 3, 109),
                    (1301, 286, 459, 10, 100),
                    (1343, 298, 467, 11, 98),
                    (1366, 306, 468, 11, 96),
                ],
                [
                    (819, 484, 626, 8, 74),
                    (867, 474, 650, 9, 89),
                    (921, 478, 673, 14, 112),
                    (985, 492, 688, 13, 114),
                    (1046, 499, 705, 12, 111),
                    (1109, 505, 709, 8, 111),
                    (1159, 515, 713, 4, 110),
                    (1221, 519, 724, 5, 112),
                    (1298, 539, 733, 12, 109),
                    (1348, 551, 732, 13, 106),
                    (1368, 558, 735, 15, 105),
                ],
            ],
            [
                [
                    (802, 340, 476, 14, 72),
                    (854, 301, 502, 11, 96),
                    (902, 281, 498, 8, 110),
                    (953, 278, 482, 8, 109),
                    (1019, 273, 477, 6, 107),
                    (1084, 271, 469, 1, 102),
                    (1159, 274, 461, 2, 98),
                    (1215, 284, 451, 7, 95),
                    (1273, 295, 446, 9, 88),
                    (1320, 309, 444, 7, 83),
                    (1347, 318, 441, 6, 79),
                    (1357, 324, 436, 6, 77),
                ],
                [
                    (787, 486, 618, 7, 61),
                    (837, 465, 655, 8, 95),
                    (906, 487, 676, 11, 108),
                    (972, 503, 689, 12, 110),
                    (1039, 507, 699, 11, 106),
                    (1098, 510, 710, 5, 108),
                    (1166, 522, 704, 8, 104),
                    (1238, 535, 698, 12, 99),
                    (1292, 541, 694, 13, 95),
                    (1333, 553, 685, 12, 86),
                    (1355, 559, 680, 10, 79),
                ],
            ],
        ][k]
        for j, rows in enumerate(legs):

            def fabric(x, y, d, a, rows=rows, j=j):
                sn, cs = np.sin(a), np.cos(a)
                folds = (
                    np.sin(7 * a + 0.007 * y) * 2.4 + np.sin(a * 13 - y * 0.013) * 1.8
                )
                folds += (
                    np.sin(4 * a + y * 0.12) * 2.9 * np.exp(-(((y - 1185) / 116) ** 2))
                )
                if not k:
                    folds += (
                        3.1
                        * np.cos(y * 0.1 + sn * 4)
                        * np.exp(-(((y - 1327) / 132) ** 2))
                    )
                # Fall from the seam and roll back slightly at the hem.
                folds -= 2.0 * np.exp(-(((y - rows[-1][0] + 16) / 3.2) ** 2))
                folds += 1.1 * np.exp(-(((y - rows[-1][0] + 6) / 5.6) ** 2))
                if k:
                    y = y + heads.smooth(1227, rows[-1][0], y) * (
                        (-12 if j else -9) * sn + 2 * cs
                    )
                wt = np.where(y < 1030, heads.smooth(321, 365, x), 1.0)
                return x + 0.53 * folds * sn, y, d - folds * cs, wt

            self.bodypart(
                ("右" if j == 0 else "左") + "裤腿",
                rows,
                self.pants,
                n=75,
                step=4,
                curve=fabric,
            )
        if k == 2:
            self.bodypart(
                "工装袋 · 右",
                [
                    (873, 344, 431, -74, 9),
                    (893, 330, 446, -75, 13),
                    (918, 302, 437, -77, 15),
                    (1001, 276, 395, -72, 15),
                    (1054, 268, 377, -71, 13),
                    (1071, 278, 366, -71, 7),
                ],
                self.pants,
                tilt=22,
                exponent=0.44,
                n=40,
            )
            self.bodypart(
                "工装袋 · 翻盖",
                [
                    (894, 310, 429, -93, 9),
                    (901, 304, 441, -93, 11),
                    (949, 285, 424, -91, 12),
                    (958, 286, 416, -91, 8),
                ],
                self.pants,
                tilt=23,
                exponent=0.43,
                n=40,
                step=2.7,
            )
            self.bodypart(
                "工装袋 · 左",
                [
                    (894, 638, 664, -44, 12),
                    (925, 627, 686, -46, 15),
                    (999, 648, 704, -36, 17),
                    (1070, 675, 703, -32, 14),
                    (1085, 678, 699, -31, 11),
                ],
                self.pants,
                tilt=-21,
                exponent=0.55,
                n=36,
            )

    def shoes(self):
        self.next("袜与运动鞋")
        k = self.k
        for j in [0, 1]:
            x0 = [(399, 668), (379, 643), (380, 649), (383, 626)][k][j]
            side = "左" if j else "右"
            ankle = "d08759" if not k else "ecdbc3"
            self.bodypart(
                side + " · 短袜",
                [
                    (1318, x0 - 42, x0 + 42, 8, 49),
                    (1354, x0 - 42, x0 + 42, 9, 51),
                    (1383, x0 - 42, x0 + 44, 11, 50),
                    (1421, x0 - 43, x0 + 45, 9, 48),
                    (1444, x0 - 40, x0 + 41, 7, 48),
                ],
                ankle,
                tex=0.9,
                n=44,
            )
            y0 = [(1520, 1525), (1527, 1526), (1520, 1521), (1514, 1511)][k][j]
            xoff = [(399, 672), (380, 650), (380, 660), (383, 625)][k][j]
            if j == 0:
                upper = [
                    (-148, -18, 23, -32, 19),
                    (-142, -33, 32, -25, 37),
                    (-133, -43, 40, -12, 58),
                    (-116, -48, 45, -5, 73),
                    (-93, -51, 53, -14, 85),
                    (-78, -55, 57, -21, 91),
                    (-58, -56, 58, -28, 99),
                    (-44, -61, 57, -39, 115),
                    (-36, -61, 59, -44, 118),
                    (-23, -60, 58, -44, 114),
                ]
                sole = [
                    (-57, -27, 54, 28, 62),
                    (-46, -57, 60, 4, 97),
                    (-31, -62, 62, -42, 118),
                    (-20, -63, 61, -41, 118),
                    (-9, -62, 60, -41, 118),
                    (-4, -58, 56, -39, 116),
                    (0, -55, 54, -37, 109),
                ]
                if k == 0:
                    upper = [
                        (-137, -16, 31, -35, 26),
                        (-131, -27, 44, -26, 43),
                        (-111, -32, 59, -14, 61),
                        (-92, -41, 68, -8, 72),
                        (-76, -51, 74, -15, 92),
                        (-50, -61, 75, -21, 110),
                        (-36, -68, 70, -44, 118),
                        (-23, -70, 61, -43, 116),
                    ]
                    sole = [
                        (-61, 11, 54, 32, 49),
                        (-52, -29, 74, 22, 69),
                        (-45, -40, 76, 10, 89),
                        (-29, -69, 54, -43, 118),
                        (-19, -73, 40, -42, 117),
                        (-9, -71, 39, -41, 112),
                        (0, -62, 36, -40, 109),
                    ]
            else:
                upper = [
                    (-156, 8, 35, -20, 13),
                    (-149, -9, 55, -11, 32),
                    (-136, -31, 65, -5, 55),
                    (-111, -49, 78, -12, 74),
                    (-89, -59, 90, -18, 78),
                    (-76, -64, 101, -22, 78),
                    (-63, -65, 128, -27, 76),
                    (-49, -67, 143, -29, 76),
                    (-36, -65, 151, -31, 76),
                    (-20, -57, 143, -31, 72),
                ]
                sole = [
                    (-56, -61, -19, 10, 32),
                    (-48, -69, 45, -11, 62),
                    (-39, -70, 138, -31, 77),
                    (-30, -70, 152, -32, 80),
                    (-18, -67, 154, -33, 80),
                    (-10, -57, 148, -34, 77),
                    (-4, -37, 138, -31, 72),
                    (0, -25, 122, -31, 63),
                ]
                if k == 0:
                    upper = [
                        (-136, 35, 62, -12, 14),
                        (-131, 14, 75, -12, 33),
                        (-111, -8, 93, -14, 51),
                        (-87, -40, 104, -15, 61),
                        (-68, -46, 125, -22, 74),
                        (-49, -52, 149, -24, 77),
                        (-28, -53, 164, -28, 79),
                        (-21, -51, 167, -29, 80),
                    ]
                    sole = [
                        (-56, -45, 1, 26, 42),
                        (-46, -53, 54, -5, 66),
                        (-37, -55, 137, -26, 81),
                        (-29, -55, 164, -31, 82),
                        (-22, -54, 168, -33, 84),
                        (-11, -38, 166, -31, 83),
                        (-4, 14, 148, -32, 76),
                        (0, 42, 116, -30, 67),
                    ]

            def translate(rows, xoff=xoff, y0=y0):
                return [(y0 + t, xoff + l, xoff + r, d, rd) for t, l, r, d, rd in rows]

            def heel(x, y, d, a, j=j, y0=y0):
                # Squeeze the flexible two-piece outsole near the toe.
                y = y + heads.smooth(y0 - 21, y0, y) * 1.6 * np.sin(
                    a * (13 if j else 15)
                )
                return x, y, d, 0.95

            self.bodypart(
                side + " · 运动鞋面",
                translate(upper),
                "e9d7c6",
                exponent=0.77,
                n=70,
                step=2.2,
            )
            self.bodypart(
                side + " · 防滑鞋底",
                translate(sole),
                "dfa678" if not k else "e5d2c1",
                exponent=0.62,
                n=76,
                step=1.5,
                curve=heel,
            )
            if j:
                for m in range(4):
                    q = m / 3
                    shift = 12 if k == 0 else -5
                    self.oval(
                        side + " · 鞋带",
                        xoff + 48 + 56 * q + shift,
                        y0 - 103 + 39 * q,
                        -90 - 5 * q,
                        24,
                        4.2,
                        5,
                        "ecdccc",
                        0.96,
                        tilt=-5,
                    )
            else:
                for m in range(5):
                    q = m / 4
                    self.oval(
                        side + " · 鞋带",
                        xoff + (6 - 16 * q if not k else 0),
                        y0 - 106 + 50 * q,
                        -98 - 44 * q,
                        25,
                        4.2,
                        6,
                        "ecdccc",
                        0.94,
                        tilt=3 * (-1) ** m,
                    )

    def assemble(self):
        self.knit()
        self.arms()
        self.tote()
        self.lower()
        self.shoes()
        for ob in self.top.all_objects:
            if ob.type != "MESH":
                continue
            if not ob.data.materials[0].name.startswith("M • look"):
                continue
            n = ob.data.materials[0].node_tree.nodes.get("Principled BSDF")
            if n:
                n.inputs["Emission Strength"].default_value = 0.45


def stage():
    bpy.ops.wm.open_mainfile(filepath=str(studio.MODEL))
    scene = bpy.context.scene
    scene.name = "妈妈 · 五套造型"
    original = scene.collection.children["01 • 妈妈"]
    boy = scene.collection.children["02 • 小孩哥"]
    for obj in list(boy.all_objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for grp in list(boy.children):
        bpy.data.collections.remove(grp)
    bpy.data.collections.remove(boy)
    for note in list(bpy.data.texts):
        bpy.data.texts.remove(note)
    bpy.data.orphans_purge(do_recursive=True)
    original.name = "04 · " + DESIGNS[-1]
    original.objects[0].location.x = SLIDE[4]
    original.instance_offset = original.objects[0].location
    stage = scene.collection.children["03 • 棚拍"]
    stage.name = "05 · 棚拍"
    back = stage.objects["暖灰背景"]
    back.scale.x = back.scale.y = 2.05
    back.location.z = -0.004
    camera = scene.camera
    camera.name = "五套造型"
    camera.location = (0, -2.49, 0.923)
    studio.direction(camera, (0, 0, 0.843))
    camera.data.ortho_scale = 4.218
    camera.data.clip_start = 0.025
    scene.render.resolution_x = round(LINEUP_ASPECT * FINAL_HEIGHT)
    scene.render.resolution_y = FINAL_HEIGHT
    scene.render.filepath = "//renders/wardrobe.png"
    scene.render.use_stamp_filename = False
    scene.render.use_persistent_data = True
    for light in list(stage.objects):
        if light.type == "LIGHT" and light.location.y < 0:
            light.data.size *= 1.16
            light.data.energy *= 1.27
    return scene, original, back


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--save", action="store_true")
    p.add_argument("--samples", type=int, default=3)
    p.add_argument("--size", type=int)
    p.add_argument("--metal", action="store_true")
    p.add_argument("--views", nargs="*", default=["all"])
    a = p.parse_args()
    if a.size is None:
        a.size = FINAL_HEIGHT if a.save else 720
    (BASE / "work").mkdir(exist_ok=True)
    folder = BASE / ("renders" if a.save else "work")
    s, master, back = stage()
    variants = []
    for k in range(4):
        print("Assembling", DESIGNS[k], flush=True)
        dress = Look(s, k, master)
        dress.assemble()
        variants.append(dress.top)
    variants.append(master)
    bpy.context.view_layer.update()
    for asset in variants:
        heights = [
            (obj.matrix_world @ Vector(corner)).z
            for obj in asset.all_objects
            if obj.type == "MESH"
            for corner in obj.bound_box
        ]
        low = min(heights)
        asset.objects[0].location.z -= low
        asset.objects[0]["身高参考 m"] = max(heights) - low
        asset.instance_offset = (asset.objects[0].location.x, 0, 0)
    note = bpy.data.texts.new("妈妈 · 造型说明")
    note.write(
        "妈妈 · 五套服装\n\n五套造型共用脸壳、眼球网格、莫比乌斯金环和深栗色大波浪。每套有自己的眼球姿态、眉毛、眼皮、睫缘与口型控制。\n"
        "移动集合顶层空物体调整站位。插袋和握包带为固定姿势。\n"
        "04 冬装的发尾随肩。另做身体绑定前，在追加的副本上调用 face_rig.rest_pose(head) 还原直立姿势。\n"
        + studio.face_rig.GUIDE
    )
    if a.save:
        bpy.context.preferences.filepaths.save_version = 0
        studio.prepare_save()
        bpy.ops.wm.save_as_mainfile(
            filepath=str(BASE / "wardrobe.blend"), compress=True, relative_remap=False
        )
    s.cycles.samples = a.samples
    if a.metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        devices = prefs.get_devices_for_type("METAL")
        for dev in devices:
            dev.use = dev.type == "METAL"
        if any(dev.use for dev in devices):
            s.cycles.device = "GPU"
    for view in a.views:
        for i, collection in enumerate(variants):
            collection.hide_render = view not in ["all", "face"] and i != int(view[0])
            collection.objects[0].location.x = (
                SLIDE[i] if view in ["all", "face"] else 0.0
            )
            collection.objects[0].rotation_euler.z = 0
        back.hide_render = False
        s.render.film_transparent = False
        s.render.image_settings.color_mode = "RGB"
        if view == "all" or view == "face":
            s.render.resolution_x = round(a.size * LINEUP_ASPECT)
            s.render.resolution_y = round(a.size * (0.386 if view == "face" else 1))
            s.camera.location = (0.0, -2.49, 1.51 if view == "face" else 0.923)
            studio.direction(s.camera, (0, 0, s.camera.location.z - 0.08))
            s.camera.data.ortho_scale = 4.218
            filename = "wardrobe" if view == "all" else "wardrobe-faces"
        else:
            k = int(view[0])
            s.camera.data.ortho_scale = 1.729
            s.render.resolution_y = a.size
            s.render.resolution_x = round(a.size * 2 / 3)
            s.camera.location = (0.015, -2.49, 0.84)
            studio.direction(s.camera, (0.015, 0, 0.84))
            filename = NAMES[k]
            if len(view) > 1:
                angle = float(view[1:])
                variants[k].objects[0].rotation_euler.z = np.deg2rad(angle)
                filename += "." + view[1:]
            else:
                back.hide_render = True
                s.render.film_transparent = True
                s.render.image_settings.color_mode = "RGBA"
        s.render.filepath = str(folder / (filename + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
