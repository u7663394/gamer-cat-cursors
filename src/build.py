#!/usr/bin/env python3
"""Export the Gamer Cat sprite into desktop cursor formats and an offline preview."""
import base64
import io
import json
import plistlib
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from gif_preview import PREVIEW_FILENAME, save_gif
from poses import POSES, crisp_pixels, draw_pose, load_poses

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
VERSION = "1.0"
SIZES = (32, 48, 64, 96)
PREVIEW_RESOLUTION = 112
DISPLAY_RESOLUTIONS = sorted(set(SIZES) | {size * 2 for size in SIZES})
FRAME_COUNT = 4
INK = "#241c20"
CREAM = "#fff0d9"
MINT = "#91d4c0"
PINK = "#ec8c78"
GOLD = "#f5c680"

# Stable names, browser labels, Windows scheme slots, and base frame durations.
STATES = (
    ("arrow", "普通选择", "Arrow", 167),
    ("link", "链接选择", "Hand", 150),
    ("wait", "等待", "Wait", 100),
    ("progress", "后台运行", "AppStarting", 117),
    ("help", "帮助选择", "Help", 167),
    ("blocked", "不可用", "No", 183),
    ("text", "文字选择", "IBeam", 217),
    ("precision", "精确选择", "Crosshair", 200),
    ("pen", "手写", "NWPen", 167),
    ("move", "移动", "SizeAll", 150),
    ("resize-ns", "垂直缩放", "SizeNS", 183),
    ("resize-ew", "水平缩放", "SizeWE", 183),
    ("resize-nwse", "左斜缩放", "SizeNWSE", 183),
    ("resize-nesw", "右斜缩放", "SizeNESW", 183),
    ("alternate", "备用选择", "UpArrow", 167),
    ("location", "位置选择", "Pin", 167),
    ("person", "人物选择", "Person", 167),
    ("grab", "抓取", None, 150),
)

POINTER_HOT = {
    "arrow": (2, 2), "progress": (2, 2), "help": (2, 2), "location": (2, 2),
    "person": (2, 2), "link": (5, 2), "pen": (2, 14), "alternate": (7, 2),
}
CENTER_OFFSET = (-5, -4)
CENTER_HOT = (15 + CENTER_OFFSET[0], 14 + CENTER_OFFSET[1])
COMPACT_STATES = {"wait", "grab"}
COMPACT_HOT = (7, 7)
X_NAMES = {
    "arrow": "default left_ptr arrow top_left_arrow",
    "link": "pointer hand hand1 hand2 pointing_hand",
    "wait": "wait watch clock",
    "progress": "progress left_ptr_watch",
    "help": "help question_arrow whats_this left_ptr_help",
    "blocked": "not-allowed crossed_circle forbidden no-drop",
    "text": "text xterm ibeam vertical-text",
    "precision": "crosshair cross tcross cell",
    "pen": "pencil draft",
    "move": "move fleur size_all all-scroll",
    "resize-ns": "ns-resize size_ver sb_v_double_arrow n-resize s-resize row-resize",
    "resize-ew": "ew-resize size_hor sb_h_double_arrow e-resize w-resize col-resize",
    "resize-nwse": "nwse-resize size_fdiag nw-resize se-resize top_left_corner bottom_right_corner",
    "resize-nesw": "nesw-resize size_bdiag ne-resize sw-resize top_right_corner bottom_left_corner",
    "alternate": "up-arrow up_arrow center_ptr",
    "location": "context-menu context_menu",
    "person": "alias link",
    "grab": "grab grabbing openhand closedhand dnd-move",
}
CAPE_IDS = {
    "coregraphics.Arrow": "arrow",
    "coregraphics.IBeam": "text",
    "coregraphics.IBeamXOR": "text",
    "coregraphics.Wait": "wait",
    "coregraphics.Move": "move",
    "coregraphics.ArrowCtx": "location",
    "coregraphics.Alias": "person",
    "cursor.2": "link", "cursor.3": "blocked", "cursor.4": "progress",
    "cursor.7": "precision", "cursor.8": "precision",
    "cursor.11": "grab", "cursor.12": "grab", "cursor.13": "link",
    "cursor.19": "resize-ew", "cursor.23": "resize-ns",
    "cursor.24": "location", "cursor.26": "text",
    "cursor.28": "resize-ew", "cursor.30": "resize-nesw",
    "cursor.32": "resize-ns", "cursor.34": "resize-nwse", "cursor.40": "help",
}


def outlined_symbol(shape, accent):
    alpha = shape.getchannel("A")
    # Add a cream rim around dark pixels so symbols work over a dark desktop.
    rim = alpha.filter(ImageFilter.MaxFilter(3))
    result = Image.new("RGBA", shape.size, CREAM)
    result.putalpha(rim)
    fill = Image.new("RGBA", shape.size, accent)
    fill.putalpha(alpha)
    result.alpha_composite(fill)
    return result


def draw_symbol(name, frame):
    shape = Image.new("RGBA", (32, 32))
    draw = ImageDraw.Draw(shape)
    accent = MINT

    if name in ("arrow", "help", "progress", "location", "person"):
        draw.polygon([(2,2),(2,15),(5,12),(8,17),(11,15),(8,10),(13,10)], fill="white")
        accent = CREAM
    elif name == "link":
        draw.polygon([(4,3),(5,2),(7,3),(7,8),(9,7),(14,8),(14,15),(11,19),
                      (6,19),(3,16),(1,12),(2,10),(4,12)], fill="white")
    elif name == "alternate":
        draw.polygon([(7,2),(1,9),(5,9),(5,17),(9,17),(9,9),(13,9)], fill="white")
        accent = GOLD
    elif name == "pen":
        draw.polygon([(2,14),(3,9),(11,1),(15,5),(7,13)], fill="white")
        accent = GOLD
    elif name == "text":
        for bounds in ((11,7,19,9), (14,9,16,19), (11,19,19,21)):
            draw.rectangle(bounds, fill="white")
        accent = CREAM
    elif name == "precision":
        for bounds in ((14,6,16,11),(14,17,16,22),(7,13,12,15),(18,13,23,15),(15,14,15,14)):
            draw.rectangle(bounds, fill="white")
    elif name == "wait":
        draw.ellipse((1,1,13,13), fill=CREAM)
        draw.ellipse((2,2,12,12), fill=INK)
        draw.ellipse((3,3,11,11), fill=GOLD)
        hand = ((7,4), (10,7), (7,10), (4,7))[frame]
        draw.line((7,7,*hand), fill=INK, width=1)
        return shape
    elif name == "blocked":
        draw.ellipse((7,6,23,22), outline="white", width=2)
        draw.line((10,19,20,9), fill="white", width=3)
        accent = PINK
    elif name == "grab":
        draw.polygon([(8,12),(8,9),(10,8),(12,9),(13,7),(15,7),(16,9),(18,8),
                      (20,10),(22,10),(23,12),(22,18),(19,21),(13,21),(10,18),
                      (7,16),(7,14)], fill="white")
    elif name == "move":
        draw.line((6,14,24,14), fill="white", width=3)
        draw.line((15,5,15,23), fill="white", width=3)
        for head in (
            [(15,5),(11,10),(19,10)],
            [(15,23),(11,18),(19,18)],
            [(6,14),(11,10),(11,18)],
            [(24,14),(19,10),(19,18)],
        ):
            draw.polygon(head, fill="white")
    else:
        # Horizontal bar with arrowheads, rotated around the stable center.
        draw.polygon([(6,14),(12,8),(12,12),(18,12),(18,8),(24,14),(18,20),
                      (18,16),(12,16),(12,20)], fill="white")
        angle = {"resize-ns":90,"resize-ew":0,"resize-nwse":-45,"resize-nesw":45}[name]
        shape = shape.rotate(angle, center=(15.5,14.5))
    symbol = outlined_symbol(shape, INK)
    fill = Image.new("RGBA", shape.size, accent)
    fill.putalpha(shape.getchannel("A").filter(ImageFilter.MinFilter(3)))
    symbol.alpha_composite(fill)
    if name == "grab":
        detail = ImageDraw.Draw(symbol)
        for x, y in ((11,11),(15,10),(19,12)):
            detail.line((x,y,x,y+2), fill=INK)
    small_symbol = {
        "help": ("010/101/001/010/000/010", GOLD),
        "location": ("010/101/101/111/010/010", MINT),
        "person": ("010/111/010/000/111/111", PINK),
    }
    if name in small_symbol:
        pattern, color = small_symbol[name]
        badge = Image.new("RGBA", shape.size)
        badge_draw = ImageDraw.Draw(badge)
        for y, row in enumerate(pattern.split("/"), 4):
            for x, pixel in enumerate(row, 19):
                if pixel == "1":
                    badge_draw.point((x,y), fill=color)
        symbol.alpha_composite(outlined_symbol(badge, INK))
        symbol.alpha_composite(badge)
    if name == "progress":
        badge = Image.new("RGBA", shape.size)
        badge_draw = ImageDraw.Draw(badge)
        badge_draw.ellipse((17,2,24,9), outline=GOLD)
        badge_draw.point(((20,3),(23,5),(20,8),(18,5))[frame], fill=MINT)
        symbol.alpha_composite(badge)
    return symbol


def draw_frame(name, art, frame, size):
    image = Image.new("RGBA", (size, size))
    cat, origin = draw_pose(name, art, frame, size)
    if not (0 <= origin[0] <= size - cat.width and 0 <= origin[1] <= size - cat.height):
        raise ValueError(f"{name} frame {frame + 1} extends beyond the cursor")
    image.alpha_composite(cat, origin)
    # Keep the headset visible on dark backgrounds without touching the glyph.
    outline = Image.new("RGBA", image.size, "#827576")
    edge = ImageFilter.MaxFilter(2 * max(1, round(size / 56)) + 1)
    outline.putalpha(image.getchannel("A").filter(edge))
    outline.alpha_composite(image)
    glyph = draw_symbol(name, frame)
    symbol = Image.new("RGBA", (32, 32))
    if name == "wait":
        symbol = glyph
    elif name == "grab":
        # Leave room below the glyph for the headset on the wide pose.
        glyph = glyph.crop(glyph.getbbox()).resize((13, 13), Image.Resampling.NEAREST)
        symbol.alpha_composite(glyph, (1, 1))
    else:
        offset = (0, 0) if name in POINTER_HOT else CENTER_OFFSET
        symbol.alpha_composite(glyph, offset)
    outline.alpha_composite(symbol.resize(outline.size, Image.Resampling.NEAREST))
    return outline


def scale_hotspot(name, size):
    hot = COMPACT_HOT if name in COMPACT_STATES else POINTER_HOT.get(name, CENTER_HOT)
    return tuple((value * size + 16) // 32 for value in hot)


def png(image):
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def vertical_frames(frames):
    size = frames[0].width
    image = Image.new("RGBA", (size, size * len(frames)))
    for index, frame in enumerate(frames):
        image.paste(frame, (0, index * size))
    return image


def cur(frame, hot):
    size = frame.width
    scan = ((size + 31) // 32) * 4
    bottom_up = frame.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    bitmap = bottom_up.tobytes("raw", "BGRA")
    and_mask = bytearray(scan * size)
    opacity = bottom_up.getchannel("A").tobytes()
    for index, alpha in enumerate(opacity):
        if alpha == 0:
            row, column = divmod(index, size)
            and_mask[row * scan + column // 8] |= 128 >> (column % 8)
    dib = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0,
                      len(bitmap) + len(and_mask), 0, 0, 0, 0)
    data = dib + bitmap + and_mask
    return (struct.pack("<HHH", 0, 2, 1)
            + struct.pack("<BBBBHHII", size, size, 0, 0, *hot, len(data), 22)
            + data)


def riff_chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")


def ani(frames, hot, milliseconds):
    size = frames[0].width
    count = len(frames)
    ticks = round(milliseconds * 60 / 1000)
    header = struct.pack("<9I", 36, count, count, size, size, 32, 1, ticks, 1)
    icons = b"".join(riff_chunk(b"icon", cur(frame, hot)) for frame in frames)
    return riff_chunk(b"RIFF", b"ACON" + riff_chunk(b"anih", header)
                      + riff_chunk(b"LIST", b"fram" + icons))


def build_platforms(package, all_frames, work):
    for size in SIZES:
        windows = package / "Windows" / str(size)
        windows.mkdir(parents=True)
        cape = {"Author": "Gamer Cat", "CapeName": f"Gamer Cat · {size}px",
                "CapeVersion": float(VERSION), "Cloud": False, "HiDPI": True,
                "Identifier": f"art.gamercat.cursors.{size}",
                "MinimumVersion": 2.0, "Version": 2.0}
        definitions = {}
        for name, _, windows_key, delay in STATES:
            frames = all_frames[size][name]
            hot = scale_hotspot(name, size)
            if windows_key:
                (windows / f"{name}.ani").write_bytes(ani(frames, hot, delay))
            if name in CAPE_IDS.values():
                definitions[name] = {
                    "FrameCount": len(frames), "FrameDuration": delay / 1000,
                    "HotSpotX": hot[0], "HotSpotY": hot[1],
                    "PointsWide": size, "PointsHigh": size,
                    "Representations": [png(vertical_frames(frames)),
                                        png(vertical_frames(all_frames[size * 2][name]))],
                }
        cape["Cursors"] = {"com.apple." + ident: definitions[name] for ident, name in CAPE_IDS.items()}
        path = package / "macOS" / f"GamerCat-{size}px.cape"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(plistlib.dumps(cape))

    theme = package / "Linux" / "Gamer-Cat"
    target = theme / "cursors"
    target.mkdir(parents=True)
    (theme / "index.theme").write_text(
        "[Icon Theme]\nName=Gamer Cat\nComment=Animated pixel cat cursors\n", encoding="utf-8"
    )
    converter = shutil.which("xcursorgen")
    if not converter and Path("/opt/X11/bin/xcursorgen").is_file():
        converter = "/opt/X11/bin/xcursorgen"
    if not converter:
        raise RuntimeError("Install xcursorgen to build the Linux cursor theme.")
    for name, _, _, delay in STATES:
        lines = []
        for size in SIZES:
            x, y = scale_hotspot(name, size)
            for index, frame in enumerate(all_frames[size][name]):
                filename = f"frame-{size}-{index}.png"
                (work / filename).write_bytes(png(frame))
                lines.append(f"{size} {x} {y} {filename} {delay}")
        primary, *aliases = X_NAMES[name].split()
        config = work / "cursor.conf"
        config.write_text("\n".join(lines) + "\n", encoding="ascii")
        subprocess.run([converter, config.name, str(target / primary)], cwd=work, check=True)
        for alias in aliases:
            shutil.copyfile(target / primary, target / alias)


def preview_data(all_frames):
    return [
        {"name": name, "label": label, "pose": POSES[name].label, "delay": delay,
         "frames": {size: [base64.b64encode(png(f)).decode("ascii")
                           for f in all_frames[size][name]] for size in DISPLAY_RESOLUTIONS},
         "hot": {size: scale_hotspot(name, size) for size in SIZES}}
        for name, label, _, delay in STATES
    ]


def build_preview(package, frames, sprite):
    data = json.dumps(preview_data(frames), ensure_ascii=False, separators=(",", ":"))
    template = (SOURCE / "preview.template.html").read_text(encoding="utf-8")
    hero_size = (sprite.width * 4, sprite.height * 4)
    hero = base64.b64encode(png(sprite.resize(hero_size, Image.Resampling.NEAREST))).decode("ascii")
    favicon = base64.b64encode(png(sprite)).decode("ascii")
    (package / "preview.html").write_text(
        template.replace("__CURSOR_DATA__", data).replace("__HERO__", hero)
        .replace("__FAVICON__", favicon).replace("__VERSION__", VERSION), encoding="utf-8"
    )

    save_gif(package / "preview.gif", frames[PREVIEW_RESOLUTION], STATES, PREVIEW_RESOLUTION, FRAME_COUNT)


def main():
    artwork = load_poses(SOURCE)
    portrait = artwork["arrow"]
    sprite = crisp_pixels(portrait, (round(64 * portrait.width / portrait.height), 64))
    frames = {
        size: {
            name: [draw_frame(name, artwork[name], index, size) for index in range(FRAME_COUNT)]
            for name, _, _, _ in STATES
        }
        for size in sorted({*DISPLAY_RESOLUTIONS, PREVIEW_RESOLUTION})
    }
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        package = work / "Gamer-Cat-Cursors"
        package.mkdir()
        build_platforms(package, frames, work)
        build_preview(package, frames, sprite)
        for source, dest in (
            ("README.md", "README.md"),
            ("Install-GamerCat.ps1", "Windows/Install-GamerCat.ps1"),
            ("install.sh", "Linux/install.sh"),
        ):
            shutil.copy2(SOURCE / source, package / dest)
        shutil.copy2(ROOT / "LICENSE", package / "LICENSE")
        shutil.make_archive(str(ROOT / f"{package.name}-v{VERSION}"), "zip", work, package.name)
        for filename in ("preview.html", "preview.gif"):
            shutil.copy2(package / filename, ROOT / filename)
        shutil.copy2(package / "preview.gif", ROOT / PREVIEW_FILENAME)


if __name__ == "__main__":
    main()
