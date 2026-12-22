import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

import build_lookbook
import contact_sheet
import extract_palette
import frame_stats
import lenses
import styleframe_blender

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "templates" / "art-direction.example.json"


def blocks(path, parts, bars=0):
    image = Image.new("RGB", (100, 100 + 2 * bars), "#000000")
    x = 0
    for colour, width in parts:
        image.paste(Image.new("RGB", (width, 100), colour), (x, bars))
        x += width
    image.save(path)
    return path


def test_palette_recovers_flat_colours_and_shares(tmp_path):
    path = blocks(tmp_path / "a.png", [("#20262A", 60), ("#D9CBB5", 30), ("#C0392B", 10)], bars=20)
    out = tmp_path / "p.json"
    assert extract_palette.main([str(path), "--k", "5", "--json", str(out)]) == 0
    palette = json.loads(out.read_text(encoding="utf-8"))["palette"]
    assert [(c["hex"], c["share"]) for c in palette] == [("#20262A", 0.6), ("#D9CBB5", 0.3), ("#C0392B", 0.1)]


def test_palette_is_deterministic(tmp_path):
    path = tmp_path / "g.png"
    Image.linear_gradient("L").convert("RGB").save(path)
    points = extract_palette.image_to_oklab(path, trim_black=False)
    first = extract_palette.extract(points, k=5, seed=3)
    assert first == extract_palette.extract(points, k=5, seed=3)
    assert sum(c["share"] for c in first) == pytest.approx(1.0, abs=0.001)


def test_palette_rejects_missing_and_transparent_input(tmp_path):
    assert extract_palette.main([str(tmp_path / "none.png")]) == 2
    path = tmp_path / "t.png"
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(path)
    assert extract_palette.main([str(path)]) == 1


def test_frame_stats_key_and_contrast(tmp_path):
    dark = frame_stats.measure(blocks(tmp_path / "d.png", [("#101214", 90), ("#E0E0E0", 10)]))
    light = frame_stats.measure(blocks(tmp_path / "l.png", [("#E8E8E8", 90), ("#404040", 10)]))
    assert dark["key"] == "low" and light["key"] == "high"
    assert dark["cool_fraction"] == 0 and dark["crushed_fraction"] == 0


def test_frame_stats_compares_against_spec(tmp_path):
    spec = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    stats = frame_stats.measure(blocks(tmp_path / "f.png", [("#C9A266", 50), ("#1B1A19", 50)]), spec)
    assert stats["palette"]["shares"]["brass"] == pytest.approx(0.5, abs=0.02)
    assert any("accent" in n for n in frame_stats.judge(stats, spec))


def test_lens_arithmetic():
    # 50 mm on 36 x 24: the textbook 39.6 degrees horizontal and 27.0 vertical.
    assert lenses.angle_of_view(50, 36) == pytest.approx(39.6, abs=0.05)
    assert lenses.angle_of_view(50, 24) == pytest.approx(27.0, abs=0.05)
    assert lenses.distance_for_width(0.72, 50, 36) == pytest.approx(1.0)
    near, far = lenses.depth_of_field(50, 8, 3.0)
    assert near < 3.0 < far
    hyperfocal_m = (50 * 50 / (8 * 0.03) + 50) / 1000
    near, far = lenses.depth_of_field(50, 8, hyperfocal_m)
    assert far == float("inf") and near == pytest.approx(hyperfocal_m / 2, rel=0.01)


def test_light_powers_hit_ratio_and_exposure():
    powers = styleframe_blender.light_powers(0.004, 0.002, 0.004, 8.0, -1.0, 1.0)
    fill = powers["fill"] * 0.002
    lit = powers["key"] * 0.004 + fill
    assert lit / fill == pytest.approx(8.0)
    assert lit == pytest.approx(0.09)


def test_light_direction_convention():
    assert styleframe_blender.direction(0, 0) == pytest.approx((0, -1, 0))
    assert styleframe_blender.direction(-90, 0) == pytest.approx((-1, 0, 0))


def test_lookbook_pages_pdf_and_markdown(tmp_path):
    assert build_lookbook.main([str(EXAMPLE), "--out", str(tmp_path)]) == 0
    pages = sorted(tmp_path.glob("*.png"))
    assert len(pages) == 7
    with Image.open(pages[0]) as first:
        assert first.size == (1600, 900)
    assert (tmp_path / "look-bible.pdf").read_bytes().startswith(b"%PDF")
    assert "#C9A266" in (tmp_path / "look-bible.md").read_text(encoding="utf-8")


def test_contact_sheet_requires_rights(tmp_path):
    blocks(tmp_path / "a.png", [("#808080", 100)])
    manifest = tmp_path / "m.csv"
    manifest.write_text("file,take,reject,rights\na.png,light,subject,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="rights"):
        contact_sheet.read_manifest(manifest)
    manifest.write_text("file,take,reject,rights\na.png,light,subject,generated\n", encoding="utf-8")
    out = tmp_path / "s.png"
    assert contact_sheet.main([str(manifest), "--out", str(out), "--width", "640", "--columns", "2"]) == 0
    with Image.open(out) as image:
        assert image.width == 640


def test_shipped_manifest_matches_generated_studies(tmp_path):
    script = ROOT / "examples" / "intermediate" / "make_references.py"
    subprocess.run([sys.executable, str(script), "--out", str(tmp_path)], check=True, capture_output=True)
    shutil.copy(ROOT / "templates" / "moodboard-manifest.csv", tmp_path / "template.csv")
    assert len(contact_sheet.read_manifest(tmp_path / "template.csv")) == 2
    assert len(contact_sheet.read_manifest(tmp_path / "manifest.csv")) == 4


CLI = sorted(p for p in (ROOT / "scripts").glob("*.py") if p.name != "validate.py")
CLI += sorted((ROOT / "examples").rglob("*.py"))


@pytest.mark.parametrize("script", CLI, ids=lambda p: p.name)
def test_help_exits_zero(script):
    done = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "usage" in done.stdout.lower()


@pytest.mark.skipif(shutil.which("blender") is None, reason="Blender is not on PATH")
def test_view_drift_standard_transform_is_exact(tmp_path):
    out = tmp_path / "drift.json"
    subprocess.run([shutil.which("blender"), "-b", "-t", "4", "--python-exit-code", "1", "--python",
                    str(ROOT / "scripts" / "view_drift_blender.py"), "--", "--spec", str(EXAMPLE), "--out", str(out)],
                   check=True, capture_output=True)
    for row in json.loads(out.read_text(encoding="utf-8"))["colours"]:
        assert row["results"]["Standard"]["delta_eok"] < 0.005


def test_palette_does_not_depend_on_argument_order(tmp_path):
    a = blocks(tmp_path / "a.png", [("#20262A", 70), ("#D9CBB5", 30)])
    ramp = tmp_path / "b.png"
    Image.linear_gradient("L").convert("RGB").save(ramp)
    results = []
    for order in ([a, ramp], [ramp, a]):
        out = tmp_path / "p.json"
        assert extract_palette.main([*map(str, order), "--json", str(out)]) == 0
        results.append(out.read_text(encoding="utf-8"))
    assert results[0] == results[1]


@pytest.mark.parametrize("focal, stop, focus", [(35, 2.8, 1.5), (85, 4, 1.84), (105, 5.6, 2.3)])
def test_depth_of_field_limits_give_exactly_the_blur_limit(focal, stop, focus):
    """Thin-lens blur disc at a distance d when focused at s: f^2 |d - s| / (N d (s - f))."""
    s = focus * 1000
    for limit in lenses.depth_of_field(focal, stop, focus, 0.03):
        d = limit * 1000
        assert focal**2 * abs(d - s) / (stop * d * (s - focal)) == pytest.approx(0.03, rel=1e-9)


def test_lookbook_paginates_references_instead_of_dropping_them():
    spec = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    spec["references"] = [dict(spec["references"][0], source=f"ref {i}") for i in range(9)]
    assert [n for n, _ in build_lookbook.pages(spec)][-3:] == ["07-references", "08-references-2", "09-references-3"]
    assert "ref 8" in build_lookbook.markdown(spec)


def wide_gamut_profile():
    """A minimal ICC matrix profile with Display P3 primaries (D50 adapted) and gamma 2.2."""
    s15 = lambda v: struct.pack(">i", round(v * 65536))  # noqa: E731
    xyz = lambda *v: b"XYZ \0\0\0\0" + b"".join(map(s15, v))  # noqa: E731
    curve = b"curv\0\0\0\0" + struct.pack(">IH", 1, round(2.2 * 256)) + b"\0\0"
    name = b"desc\0\0\0\0" + struct.pack(">I", 5) + b"test\0" + b"\0" * 78
    name += b"\0" * (-len(name) % 4)
    tags = [(b"desc", name), (b"cprt", b"text\0\0\0\0none\0\0\0\0"), (b"wtpt", xyz(0.9642, 1, 0.8249)),
            (b"rXYZ", xyz(0.51512, 0.24120, -0.00105)), (b"gXYZ", xyz(0.29198, 0.69225, 0.04189)),
            (b"bXYZ", xyz(0.15710, 0.06657, 0.78407)), (b"rTRC", curve), (b"gTRC", curve), (b"bTRC", curve)]
    offset, table, body = 132 + 12 * len(tags), struct.pack(">I", len(tags)), b""
    for key, data in tags:
        table += key + struct.pack(">II", offset + len(body), len(data))
        body += data
    head = struct.pack(">I4sI4s4s4s", offset + len(body), b"\0" * 4, 0x02100000, b"mntr", b"RGB ", b"XYZ ")
    head += struct.pack(">6H", 2026, 1, 1, 0, 0, 0) + b"acsp" + b"\0" * 28 + s15(0.9642) + s15(1) + s15(0.8249)
    return head.ljust(128, b"\0") + table + body


def test_embedded_profile_is_converted_to_srgb(tmp_path):
    path = tmp_path / "p3.png"
    Image.new("RGB", (8, 8), (180, 90, 60)).save(path, icc_profile=wide_gamut_profile())
    with Image.open(path) as image:
        r, g, b = extract_palette.to_srgb(image).getpixel((0, 0))
    # The same numbers in a wider gamut are a more saturated colour once expressed in sRGB.
    assert r > 183 and g < 90 and b < 60


def test_sixteen_bit_images_are_refused(tmp_path, capsys):
    path = tmp_path / "deep.png"
    Image.new("I;16", (8, 8), 40000).save(path)
    assert extract_palette.main([str(path)]) == 1
    assert "not 8-bit" in capsys.readouterr().err


def test_contact_sheet_honours_exif_rotation(tmp_path):
    exif = Image.Exif()
    exif[0x0112] = 6
    Image.new("RGB", (160, 90), "#FFFFFF").save(tmp_path / "phone.jpg", exif=exif)
    (tmp_path / "m.csv").write_text("file,take,reject,rights\nphone.jpg,a,b,own\n", encoding="utf-8")
    sheet = contact_sheet.sheet(contact_sheet.read_manifest(tmp_path / "m.csv"), columns=1, width=480)
    # A landscape file rotated to portrait is pillarboxed, so the cell's left edge is black and its middle white.
    assert sheet.getpixel((30, 200)) == (0, 0, 0) and min(sheet.getpixel((240, 200))) > 250


def test_black_edges_count_when_a_frame_is_judged(tmp_path):
    path = blocks(tmp_path / "f.png", [("#E8E8E8", 100)], bars=100)
    spec = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    assert frame_stats.measure(path)["key"] == "high"
    assert frame_stats.measure(path, spec)["crushed_fraction"] == pytest.approx(2 / 3, abs=0.01)


def test_lookbook_warns_when_text_runs_off_the_page(capsys):
    spec = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    build_lookbook.pages(spec)
    assert capsys.readouterr().err == ""
    spec["texture"]["grain"] = "fine grain " * 200
    build_lookbook.pages(spec)
    assert "06-finish" in capsys.readouterr().err


def test_markdown_bible_carries_every_decision():
    text = build_lookbook.markdown(json.loads(EXAMPLE.read_text(encoding="utf-8")))
    for item in ("low morning window", "the only saturated note", "Slightly above the lid", "180 degree", "oat, brass"):
        assert item in text
