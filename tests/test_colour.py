import math

import pytest

import artcolor


def test_contrast_extremes_and_symmetry():
    white, black = (1, 1, 1), (0, 0, 0)
    assert artcolor.contrast(white, black) == pytest.approx(21.0)
    assert artcolor.contrast(black, white) == pytest.approx(21.0)
    assert artcolor.contrast(white, white) == pytest.approx(1.0)


@pytest.mark.parametrize("fg, expected", [("#767676", 4.54), ("#777777", 4.48), ("#FF0000", 4.00), ("#0000FF", 8.59)])
def test_wcag_known_ratios_on_white(fg, expected):
    assert artcolor.contrast(artcolor.parse_hex(fg), (1, 1, 1)) == pytest.approx(expected, abs=0.005)


def test_transfer_function_uses_the_published_threshold():
    assert artcolor.srgb_to_linear(0.04045) == pytest.approx(0.04045 / 12.92)
    assert artcolor.srgb_to_linear(0.5) == pytest.approx(((0.5 + 0.055) / 1.055) ** 2.4)


def test_oklab_known_values_and_round_trip():
    assert artcolor.oklab((1, 1, 1)) == pytest.approx((1.0, 0.0, 0.0), abs=1e-4)
    # CSS Color 4 gives sRGB red as oklch(0.628 0.2577 29.23).
    assert artcolor.oklch((1, 0, 0)) == pytest.approx((0.628, 0.2577, 29.23), abs=0.005)
    for rgb in [(0.2, 0.4, 0.6), (0.9, 0.1, 0.5), (0.01, 0.02, 0.03)]:
        assert artcolor.oklab_to_srgb(artcolor.oklab(rgb)) == pytest.approx(rgb, abs=1e-6)


def test_cvd_matrices_keep_greys_grey_and_collapse_red_green():
    for kind in artcolor.CVD_MATRICES:
        assert artcolor.simulate_cvd((0.5, 0.5, 0.5), kind) == pytest.approx((0.5, 0.5, 0.5), abs=1e-4)
    red, green = artcolor.parse_hex("#B44A3C"), artcolor.parse_hex("#5F7D32")
    seen = artcolor.delta_eok(artcolor.simulate_cvd(red, "deutan"), artcolor.simulate_cvd(green, "deutan"))
    assert seen < artcolor.delta_eok(red, green) / 2


def test_hue_schemes_from_constructed_oklch():
    def colour(h):
        a, b = 0.09 * math.cos(math.radians(h)), 0.09 * math.sin(math.radians(h))
        return artcolor.oklab_to_srgb((0.65, a, b))

    assert artcolor.hue_scheme([(0.5, 0.5, 0.5)]) == "achromatic"
    assert artcolor.hue_scheme([colour(10), colour(25)]) == "monochromatic"
    assert artcolor.hue_scheme([colour(20), colour(90)]) == "analogous"
    assert artcolor.hue_scheme([colour(40), colour(220)]) == "complementary"
    assert artcolor.hue_scheme([colour(30), colour(150), colour(270)]) == "triadic"
    assert artcolor.hue_scheme([colour(30), colour(190), colour(240)]) == "split-complementary"


def test_blackbody_chromaticity_matches_reference_values():
    # Planckian locus points (CIE 1931 2 degree observer), computed with colour-science 0.4.7.
    assert artcolor.kelvin_to_xy(2856) == pytest.approx((0.4476, 0.4074), abs=6e-4)
    assert artcolor.kelvin_to_xy(6500) == pytest.approx((0.3135, 0.3237), abs=6e-4)
    with pytest.raises(ValueError):
        artcolor.kelvin_to_xy(900)


def test_cli_reports_bad_input(capsys):
    assert artcolor.main(["#12", "#000000"]) == 2
    assert "#RRGGBB" in capsys.readouterr().err
