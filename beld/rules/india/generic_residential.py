GENERIC_RESIDENTIAL_RULES = {
    "jurisdiction": "generic",
    "building_type": "residential_house",
    "plot": {
        "front_setback_m": 3.0,
        "rear_setback_m": 3.0,
        "side_setback_m": 1.5,
        "far": 1.5,
        "coverage": 0.55,
        "max_height_m": 10.5,
        "min_corridor_width_m": 1.0,
        "parking_required": True,
        "room_rules": {
            "living": {"min_area_m2": 12.0, "min_width_m": 3.0, "min_length_m": 3.0},
            "bedroom": {"min_area_m2": 10.0, "min_width_m": 3.0, "min_length_m": 3.0},
            "kitchen": {"min_area_m2": 6.0, "min_width_m": 2.4, "min_length_m": 2.4},
            "bathroom": {"min_area_m2": 2.5, "min_width_m": 1.2, "min_length_m": 1.2},
        },
    },
}
