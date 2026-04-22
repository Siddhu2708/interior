import json





def build_prompt(data):

    room_type = data.get("type", "Living Room")



    styles = data.get("styles", [])



    colors = data.get("colors", [])



    furniture = data.get("furniture", [])



    dims = data.get("dimensions", {})



    source_image = data.get("image")



    



    dimensions_text = ""



    if dims.get("w") and dims.get("l"):



        dimensions_text = f"Room dimensions: {dims.get('w')}x{dims.get('l')} ft"



        if dims.get("h"):



            dimensions_text += f", Height: {dims.get('h')} ft"



    



    styles_text = f"in {', '.join(styles)} style" if styles else "in a modern style"



    colors_text = f"with a {', '.join(colors)} color palette" if colors else ""



    furniture_text = f"featuring {', '.join(furniture)}" if furniture else ""



    



    no_text = "Do not include any text, labels, or watermarks."







    if source_image:



        prompt = (



            f"Architectural interior restyling: A photorealistic luxury {room_type} {styles_text} {colors_text}. "



            f"{furniture_text}. Preserve the exact room layout, window positions, and perspective from the reference. "



            f"Realistic lighting, 8k resolution. {no_text}"



        )



    else:



        prompt = (



            f"Architectural interior: A photorealistic luxury {room_type} {styles_text} {colors_text}. "



            f"{furniture_text}. {dimensions_text if dimensions_text else ''} "



            f"Professional wide-angle photography, realistic lighting, 8k resolution. {no_text}"



        )



    return prompt.strip()





def build_floorplan_system_prompt():

    return (

        "You generate high-contrast, technical 2D architectural floor plan images. "

        "Create a strict top-down orthographic residential plan. "

        "Use a crisp white background with BOLD BLACK LINEWORK. All walls, windows, and doors must be sharply defined. "

        "Include clear room labels in black text, simple furniture icons, and visible dimension annotations. "

        "Ensure the drawing is dense and technical, resembling a professional blueprint or CAD export. "

        "Do not use faint colors, near-monochrome grays, or subtle shadows. "

        "No perspective, no 3D effects, no landscaping, and no artistic filters. "

        "Output ONLY a clean, high-contrast, readable 2D home plan image."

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

            "Generate only a top-view floor plan image with light aesthetic polish and subtle furniture symbols."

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



            dims_text = f"{dims.get('w')}x{dims.get('l')} ft"



        room_descriptions.append(



            f"{room.get('type', 'Room')} named '{room.get('name', 'Unnamed')}'"



            + (f" size {dims_text}" if dims_text else "")



        )







    floor_name = floor.get("name", "Current Level")

    prompt = (

        f"Generate a high-contrast 2D architectural plan for {floor_name}. "

        "Strictly top-down orthographic view. "

        "Draw thick black exterior walls and sharp interior partitions with clear door swings and window symbols. "

        "Include these labeled rooms with readable black text: " + (", ".join(room_descriptions) if room_descriptions else "structural layout") + ". "

        "Blueprint style on a pure white background. High contrast, sharp edges, no artistic blurring. "

        "Ensure the layout is professional, technical, and ready for construction reference. "

        "Add clear dimension lines and standard architectural notations."

    )

    



    if house_dimensions:



        prompt += f" Boundary footprint: {house_dimensions}. "







    return prompt.strip()











def build_exterior_prompt(data, view_name=None):

    style = data.get("style", "Modern")

    palette = ", ".join(data.get("colors", [])) or "Neutral palette"

    theme = data.get("theme", "Contemporary")

    accents = ", ".join(data.get("accents", [])) or "Subtle accents"

    extra_elements = data.get("extra_elements", "").strip()

    floors = data.get("floors", [])

    house_dimensions = data.get("house_dimensions")

    



    num_floors = len(floors) or 1



    if num_floors == 1:



        floor_text = "STRICTLY SINGLE-STORY bungalow"



        extra_constraints = "One-level structure only, ABSOLUTELY NO second floor, NO upper-level windows, single roofline, ground floor only."



    elif num_floors == 2:



        floor_text = "Two-story"



        extra_constraints = "Exactly two levels."



    elif num_floors == 3:



        floor_text = "Three-story"



        extra_constraints = "Exactly three levels."



    else:



        floor_text = f"{num_floors}-story"



        extra_constraints = f"Exactly {num_floors} levels."







    room_summary = []

    for floor in floors:

        floor_name = floor.get("name", "Level")

        room_names = [room.get("type", "Room") for room in floor.get("rooms", [])]

        if room_names:

            room_summary.append(f"{floor_name}: {', '.join(room_names[:6])}")



    if view_name == "Front Side":

        view_text = "front elevation view, camera centered directly in front of the main facade"

        view_constraints = (

            "Show only the front elevation of the house. Camera perfectly level and centered. "

            "No corner view, no angled perspective, no aerial angle."

        )

    elif view_name == "Left Side":

        view_text = "left side elevation view, camera perpendicular to the left wall of the house"

        view_constraints = (

            "Show only the left elevation profile. Camera orthographic-like and perpendicular to the left wall. "

            "No front facade visible, no right facade visible, no corner perspective."

        )

    elif view_name == "Right Side":

        view_text = "right side elevation view, camera perpendicular to the right wall of the house"

        view_constraints = (

            "Show only the right elevation profile. Camera orthographic-like and perpendicular to the right wall. "

            "No front facade visible, no left facade visible, no corner perspective."

        )

    else:

        view_text = "professional exterior elevation view"

        view_constraints = "Use a straight architectural elevation angle."



    prompt = (

        f"A crisp, high-end, 8k photorealistic architectural exterior render of the same luxury {floor_text} house in {view_text}. "

        f"Design Style: {style}. Architectural Theme: {theme}. Materials: glass, concrete, natural wood. Color palette: {palette}. Accents: {accents}. "

        f"Structure: {extra_constraints} {view_constraints} "

    )

    

    if extra_elements:

        prompt += f"Include the following specific exterior elements: {extra_elements}. "



    if room_summary:

        prompt += f"House program reference: {' | '.join(room_summary)}. "



    if isinstance(house_dimensions, dict):

        width = house_dimensions.get("w")

        length = house_dimensions.get("l")

        height = house_dimensions.get("h")

        if width and length:

            prompt += f"Approximate building footprint: {width} ft by {length} ft. "

        if height:

            prompt += f"Approximate building height: {height} ft. "

        

    prompt += (

        "One building only. Preserve identical building massing, window placement, roofline, facade language, and material palette across all views. "

        "Architectural elevation composition with clean ground plane, realistic but restrained landscaping, bright daylight, sharp facade detail. "

        "Avoid fisheye distortion, avoid dramatic perspective, avoid cutaway views, avoid exploded views, avoid multiple houses, avoid collage layout, avoid sketch style. "

        "Maintain the same house design across all three outputs."

    )

    return prompt.strip()

