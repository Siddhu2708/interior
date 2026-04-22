import json


def build_prompt(data):
    room_type = data.get("type", "Living Room")
    room_name = data.get("name", "").strip()
    floor_name = data.get("floor", "").strip()
    styles = data.get("styles", [])
    colors = data.get("colors", [])
    furniture = data.get("furniture", [])
    dims = data.get("dimensions", {})
    source_image = data.get("image")
    additional_elements = data.get("additionalElements", "").strip()
    reference_description = data.get("referenceDescription", "").strip()
    
    dimensions_text = ""
    if dims.get("w") and dims.get("l"):
        dimensions_text = f"Exact room size: {dims.get('w')}x{dims.get('l')} ft"
        if dims.get("h"):
            dimensions_text += f", ceiling height {dims.get('h')} ft"
    
    styles_text = f"Design style: {', '.join(styles)}." if styles else "Design style: modern."
    colors_text = f"Color palette: {', '.join(colors)}." if colors else ""
    furniture_text = f"Required furniture/elements: {', '.join(furniture)}." if furniture else ""
    additional_text = f"Additional required elements: {additional_elements}." if additional_elements else ""
    reference_text = f"Reference image observations: {reference_description}." if reference_description else ""
    identity_text = f"Room type: {room_type}."
    if room_name:
        identity_text += f" Room name: {room_name}."
    if floor_name:
        identity_text += f" Located on: {floor_name}."
    
    no_text = (
        "Render only one complete interior room scene. "
        f"Do not turn it into any other room type than {room_type}. "
        "No text, no labels, no watermarks, no collage, no split panels."
    )

    if source_image:
        prompt = (
            f"Photorealistic architectural interior redesign. {identity_text} "
            f"{styles_text} {colors_text} {furniture_text} {additional_text} {reference_text} "
            f"{dimensions_text}. Preserve the exact room layout, wall positions, door positions, window positions, and camera perspective from the reference image. "
            "Keep the same architecture and only restyle materials, colors, furniture, and decor according to the input. "
            f"Realistic lighting, premium residential visualization, 8k detail. {no_text}"
        )
    else:
        prompt = (
            f"Photorealistic architectural interior of exactly one {room_type}. {identity_text} "
            f"{styles_text} {colors_text} {furniture_text} {additional_text} {reference_text} "
            f"{dimensions_text}. The space planning, scale, furniture count, and circulation must fit this exact room size and room type. "
            "Create a believable residential interior that clearly matches the requested use, not a random generic room. "
            f"Professional interior photography, eye-level camera, realistic lighting, 8k detail. {no_text}"
        )
    return prompt.strip()


def build_floorplan_system_prompt():
    return (
        "You are an expert architectural drafter specializing in 2D BLUEPRINT SCHEMATICS. "
        "Style: TECHNICAL BLUEPRINT / CAD DRAWING. "
        "Perspective: 100% FLAT TOP-DOWN ORTHOGRAPHIC PROJECTION. "
        "Background: PURE STARK WHITE. "
        "Lines: CRISP BOLD BLACK INK LINES. "
        "Walls: SOLID BLACK FILLED WALLS. "
        "Labels: BOLD ARIAL BLACK TEXT LABELS for each room. "
        "Details: Schematic symbols for doors (swings), windows, and minimal block furniture silhouettes. "
        "Strict Negative Constraints: NO 3D, NO shadows, NO perspective, NO tilt, NO artistic shading, NO colors (BLACK AND WHITE ONLY), NO landscaping, NO gradients, NO blur, NO photography, NO human figures. "
        "The image must be a perfectly flat, non-artistic 2D blueprint."
    )


def build_floorplan_prompt(floor=None, house_dimensions=None, plan_mode="Manual", auto_requirements=None):
    if plan_mode == "Auto":
        auto_requirements = auto_requirements or {}
        total_floors = auto_requirements.get("total_floors") or "unspecified"
        total_rooms = auto_requirements.get("total_rooms") or "auto"
        room_types = auto_requirements.get("room_types") or "auto-generated practical room mix"
        floor_room_plan = auto_requirements.get("floor_room_plan") or []
        prompt = (
            "Generate one proper 2D architectural floor plan layout. "
            f"Project requirement: {total_floors} floor(s). "
            f"Room count: {total_rooms}. "
            f"Requested room mix: {room_types}. "
        )
        if floor_room_plan:
            plan_lines = []
            for f in floor_room_plan:
                floor_name = f.get("floor") or "Level"
                rooms_count = f.get("rooms") or "auto"
                floor_types = f.get("room_types") or "practical random mix"
                plan_lines.append(f"{floor_name}: {rooms_count} rooms ({floor_types})")
            prompt += "Floor-by-floor program: " + " | ".join(plan_lines) + ". "
        
        prompt += (
            "Show a compact, readable arrangement with connected rooms, wall thickness, door openings, and room labels using normal home room names. "
            "Use the full drawing area so the plan is not sparse or mostly empty. "
            "If rooms are not explicitly provided, choose a proper realistic mix such as living room, bedroom, kitchen, bathroom, dining, stairs, utility, or study depending on the floor. "
            "Generate 2D floor plan image. dont generate 3d view of it. Do not generate random room arrangement unrelated to the requested floor program."
        )
        if house_dimensions:
            prompt += f" Overall footprint: {house_dimensions}. "
        return prompt

    if not floor:
        return (
            "Generate a blank but proper 2D architectural plan shell with exterior boundary only. "
            "Keep it top-down, technical, and on a white background."
        )

    rooms = floor.get("rooms", [])
    room_descriptions = []
    for room in rooms:
        dims = room.get("dimensions", {})
        dims_text = ""
        if dims.get("w") and dims.get("l"):
            dims_text = f"({dims.get('w')}x{dims.get('l')} ft)"
        room_descriptions.append(
            f"- {room.get('type', 'Room')} named '{room.get('name', 'Unnamed')}' {dims_text}"
        )
    
    room_list_str = "\n".join(room_descriptions)
    
    prompt = (
        f"Generate a strict technical 2D floorplan for '{floor.get('name', 'Floor')}'.\n"
        "STRICT CONSTRAINT: Include ONLY the following rooms. DONT generate any other plan elements, hallways, or extra rooms.\n"
        f"REQUIRED ROOM LIST:\n{room_list_str}\n\n"
        "Instructions: Arrange these rooms into a logical, connected architectural layout. "
        "Every room from the list must be present. NO hallucinated rooms. "
        "Style: TECHNICAL BLUEPRINT. High contrast, black and white only. "
        "Generate 2D floor plan image. dont generate 3d view of it. Do not invent another house plan."
    )
    
    if house_dimensions:
        prompt += f" Overall plot size: {house_dimensions}. "

    return prompt.strip()


def build_exterior_prompt(data, view_name=None):
    style = data.get("style", "Modern")
    palette = ", ".join(data.get("colors", [])) or "neutral colors"
    theme = data.get("theme", "Contemporary")
    extra_elements = data.get("extra_elements", "").strip()
    floors = data.get("floors", [])
    house_dimensions = data.get("house_dimensions")

    num_stories = len(floors) or 1
    story_text = "single-story" if num_stories == 1 else f"{num_stories}-story"

    room_summary = []
    room_constraints = []
    total_room_count = 0
    for floor in floors:
        floor_name = floor.get("name", "Level")
        room_names = []
        for room in floor.get("rooms", []):
            room_name = room.get("name") or room.get("type") or "Room"
            dims = room.get("dimensions", {}) or {}
            if dims.get("w") and dims.get("l"):
                room_name = f"{room_name} ({dims.get('w')}x{dims.get('l')} ft)"
            room_names.append(room_name)
        total_room_count += len(room_names)
        if room_names:
            room_summary.append(f"{floor_name}: {', '.join(room_names[:6])}")
            room_constraints.append(
                f"{floor_name} must correspond to exactly {len(room_names)} rooms in the program: {', '.join(room_names[:8])}."
            )

    structure_header = (
        f"Photorealistic residential exterior of exactly one {story_text} house with exactly {num_stories} floor(s)."
    )
    if room_summary:
        room_list = " | ".join(room_summary)
        structure_header = (
            f"Photorealistic residential exterior of exactly one {story_text} house with exactly {num_stories} floor(s), "
            f"designed from this floor-by-floor program: {room_list}."
        )

    if view_name == "Front Side":
        view_text = "Front-on facade view, symmetrical composition."
    elif view_name == "Left Side":
        view_text = "Left-side profile view."
    elif view_name == "Right Side":
        view_text = "Right-side profile view."
    elif view_name in {"Perspective View", "Front + Side View"}:
        view_text = (
            "Three-quarter corner exterior showing the FRONT facade and ONE SIDE facade together in the SAME single image. "
            "The front elevation must be the primary face, with the side elevation clearly visible. "
            "This must be one single render, not two separate views. "
            "The visible outside corner of the house should sit near the center of the frame so both faces are obvious."
        )
    else:
        view_text = "Exterior view."

    parts = [
        structure_header,
        f"View: {view_text}",
        f"Architectural Style: {style}.",
        f"Theme: {theme}.",
        f"Exterior materials and colors: {palette}.",
        f"The building massing, facade rhythm, roofline, window placement, and height must match a realistic {story_text} home, not a random mansion or unrelated house.",
    ]

    if total_room_count:
        parts.append(
            f"Program total: exactly {total_room_count} room(s) across exactly {num_stories} floor(s). Do not invent a different room program."
        )

    if isinstance(house_dimensions, dict):
        width = house_dimensions.get("w")
        length = house_dimensions.get("l")
        if width and length:
            parts.append(
                f"Approximate built footprint: {width} ft x {length} ft. Keep the house proportions faithful to this size."
            )

    if room_constraints:
        parts.append("Program constraints: " + " ".join(room_constraints))

    if extra_elements:
        parts.append(f"Details: {extra_elements}.")

    parts.append(
        "Architectural visualization quality, bright daylight, realistic materials, sharp detail, clean landscaping, driveway or entry path only if appropriate. "
        "Show only one complete house, filling most of the frame. No multiple houses, no apartment block, no villa compound, no collage, no split panels."
    )

    if view_name in {"Perspective View", "Front + Side View"}:
        parts.append(
            "CRITICAL CAMERA: eye-level three-quarter camera from outside the front corner so both the front wall and exactly one side wall are visible in perspective. "
            "Do not show only the front. Do not show only the side. Do not use aerial view. Do not use top-down view. "
            "The image must clearly show two exterior faces of the same house in one composition. "
            "At least 30 percent of the front facade and 30 percent of one side facade must be visible."
        )

    if num_stories == 1:
        parts.append(
            "CRITICAL STRUCTURE: strictly single-floor bungalow massing only. No upper floor, no mezzanine, no dormer pretending to be a second level, no extra upper windows, no stacked facade elements. "
            "All visible windows, doors, and roofline must belong to one ground-level floor only."
        )
    else:
        parts.append(
            f"CRITICAL STRUCTURE: show exactly {num_stories} clearly readable levels in the facade composition, with believable stacked windows and floor heights."
        )

    parts.append(
        "No text, no labels, no watermarks, no floorplan overlay, no cutaway, no isolated interior room rendering, no invented extra levels, no unrelated house type, no second building."
    )

    return " ".join(parts).strip()
