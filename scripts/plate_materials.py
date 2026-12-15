"""Phase 4 material IDs shared by Cycles, processing and CPU verification."""

# Name, minimum/maximum perceptual roughness, metallic, dielectric F0.
TABLE = {
    0: ("void", 1.0, 1.0, 0, 0.0),
    1: ("water film", 0.08, 0.18, 0, 0.02),
    2: ("concrete", 0.55, 0.85, 0, 0.04),
    3: ("olive enamel", 0.60, 0.70, 0, 0.04),
    4: ("composite", 0.35, 0.50, 0, 0.04),
    5: ("brushed steel", 0.22, 0.35, 1, None),
    6: ("bare metal", 0.25, 0.45, 1, None),
    7: ("red acrylic", 0.08, 0.15, 0, 0.04),
    8: ("vegetation", 0.68, 0.95, 0, 0.04),
    9: ("rubber", 0.55, 0.75, 0, 0.04),
    10: ("paint", 0.5, 0.72, 0, 0.04),
    11: ("sky", 1.0, 1.0, 0, 0.0),
}
GROUPS = {
    2: ("Rain on aggregate", "Concrete footing"),
    3: ("Olive enamel", "Faded enamel", "Deep moss", "Weathered green", "Streaked lining"),
    4: ("Woven carbon", "Laminate", "Composite", "Slate"),
    5: ("Satin nickel", "Machine grey"),
    6: ("Worn edge", "Etched alloy", "Dull zinc", "Brass"),
    7: ("Cast ruby", "Ruby edge", "Acrylic return"),
    8: ("Autumn", "Autumn sedge", "Distant canopy", "Peeling bark"),
    9: ("Seal", "Recess", "Rubber", "Graphite"),
    10: ("Old amber", "Oxide", "Weathered red paint"),
}
INDEX = {name: code for code, names in GROUPS.items() for name in names}
