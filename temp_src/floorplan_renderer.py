import html
import math


SVG_HEADER = '<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'


def _safe_text(value, fallback=""):
    text = str(value).strip() if value is not None else ""
    return text or fallback


def _to_number(value, fallback):
    try:
        number = float(value)
        return number if number > 0 else fallback
    except Exception:
        return fallback


def _parse_house_dimensions(house_dimensions):
    if not house_dimensions:
        return 60.0, 40.0

    if isinstance(house_dimensions, str) and "x" in house_dimensions:
        parts = house_dimensions.lower().replace("ft", "").split("x")
        if len(parts) >= 2:
            return _to_number(parts[0], 60.0), _to_number(parts[1], 40.0)

    if isinstance(house_dimensions, dict):
        return _to_number(house_dimensions.get("w"), 60.0), _to_number(house_dimensions.get("l"), 40.0)

    return 60.0, 40.0


def _room_zone(room_type):
    text = _safe_text(room_type).lower()
    if any(token in text for token in ["living", "dining", "drawing", "family", "lounge", "foyer"]):
        return "public"
    if any(token in text for token in ["bed", "master", "guest", "study", "office", "kids"]):
        return "private"
    if any(token in text for token in ["kitchen", "bath", "toilet", "wash", "store", "utility", "laundry", "garage", "stair", "pantry"]):
        return "service"
    return "mixed"


def _room_fill(room_type):
    zone = _room_zone(room_type)
    if zone == "public":
        return "#f1e8dc"
    if zone == "private":
        return "#e7eef7"
    if zone == "service":
        return "#ebe9f3"
    return "#edf0e8"


def _room_label(room):
    dims = room.get("dimensions") or {}
    parts = [_safe_text(room.get("name"), "Room")]
    if dims.get("w") and dims.get("l"):
        parts.append(f"{dims.get('w')} x {dims.get('l')} ft")
    return parts


def _add_window_marks(parts, x, y, rect_w, rect_h):
    window_len = min(rect_w * 0.24, 86)
    if rect_w > 150:
        wx = x + (rect_w - window_len) / 2.0
        parts.append(
            f'<rect x="{wx:.1f}" y="{y - 4:.1f}" width="{window_len:.1f}" height="8" rx="2" fill="#ffffff" stroke="#8a8a8a" stroke-width="1.3"/>'
        )
    if rect_h > 150:
        window_len = min(rect_h * 0.24, 86)
        wy = y + (rect_h - window_len) / 2.0
        parts.append(
            f'<rect x="{x - 4:.1f}" y="{wy:.1f}" width="8" height="{window_len:.1f}" rx="2" fill="#ffffff" stroke="#8a8a8a" stroke-width="1.3"/>'
        )


def _add_furniture(parts, room_type, x, y, rect_w, rect_h):
    room_type = room_type.lower()
    pad = 18

    if "bed" in room_type and rect_w > 120 and rect_h > 150:
        bw = min(rect_w * 0.42, 122)
        bh = min(rect_h * 0.34, 150)
        bx = x + pad
        by = y + pad
        parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="18" fill="none" stroke="#656565" stroke-width="2.5"/>')
        pillow_w = bw * 0.26
        pillow_h = bh * 0.26
        parts.append(f'<rect x="{bx + 8:.1f}" y="{by + 8:.1f}" width="{pillow_w:.1f}" height="{pillow_h:.1f}" rx="7" fill="none" stroke="#7a7a7a" stroke-width="1.8"/>')
        parts.append(f'<rect x="{bx + bw - pillow_w - 8:.1f}" y="{by + 8:.1f}" width="{pillow_w:.1f}" height="{pillow_h:.1f}" rx="7" fill="none" stroke="#7a7a7a" stroke-width="1.8"/>')
        parts.append(f'<circle cx="{x + rect_w - 30:.1f}" cy="{y + 30:.1f}" r="16" fill="none" stroke="#606060" stroke-width="2.1"/>')
        return

    if any(token in room_type for token in ["living", "lounge", "family", "drawing"]) and rect_w > 160 and rect_h > 135:
        sw = min(rect_w * 0.42, 130)
        sh = min(rect_h * 0.18, 46)
        sx = x + pad
        sy = y + pad
        parts.append(f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sh:.1f}" rx="10" fill="none" stroke="#636363" stroke-width="2.3"/>')
        parts.append(f'<line x1="{sx + sw * 0.2:.1f}" y1="{sy + 7:.1f}" x2="{sx + sw * 0.2:.1f}" y2="{sy + sh - 7:.1f}" stroke="#787878" stroke-width="1.7"/>')
        parts.append(f'<line x1="{sx + sw * 0.8:.1f}" y1="{sy + 7:.1f}" x2="{sx + sw * 0.8:.1f}" y2="{sy + sh - 7:.1f}" stroke="#787878" stroke-width="1.7"/>')
        parts.append(f'<circle cx="{x + rect_w - 36:.1f}" cy="{y + rect_h - 34:.1f}" r="17" fill="none" stroke="#636363" stroke-width="2.1"/>')
        return

    if "kitchen" in room_type and rect_w > 120 and rect_h > 140:
        unit_w = min(rect_w * 0.18, 40)
        unit_h = min(rect_h * 0.58, 154)
        ux = x + rect_w - unit_w - pad
        uy = y + pad
        parts.append(f'<rect x="{ux:.1f}" y="{uy:.1f}" width="{unit_w:.1f}" height="{unit_h:.1f}" fill="none" stroke="#606060" stroke-width="2.3"/>')
        for i in range(1, 4):
            yy = uy + (unit_h * i / 4.0)
            parts.append(f'<line x1="{ux:.1f}" y1="{yy:.1f}" x2="{ux + unit_w:.1f}" y2="{yy:.1f}" stroke="#767676" stroke-width="1.5"/>')
        sink_w = min(rect_w * 0.24, 66)
        parts.append(f'<rect x="{ux - sink_w - 10:.1f}" y="{uy:.1f}" width="{sink_w:.1f}" height="34" rx="6" fill="none" stroke="#606060" stroke-width="2"/>')
        parts.append(f'<circle cx="{ux - sink_w / 2 - 10:.1f}" cy="{uy + 17:.1f}" r="7" fill="none" stroke="#767676" stroke-width="1.5"/>')
        return

    if any(token in room_type for token in ["bath", "toilet", "wash"]) and rect_w > 110 and rect_h > 110:
        tub_w = min(rect_w * 0.32, 74)
        tub_h = min(rect_h * 0.2, 40)
        tx = x + rect_w - tub_w - pad
        ty = y + pad
        parts.append(f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tub_w:.1f}" height="{tub_h:.1f}" rx="14" fill="none" stroke="#606060" stroke-width="2.1"/>')
        parts.append(f'<circle cx="{x + 28:.1f}" cy="{y + 28:.1f}" r="15" fill="none" stroke="#606060" stroke-width="2.1"/>')
        parts.append(f'<rect x="{x + 18:.1f}" y="{y + rect_h - 46:.1f}" width="40" height="24" rx="10" fill="none" stroke="#606060" stroke-width="1.9"/>')


def _normalize_manual_rooms(rooms):
    normalized = []
    for room in rooms:
        dims = room.get("dimensions") or {}
        width = _to_number(dims.get("w"), 12.0)
        length = _to_number(dims.get("l"), 12.0)
        normalized.append({
            "type": _safe_text(room.get("type"), "Room"),
            "name": _safe_text(room.get("name"), _safe_text(room.get("type"), "Room")),
            "width_ft": width,
            "length_ft": length,
            "area": width * length,
            "dimensions": dims,
        })
    return normalized


def _normalize_auto_rooms(auto_requirements):
    room_specs = auto_requirements.get("floor_room_plan") or []
    normalized = []
    for spec in room_specs:
        floor_name = _safe_text(spec.get("floor"), "Level")
        room_types_text = _safe_text(spec.get("room_types"), "Room")
        split_types = [item.strip() for item in room_types_text.split(",") if item.strip()]
        if not split_types:
            floor_lower = floor_name.lower()
            if "ground" in floor_lower:
                split_types = ["Living Room", "Kitchen", "Dining", "Bathroom", "Utility"]
            elif "1st" in floor_lower or "first" in floor_lower:
                split_types = ["Master Bedroom", "Bedroom", "Bathroom", "Study"]
            else:
                split_types = ["Bedroom", "Bedroom", "Bathroom", "Lounge"]

        try:
            room_count = max(1, int(spec.get("rooms")))
        except Exception:
            room_count = max(4, len(split_types))

        for idx in range(room_count):
            room_type = split_types[idx % len(split_types)]
            default_w = 16.0 if "living" in room_type.lower() else 12.0
            default_l = 14.0 if "bed" in room_type.lower() else 12.0
            normalized.append({
                "type": room_type,
                "name": room_type,
                "width_ft": default_w,
                "length_ft": default_l,
                "area": default_w * default_l,
                "dimensions": {}
            })
    if normalized:
        return normalized

    room_types = _safe_text(auto_requirements.get("room_types"), "Living Room, Bedroom, Kitchen, Bathroom")
    try:
        total_rooms = max(1, int(auto_requirements.get("total_rooms")))
    except Exception:
        total_rooms = 4

    split_types = [item.strip() for item in room_types.split(",") if item.strip()] or ["Room"]
    for idx in range(total_rooms):
        room_type = split_types[idx % len(split_types)]
        default_w = 16.0 if "living" in room_type.lower() else 12.0
        default_l = 14.0 if "bed" in room_type.lower() else 12.0
        normalized.append({
            "type": room_type,
            "name": room_type,
            "width_ft": default_w,
            "length_ft": default_l,
            "area": default_w * default_l,
            "dimensions": {}
        })
    return normalized


def _weighted_horizontal_layout(rooms, x, y, width, height, gap):
    layouts = []
    if not rooms:
        return layouts
    total = max(sum(room["area"] for room in rooms), 1.0)
    cursor = x
    usable_width = width - (gap * (len(rooms) - 1))
    for index, room in enumerate(rooms):
        room_width = usable_width * (room["area"] / total)
        if index == len(rooms) - 1:
            room_width = x + width - cursor
        layouts.append({"room": room, "x": cursor, "y": y, "w": room_width, "h": height})
        cursor += room_width + gap
    return layouts


def _weighted_vertical_layout(rooms, x, y, width, height, gap):
    layouts = []
    if not rooms:
        return layouts
    total = max(sum(room["area"] for room in rooms), 1.0)
    cursor = y
    usable_height = height - (gap * (len(rooms) - 1))
    for index, room in enumerate(rooms):
        room_height = usable_height * (room["area"] / total)
        if index == len(rooms) - 1:
            room_height = y + height - cursor
        layouts.append({"room": room, "x": x, "y": cursor, "w": width, "h": room_height})
        cursor += room_height + gap
    return layouts


def _treemap_layout(rooms, x, y, width, height, gap=14.0):
    rooms = [room for room in rooms if room]
    if not rooms:
        return []
    if len(rooms) == 1:
        return [{"room": rooms[0], "x": x, "y": y, "w": width, "h": height}]

    total_area = max(sum(room["area"] for room in rooms), 1.0)
    half_target = total_area / 2.0
    running = 0.0
    split_index = 0
    for idx, room in enumerate(rooms):
        running += room["area"]
        split_index = idx + 1
        if running >= half_target:
            break

    first = rooms[:split_index]
    second = rooms[split_index:] or rooms[-1:]
    if not first:
        first = rooms[:1]
    if first == rooms:
        midpoint = max(1, len(rooms) // 2)
        first = rooms[:midpoint]
        second = rooms[midpoint:]

    first_area = sum(room["area"] for room in first)
    if width >= height:
        usable_width = max(width - gap, width * 0.55)
        split_width = usable_width * (first_area / total_area)
        split_width = min(max(split_width, width * 0.28), width * 0.72)
        left = _treemap_layout(first, x, y, split_width, height, gap)
        right_x = x + split_width + gap
        right_w = max(0.0, width - split_width - gap)
        right = _treemap_layout(second, right_x, y, right_w, height, gap)
        return left + right

    usable_height = max(height - gap, height * 0.55)
    split_height = usable_height * (first_area / total_area)
    split_height = min(max(split_height, height * 0.28), height * 0.72)
    top = _treemap_layout(first, x, y, width, split_height, gap)
    bottom_y = y + split_height + gap
    bottom_h = max(0.0, height - split_height - gap)
    bottom = _treemap_layout(second, x, bottom_y, width, bottom_h, gap)
    return top + bottom


def _layout_structured(rooms, total_w, total_h):
    if len(rooms) <= 2:
        return _weighted_horizontal_layout(rooms, 0.0, 0.0, total_w, total_h, 14.0), None

    public = []
    private = []
    service = []
    mixed = []
    for room in sorted(rooms, key=lambda item: item["area"], reverse=True):
        zone = _room_zone(room["type"])
        if zone == "public":
            public.append(room)
        elif zone == "private":
            private.append(room)
        elif zone == "service":
            service.append(room)
        else:
            mixed.append(room)

    if not public and mixed:
        public.append(mixed.pop(0))
    if not private and len(mixed) > 1:
        private.append(mixed.pop())

    front_rooms = public[:2]
    rear_rooms = private + mixed + public[2:]
    side_rooms = service

    if not rear_rooms:
        rear_rooms = front_rooms[1:]
        front_rooms = front_rooms[:1]
    if not front_rooms:
        front_rooms = rear_rooms[:1]
        rear_rooms = rear_rooms[1:]

    gap = 16.0
    side_width = min(max(total_w * 0.24, 170.0), total_w * 0.30) if side_rooms else 0.0
    main_width = total_w - side_width - (gap if side_rooms else 0.0)

    hall_height = min(max(total_h * 0.10, 78.0), 110.0) if len(rooms) >= 4 else 0.0
    front_height = total_h * 0.42 if rear_rooms else total_h
    if hall_height:
        max_front = total_h - hall_height - gap
        front_height = min(front_height, max_front * 0.58)
    rear_height = total_h - front_height - (hall_height + gap if hall_height else 0.0) - (gap if rear_rooms else 0.0)
    if rear_height < total_h * 0.24 and rear_rooms:
        deficit = (total_h * 0.24) - rear_height
        front_height = max(front_height - deficit, total_h * 0.28)
        rear_height = total_h - front_height - (hall_height + gap if hall_height else 0.0) - gap

    layouts = []
    layouts.extend(_weighted_horizontal_layout(front_rooms, 0.0, 0.0, main_width, front_height, gap))

    hall = None
    rear_y = front_height + gap
    if hall_height:
        hall = {
            "x": 0.0,
            "y": front_height + gap,
            "w": main_width,
            "h": hall_height
        }
        rear_y += hall_height + gap

    if rear_rooms:
        rear_sorted = sorted(rear_rooms, key=lambda item: item["area"], reverse=True)
        layouts.extend(_treemap_layout(rear_sorted, 0.0, rear_y, main_width, max(rear_height, total_h * 0.22), gap))

    if side_rooms:
        side_sorted = sorted(side_rooms, key=lambda item: item["area"], reverse=True)
        layouts.extend(
            _weighted_vertical_layout(side_sorted, main_width + gap, 0.0, side_width, total_h, gap)
        )

    return layouts, hall


def _fit_plan_bounds(total_w, total_h, house_w_ft, house_l_ft):
    house_ratio = max(house_w_ft, 1.0) / max(house_l_ft, 1.0)
    area_ratio = total_w / total_h

    if house_ratio >= area_ratio:
        plan_w = total_w
        plan_h = total_w / house_ratio
    else:
        plan_h = total_h
        plan_w = total_h * house_ratio

    return plan_w, plan_h, (total_w - plan_w) / 2.0, (total_h - plan_h) / 2.0


def _door_segments(layouts):
    segments = []
    tolerance = 6
    for idx, current in enumerate(layouts):
        for other in layouts[idx + 1:]:
            current_right = current["x"] + current["w"]
            other_right = other["x"] + other["w"]
            current_bottom = current["y"] + current["h"]
            other_bottom = other["y"] + other["h"]

            if abs(current_right - other["x"]) <= tolerance:
                overlap_top = max(current["y"], other["y"])
                overlap_bottom = min(current_bottom, other_bottom)
                if overlap_bottom - overlap_top > 92:
                    middle = (overlap_top + overlap_bottom) / 2.0
                    segments.append(("vertical", current_right, middle - 28, middle + 28))

            if abs(current_bottom - other["y"]) <= tolerance:
                overlap_left = max(current["x"], other["x"])
                overlap_right = min(current_right, other_right)
                if overlap_right - overlap_left > 92:
                    middle = (overlap_left + overlap_right) / 2.0
                    segments.append(("horizontal", current_bottom, middle - 28, middle + 28))

    return segments


def _north_arrow(parts, x, y):
    parts.append(f'<g transform="translate({x},{y})">')
    parts.append('<circle cx="0" cy="0" r="28" fill="#fcfcfc" stroke="#202020" stroke-width="2.5"/>')
    parts.append('<path d="M 0 -18 L 9 9 L 0 4 L -9 9 Z" fill="#202020"/>')
    parts.append('<text x="0" y="48" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="14" font-weight="700" fill="#202020">N</text>')
    parts.append('</g>')


def _scale_bar(parts, x, y, house_w_ft, plan_w):
    segment_count = 4
    segment_width = min(plan_w * 0.12, 45)
    total_width = segment_width * segment_count
    parts.append(f'<g transform="translate({x},{y})">')
    for index in range(segment_count):
        fill = "#202020" if index % 2 == 0 else "#ffffff"
        parts.append(f'<rect x="{index * segment_width:.1f}" y="0" width="{segment_width:.1f}" height="14" fill="{fill}" stroke="#202020" stroke-width="1"/>')
    parts.append(f'<text x="0" y="-8" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="#333333">Scale</text>')
    parts.append(f'<text x="{total_width:.1f}" y="30" text-anchor="end" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="#333333">{house_w_ft:.0f} ft overall</text>')
    parts.append('</g>')


def render_floorplan_svg(floor=None, house_dimensions=None, plan_mode="Manual", auto_requirements=None):
    auto_requirements = auto_requirements or {}
    width = 1480
    height = 1020
    margin = 46
    header_h = 128
    drawing_x = margin
    drawing_y = header_h + 24
    drawing_w = width - (margin * 2)
    drawing_h = height - drawing_y - margin
    house_w_ft, house_l_ft = _parse_house_dimensions(house_dimensions)

    if plan_mode == "Auto":
        title_suffix = (
            f"Auto layout: {_safe_text(auto_requirements.get('total_floors'), '1')} floor(s), "
            f"{_safe_text(auto_requirements.get('total_rooms'), 'unspecified')} room(s)"
        )
        rooms = _normalize_auto_rooms(auto_requirements)
    else:
        floor = floor or {}
        title_suffix = f"Level: {_safe_text(floor.get('name'), 'Current Level')}"
        rooms = _normalize_manual_rooms(floor.get("rooms") or [])

    parts = [
        SVG_HEADER.format(width=width, height=height),
        '<defs>'
        '<filter id="planShadow" x="-20%" y="-20%" width="140%" height="160%">'
        '<feDropShadow dx="0" dy="18" stdDeviation="18" flood-color="#000000" flood-opacity="0.14"/>'
        '</filter>'
        '<filter id="roomShadow" x="-20%" y="-20%" width="160%" height="160%">'
        '<feDropShadow dx="0" dy="6" stdDeviation="5" flood-color="#000000" flood-opacity="0.08"/>'
        '</filter>'
        '<pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse">'
        '<path d="M 36 0 L 0 0 0 36" fill="none" stroke="#ececec" stroke-width="1"/>'
        '</pattern>'
        '</defs>',
        '<rect width="100%" height="100%" fill="#dfe4ea"/>',
        '<rect x="18" y="18" width="1444" height="984" rx="28" fill="#f6f3ee"/>',
        '<rect x="34" y="34" width="1412" height="952" rx="24" fill="#fbfaf8" stroke="#d8d2cb" stroke-width="1.5"/>',
        '<text x="58" y="62" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="700" fill="#171717">Residential Floor Plan</text>',
        f'<text x="58" y="94" font-family="Arial, Helvetica, sans-serif" font-size="17" fill="#444444">{html.escape(title_suffix)}</text>',
        f'<text x="58" y="118" font-family="Arial, Helvetica, sans-serif" font-size="13" letter-spacing="1.2" fill="#7a6f63">MANUAL 2D LAYOUT</text>' if plan_mode == "Manual" else f'<text x="58" y="118" font-family="Arial, Helvetica, sans-serif" font-size="13" letter-spacing="1.2" fill="#7a6f63">AUTO PROGRAMMED LAYOUT</text>',
        f'<text x="1120" y="62" font-family="Arial, Helvetica, sans-serif" font-size="18" fill="#333333">Footprint: {house_w_ft:.0f} ft x {house_l_ft:.0f} ft</text>',
    ]

    _north_arrow(parts, 1376, 84)

    parts.append(
        f'<rect x="{drawing_x}" y="{drawing_y}" width="{drawing_w}" height="{drawing_h}" rx="22" fill="#fefefe" stroke="#191919" stroke-width="5" filter="url(#planShadow)"/>'
    )

    if not rooms:
        parts.append(f'<rect x="{drawing_x + 18}" y="{drawing_y + 18}" width="{drawing_w - 36}" height="{drawing_h - 36}" rx="16" fill="url(#grid)"/>')
        parts.append(
            f'<text x="{width / 2}" y="{height / 2}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="26" fill="#555555">Add manual rooms to generate the plan</text>'
        )
        parts.append("</svg>")
        return "".join(parts)

    inner_w = drawing_w - 28
    inner_h = drawing_h - 28
    plan_w, plan_h, inset_x, inset_y = _fit_plan_bounds(inner_w, inner_h, house_w_ft, house_l_ft)
    layouts, hall = _layout_structured(rooms, plan_w, plan_h)
    door_segments = _door_segments(layouts)

    parts.append(f'<g transform="translate({drawing_x + 14},{drawing_y + 14})">')
    parts.append(f'<rect x="0" y="0" width="{inner_w}" height="{inner_h}" rx="16" fill="url(#grid)"/>')
    parts.append(f'<g transform="translate({inset_x:.1f},{inset_y:.1f})">')
    parts.append(f'<rect x="0" y="0" width="{plan_w:.1f}" height="{plan_h:.1f}" fill="#ffffff" stroke="#151515" stroke-width="10" filter="url(#roomShadow)"/>')
    parts.append(f'<rect x="12" y="12" width="{plan_w - 24:.1f}" height="{plan_h - 24:.1f}" fill="none" stroke="#bbb2a6" stroke-width="1.2" stroke-dasharray="10 10"/>')

    parts.append(f'<line x1="0" y1="-28" x2="{plan_w:.1f}" y2="-28" stroke="#444444" stroke-width="2"/>')
    parts.append(f'<line x1="0" y1="-38" x2="0" y2="-18" stroke="#444444" stroke-width="2"/>')
    parts.append(f'<line x1="{plan_w:.1f}" y1="-38" x2="{plan_w:.1f}" y2="-18" stroke="#444444" stroke-width="2"/>')
    parts.append(f'<text x="{plan_w / 2:.1f}" y="-34" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#333333">{house_w_ft:.0f} ft</text>')
    parts.append(f'<line x1="-28" y1="0" x2="-28" y2="{plan_h:.1f}" stroke="#444444" stroke-width="2"/>')
    parts.append(f'<line x1="-38" y1="0" x2="-18" y2="0" stroke="#444444" stroke-width="2"/>')
    parts.append(f'<line x1="-38" y1="{plan_h:.1f}" x2="-18" y2="{plan_h:.1f}" stroke="#444444" stroke-width="2"/>')
    parts.append(f'<text x="-40" y="{plan_h / 2:.1f}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="16" fill="#333333" transform="rotate(-90 -40 {plan_h / 2:.1f})">{house_l_ft:.0f} ft</text>')

    if hall:
        parts.append(
            f'<rect x="{hall["x"]:.1f}" y="{hall["y"]:.1f}" width="{hall["w"]:.1f}" height="{hall["h"]:.1f}" fill="#f7f3ee" stroke="#98918a" stroke-width="2" stroke-dasharray="8 8"/>'
        )
        parts.append(
            f'<text x="{hall["x"] + hall["w"] / 2:.1f}" y="{hall["y"] + hall["h"] / 2 + 6:.1f}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="18" letter-spacing="1.2" fill="#7a736c">PASSAGE</text>'
        )

    for layout in layouts:
        x = layout["x"]
        y = layout["y"]
        rect_w = layout["w"]
        rect_h = layout["h"]
        room = layout["room"]
        labels = _room_label(room)

        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{rect_w:.1f}" height="{rect_h:.1f}" fill="{_room_fill(room["type"])}" stroke="#191919" stroke-width="6"/>'
        )
        parts.append(
            f'<rect x="{x + 10:.1f}" y="{y + 10:.1f}" width="{max(rect_w - 20, 0):.1f}" height="{max(rect_h - 20, 0):.1f}" fill="none" stroke="#ffffff" stroke-width="1.2" opacity="0.8"/>'
        )
        _add_window_marks(parts, x, y, rect_w, rect_h)
        _add_furniture(parts, room["type"], x, y, rect_w, rect_h)

        center_x = x + (rect_w / 2.0)
        center_y = y + (rect_h / 2.0)
        base_y = center_y - (12 * (len(labels) - 1))
        for label_index, text in enumerate(labels):
            parts.append(
                f'<text x="{center_x:.1f}" y="{base_y + (label_index * 24):.1f}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="{20 if label_index == 0 else 15}" font-weight="{700 if label_index == 0 else 500}" fill="#111111">{html.escape(text)}</text>'
            )

        parts.append(
            f'<line x1="{x + 18:.1f}" y1="{y + rect_h - 24:.1f}" x2="{x + rect_w - 18:.1f}" y2="{y + rect_h - 24:.1f}" stroke="#7a756c" stroke-width="1.8" stroke-dasharray="7 7"/>'
        )
        parts.append(
            f'<text x="{x + (rect_w / 2):.1f}" y="{y + rect_h - 30:.1f}" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="14" fill="#444444">{room["width_ft"]:.0f} ft</text>'
        )

    for orientation, anchor, start, end in door_segments:
        if orientation == "vertical":
            parts.append(f'<rect x="{anchor - 4:.1f}" y="{start:.1f}" width="8" height="{end - start:.1f}" fill="#ffffff"/>')
            parts.append(f'<path d="M {anchor:.1f} {start:.1f} A {end - start:.1f} {end - start:.1f} 0 0 1 {anchor + (end - start):.1f} {(start + end) / 2:.1f}" fill="none" stroke="#191919" stroke-width="2.8"/>')
        else:
            parts.append(f'<rect x="{start:.1f}" y="{anchor - 4:.1f}" width="{end - start:.1f}" height="8" fill="#ffffff"/>')
            parts.append(f'<path d="M {start:.1f} {anchor:.1f} A {end - start:.1f} {end - start:.1f} 0 0 1 {(start + end) / 2:.1f} {anchor + (end - start):.1f}" fill="none" stroke="#191919" stroke-width="2.8"/>')

    entrance_w = max(plan_w * 0.12, 72)
    entrance_x = (plan_w - entrance_w) / 2.0
    parts.append(f'<rect x="{entrance_x:.1f}" y="{plan_h - 5:.1f}" width="{entrance_w:.1f}" height="10" fill="#ffffff"/>')
    parts.append(f'<path d="M {entrance_x:.1f} {plan_h:.1f} A {entrance_w:.1f} {entrance_w:.1f} 0 0 1 {entrance_x + entrance_w:.1f} {plan_h - entrance_w:.1f}" fill="none" stroke="#191919" stroke-width="3"/>')

    _scale_bar(parts, 0, plan_h + 22, house_w_ft, plan_w)
    parts.append("</g>")
    parts.append("</g>")

    parts.append(
        '<g transform="translate(1116,916)">'
        '<rect x="0" y="0" width="288" height="64" rx="12" fill="#f3efe8" stroke="#b9b0a5" stroke-width="1.2"/>'
        '<text x="16" y="24" font-family="Arial, Helvetica, sans-serif" font-size="13" font-weight="700" fill="#262626">DRAWING NOTES</text>'
        '<text x="16" y="44" font-family="Arial, Helvetica, sans-serif" font-size="12" fill="#555555">Conceptual layout based on user-entered rooms and dimensions.</text>'
        '</g>'
    )
    parts.append("</svg>")
    return "".join(parts)
