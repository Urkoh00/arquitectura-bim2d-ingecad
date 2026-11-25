# SPDX-License-Identifier: GPL-3.0-or-later
# Summary: standalone regression cases for drafting evidence, without either CAD host.
import importlib.util
import math
import os
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get("WALLDETECT_SOURCE", ROOT / "cad2ingetrazo/engine/walldetect.py"))
SPEC = importlib.util.spec_from_file_location("standalone_walldetect", SOURCE)
DETECTOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DETECTOR)


def faces(intervals, thickness=0.2, bottom=0.0, fragment=None):
    result = []
    for y in (bottom, bottom + thickness):
        for start, end in intervals:
            count = math.ceil((end - start) / fragment) if fragment else 1
            for index in range(count):
                first = start + (end - start) * index / count
                last = start + (end - start) * (index + 1) / count
                result.append((first, y, last, y))
    return result


def arc(center, radius, start, end, count=16):
    points = []
    for index in range(count + 1):
        angle = math.radians(start + (end - start) * index / count)
        points.append((center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)))
    return [(*first, *last) for first, last in zip(points, points[1:])]


def double_swing(start, end, y):
    radius = (end - start) / 2
    return arc((start, y), radius, 0, 90) + arc((end, y), radius, 90, 180)


def fragmented_case():
    walls = faces([(0, 0.32), (1.22, 1.54)], thickness=0.1, fragment=0.08)
    return walls, walls + arc((0.32, 0.1), 0.9, 0, 90)


def unanchored_glazing_case():
    walls = faces([(0, 0.4), (2.4, 2.8)])
    return walls, walls + [(0.2, 0.1, 2, 0.1)]


def double_swing_case():
    walls = faces([(0, 1), (2.8, 4)])
    return walls, walls + double_swing(1, 2.8, 0.2)


def mixed_gaps_case():
    walls = faces([(0, 0.4), (2.4, 3.4), (4.4, 5.4)])
    return walls, walls + [(3.4, 0.1, 4.4, 0.1)]


def recess_case():
    walls = faces([(0, 1.8), (3.6, 5.4)])
    walls += faces([(1.8, 2.1), (3.3, 3.6)], bottom=1)
    walls += [(x, 0, x, 1.2) for x in (1.7, 1.9, 3.5, 3.7)]
    context = walls + arc((2.1, 1.2), 1.2, 0, 90) + [(2.1, 1.2, 2.1, 2.4)]
    return walls, context


def oblique_case():
    angle = math.radians(20)
    direction = (math.cos(angle), math.sin(angle))
    normal = (-direction[1], direction[0])
    borders = []
    starts = []
    for side in (-1, 1):
        origin = (side * 0.15 * normal[0], side * 0.15 * normal[1])
        station = (0.1 - origin[1]) / direction[1]
        start = (origin[0] + station * direction[0], 0.1)
        end = (origin[0] + 4 * direction[0], origin[1] + 4 * direction[1])
        starts.append(start[0])
        borders.append((*start, *end))
    left, right = sorted(starts)
    borders += [(-4, -0.1, 4, -0.1), (-4, 0.1, left, 0.1), (right, 0.1, 4, 0.1)]
    return borders, list(borders)


def adapter_case():
    walls = faces([(0, 1), (2.4, 4)])
    return walls, list(walls)


CASES = {
    "fragmented": fragmented_case,
    "unanchored_glazing": unanchored_glazing_case,
    "double_swing": double_swing_case,
    "mixed_gaps": mixed_gaps_case,
    "recess": recess_case,
    "oblique": oblique_case,
    "adapters": adapter_case,
}


def detect(case):
    walls, context = CASES[case]()
    return DETECTOR.walls_from(walls, 0.07, 0.5, context)


def test_contiguous_short_strokes_form_one_wall():
    walls, openings = detect("fragmented")
    assert len(walls) == 1
    assert walls[0][2] == pytest.approx(0.1)
    assert len(openings) == 1 and openings[0][2] == pytest.approx(0.9)


def test_glazing_must_cross_the_gap_not_just_lie_near_it():
    walls, openings = detect("unanchored_glazing")
    assert len(walls) == 2 and not openings


def test_two_strong_swings_do_not_need_drawn_leaf_lines():
    walls, openings = detect("double_swing")
    assert len(walls) == 1 and len(openings) == 1
    assert openings[0][2] == pytest.approx(1.8)
    assert openings[0][3] == "door"


def test_unsupported_gap_is_split_without_losing_the_evidenced_window():
    walls, openings = detect("mixed_gaps")
    assert len(walls) == 2 and len(openings) == 1
    assert openings[0][2] == pytest.approx(1) and openings[0][3] == "window"


def test_recess_front_is_not_an_extra_opening():
    walls, openings = detect("recess")
    assert len(walls) == 5 and len(openings) == 1
    assert openings[0][2] == pytest.approx(1.2) and openings[0][3] == "door"
    start, end, _ = walls[openings[0][0]]
    assert start[1] == end[1] == pytest.approx(1.1)


def test_oblique_junction_uses_projected_thickness():
    walls, openings = detect("oblique")
    assert len(walls) == 2 and not openings
    sloped = next(wall for wall in walls if abs(wall[0][1] - wall[1][1]) > 0.2)
    assert min(math.hypot(*sloped[0]), math.hypot(*sloped[1])) < 1e-8


def test_optional_evidence_adapter_controls_the_gap_category():
    walls, context = adapter_case()
    seen = []

    def evidence(midpoint, width, direction, thickness):
        seen.append((midpoint, width, direction, thickness))
        return "door", -1, 1

    _, openings = DETECTOR.walls_from(walls, 0.07, 0.5, context, gap_reader=evidence)
    assert seen and len(openings) == 1 and openings[0][3:] == ("door", -1, 1)
    assert seen[-1][1] == pytest.approx(1.4)


def test_optional_jamb_adapter_changes_both_width_and_center():
    walls, context = adapter_case()
    _, openings = DETECTOR.walls_from(
        walls,
        0.07,
        0.5,
        context,
        gap_adjust=lambda midpoint, width, direction, thickness: ((1.75, 0.1), 1.2),
    )
    assert len(openings) == 1
    assert openings[0][1] == pytest.approx(1.75)
    assert openings[0][2] == pytest.approx(1.2)


@pytest.mark.parametrize("arguments", [(), (0.07, 0.5), (0.07, 0.5, None)])
def test_existing_call_signatures_and_default_fallback_are_preserved(arguments):
    lines = faces([(0, 1), (2, 4)])
    walls, openings = DETECTOR.walls_from(lines, *arguments)
    assert len(walls) == 1 and len(openings) == 1
    assert len(openings[0]) == 6 and openings[0][3] == "door"


def test_inputs_are_not_modified():
    walls, context = recess_case()
    before = list(walls), list(context)
    DETECTOR.walls_from(walls, 0.07, 0.5, context)
    assert (walls, context) == before
