"""The fixed catalog of hairstyles and hair colours. Users pick slugs; they never write a prompt.

To add a hairstyle, add one line to CATALOG: (slug, name, category, description).
To add a colour, add one line to COLORS: (slug, name, group, description).
Slugs must be unique and 64 characters or fewer.

Categories are for browsing in the app: "men", "women", "any".
Colour groups are for browsing in the app: "original", "natural", "fashion", "blended".

Costs live in credits/pricing.py (STYLE_COSTS). Any style not listed there costs
DEFAULT_GENERATION_COST. Colour does not change the cost.
"""

DEFAULT_COLOR = "original"

CATALOG: list[tuple[str, str, str, str]] = [
    # ---- Men: short and classic ----
    ("low_fade", "Low Fade", "men", "a low fade with short neat hair on top and a sharp hairline"),
    ("high_fade", "High Fade", "men", "a high skin fade with short textured hair on top"),
    ("mid_fade_textured", "Mid Fade Textured Top", "men", "a mid fade with a textured, slightly messy top"),
    ("buzz_cut", "Buzz Cut", "men", "a very short, even buzz cut"),
    ("crew_cut", "Crew Cut", "men", "a classic crew cut, short on the sides and slightly longer on top"),
    ("french_crop", "French Crop", "men", "a French crop with a short fringe and faded sides"),
    ("caesar_cut", "Caesar Cut", "men", "a Caesar cut with a short, even fringe brushed forward"),
    ("flat_top", "Flat Top", "men", "a classic flat top with faded sides"),
    # ---- Men: longer and styled ----
    ("pompadour", "Pompadour", "men", "a voluminous pompadour swept up and back with short sides"),
    ("quiff", "Quiff", "men", "a textured quiff with volume at the front and short tapered sides"),
    ("slick_back", "Slick Back", "men", "slicked back hair with a clean, polished finish"),
    ("side_part", "Side Part", "men", "a neat side part with a tapered back and sides"),
    ("undercut", "Undercut", "men", "an undercut with very short sides and longer hair on top"),
    ("curtain_hair", "Curtains", "men", "a middle part with curtain style hair falling to each side"),
    ("man_bun", "Man Bun", "men", "longer hair tied into a neat man bun with tidy sides"),
    ("shoulder_length_men", "Shoulder Length", "men", "relaxed shoulder length hair with natural movement"),
    ("mullet_modern", "Modern Mullet", "men", "a modern mullet, short at the front and sides and longer at the back"),
    # ---- Men: textured, curly and coily ----
    ("curly_top_fade", "Curly Top Fade", "men", "defined curls on top with faded sides"),
    ("waves_360", "360 Waves", "men", "short hair brushed into defined 360 waves"),
    ("afro_taper", "Afro Taper", "men", "a medium rounded afro with tapered sides and neckline"),
    ("frohawk", "Frohawk", "men", "a frohawk with faded sides and textured hair down the middle"),
    ("sponge_twists", "Sponge Twists", "men", "short sponge twists on top with faded sides"),
    ("mens_twists", "Twists", "men", "medium length two strand twists"),
    ("mens_cornrows", "Cornrows", "men", "neat straight-back cornrows"),
    ("mens_dreadlocks", "Dreadlocks", "men", "medium length dreadlocks"),
    # ---- Women: braids, twists and locs ----
    ("box_braids", "Box Braids", "women", "long, medium sized box braids"),
    ("knotless_braids", "Knotless Braids", "women", "long knotless braids with a natural looking root"),
    ("fulani_braids", "Fulani Braids", "women", "Fulani braids with a centre cornrow, side braids and a few beads"),
    ("ghana_weaving", "Ghana Weaving", "women", "Ghana weaving: raised cornrows that get thicker toward the back"),
    ("all_back", "All Back Cornrows", "women", "neat straight-back cornrows"),
    ("senegalese_twists", "Senegalese Twists", "women", "long, smooth Senegalese twists"),
    ("passion_twists", "Passion Twists", "women", "long, soft and bohemian passion twists"),
    ("faux_locs", "Faux Locs", "women", "shoulder length faux locs"),
    ("goddess_locs", "Goddess Locs", "women", "goddess locs with curly, wavy ends"),
    ("bantu_knots", "Bantu Knots", "women", "evenly spaced Bantu knots"),
    ("dutch_braids", "Dutch Braids", "women", "two neat Dutch braids running down the back"),
    ("braided_crown", "Braided Crown", "women", "a braid wrapped around the head like a crown"),
    ("french_braid", "French Braid", "women", "a single, neat French braid down the back"),
    # ---- Women: natural texture ----
    ("natural_afro", "Natural Afro", "women", "a full, rounded natural afro"),
    ("afro_puff", "Afro Puff", "women", "hair gathered into a high afro puff"),
    ("twist_out", "Twist Out", "women", "a defined, voluminous twist out"),
    ("wash_and_go", "Wash and Go", "women", "soft, defined curls in a wash and go style"),
    ("curly_long", "Long Curls", "women", "long, defined voluminous curls"),
    ("curly_bob", "Curly Bob", "women", "a bouncy curly bob around chin length"),
    # ---- Women: straight, wavy and cuts ----
    ("pixie_cut", "Pixie Cut", "women", "a short, stylish pixie cut"),
    ("bob", "Bob", "women", "a sleek chin length bob"),
    ("blunt_bob", "Blunt Bob", "women", "a sharp blunt bob cut at the jawline"),
    ("lob", "Wavy Lob", "women", "a long bob with soft waves, resting at the collarbone"),
    ("long_straight", "Long Straight", "women", "long, sleek straight hair with a middle part"),
    ("long_layers", "Long Layers", "women", "long layered hair with soft face framing layers"),
    ("curtain_bangs", "Curtain Bangs", "women", "long hair with soft curtain bangs framing the face"),
    ("fringe_bangs", "Full Bangs", "women", "shoulder length hair with a full, straight fringe"),
    ("shag", "Shag", "women", "a layered, textured shag cut with movement"),
    ("body_wave", "Body Wave", "women", "long hair with soft body waves"),
    ("beach_waves", "Beach Waves", "women", "loose, tousled beach waves"),
    ("silk_press", "Silk Press", "women", "a smooth, bouncy silk press with shine and body"),
    # ---- Women: up-dos ----
    ("high_ponytail", "High Ponytail", "women", "a sleek high ponytail"),
    ("low_bun", "Low Bun", "women", "a neat low bun at the nape of the neck"),
    ("messy_bun", "Messy Bun", "women", "a relaxed, messy top bun with a few loose strands"),
    ("space_buns", "Space Buns", "women", "two playful space buns on top of the head"),
    ("half_up", "Half Up", "women", "half up, half down hair with the top section tied back"),
    # ---- Any: works on everyone ----
    ("short_crop_any", "Short Crop", "any", "a short, textured cropped cut"),
    ("shaved_sides_any", "Shaved Sides", "any", "shaved sides with longer hair left on top"),
    ("bald_any", "Clean Shaved", "any", "a completely clean shaved head"),
]

# Colours. "original" keeps whatever colour the person already has and is the default.
COLORS: list[tuple[str, str, str, str]] = [
    (DEFAULT_COLOR, "Keep My Colour", "original", ""),
    # ---- Natural shades ----
    ("jet_black", "Jet Black", "natural", "deep jet black"),
    ("soft_black", "Soft Black", "natural", "soft black with a hint of warmth"),
    ("dark_brown", "Dark Brown", "natural", "rich dark brown"),
    ("chestnut_brown", "Chestnut Brown", "natural", "warm chestnut brown"),
    ("light_brown", "Light Brown", "natural", "light golden brown"),
    ("dark_blonde", "Dark Blonde", "natural", "dark honey blonde"),
    ("golden_blonde", "Golden Blonde", "natural", "warm golden blonde"),
    ("platinum_blonde", "Platinum Blonde", "natural", "icy platinum blonde"),
    ("ash_blonde", "Ash Blonde", "natural", "cool ash blonde"),
    ("strawberry_blonde", "Strawberry Blonde", "natural", "strawberry blonde with a rosy copper tint"),
    ("auburn", "Auburn", "natural", "deep auburn red brown"),
    ("copper", "Copper", "natural", "bright copper"),
    ("ginger", "Ginger", "natural", "natural ginger orange"),
    ("burgundy", "Burgundy", "natural", "deep burgundy wine red"),
    ("silver_grey", "Silver Grey", "natural", "soft silver grey"),
    ("salt_and_pepper", "Salt and Pepper", "natural", "natural salt and pepper grey mixed with the darker base colour"),
    ("white", "Snow White", "natural", "bright white"),
    # ---- Fashion shades ----
    ("vivid_red", "Vivid Red", "fashion", "vivid cherry red"),
    ("orange", "Orange", "fashion", "bright tangerine orange"),
    ("yellow", "Yellow", "fashion", "bright sunny yellow"),
    ("emerald_green", "Emerald Green", "fashion", "deep emerald green"),
    ("mint_green", "Mint Green", "fashion", "soft pastel mint green"),
    ("teal", "Teal", "fashion", "rich teal"),
    ("turquoise", "Turquoise", "fashion", "bright turquoise"),
    ("royal_blue", "Royal Blue", "fashion", "bold royal blue"),
    ("pastel_blue", "Pastel Blue", "fashion", "soft pastel blue"),
    ("purple", "Purple", "fashion", "rich violet purple"),
    ("lavender", "Lavender", "fashion", "soft lavender"),
    ("hot_pink", "Hot Pink", "fashion", "bold hot pink"),
    ("pastel_pink", "Pastel Pink", "fashion", "soft pastel pink"),
    ("rose_gold", "Rose Gold", "fashion", "shimmering rose gold"),
    # ---- Blended and multi-tone ----
    ("honey_highlights", "Honey Highlights", "blended", "the current colour with honey blonde highlights woven through"),
    ("caramel_balayage", "Caramel Balayage", "blended", "a caramel balayage, darker at the roots and blending to caramel at the ends"),
    ("brown_to_blonde_ombre", "Brown to Blonde Ombre", "blended", "a brown to blonde ombre, dark at the roots and fading to blonde at the ends"),
    ("black_to_red_ombre", "Black to Red Ombre", "blended", "a black to red ombre, black at the roots and fading to vivid red at the ends"),
    ("blonde_tips", "Blonde Tips", "blended", "the current colour with bleached blonde tips"),
    ("pink_peekaboo", "Pink Peekaboo", "blended", "the current colour with hidden pink peekaboo streaks under the top layer"),
    ("blue_black", "Blue Black", "blended", "black with a deep blue sheen"),
    ("split_dye", "Split Dye", "blended", "a split dye with one half black and the other half bright blonde"),
]

_PROMPT = (
    "Edit this photo and change only the hair. Give the person {description}. {colour_instruction} "
    "Keep the same face, identity, skin tone, expression, pose, facial hair, eyebrows, clothing, "
    "background and lighting. Adapt the style naturally to the person's own hair texture and "
    "length where the style allows it. "
    "The result must look like a realistic photograph."
)

_KEEP_COLOUR = "Keep the current hair colour."
_NEW_COLOUR = (
    "Colour the hair {description}, with natural looking depth, shine and realistic roots. "
    "Do not change the colour of the eyebrows or facial hair."
)

STYLE_SLUGS = {slug for slug, *_ in CATALOG}
COLOR_SLUGS = {slug for slug, *_ in COLORS}

_STYLE_DESC = {slug: desc for slug, _, _, desc in CATALOG}
_COLOR_DESC = {slug: desc for slug, _, _, desc in COLORS}


def build_prompt(style: str, color: str = DEFAULT_COLOR) -> str:
    """Build the full prompt for a (style, colour) pair. Both must be valid slugs."""
    if color == DEFAULT_COLOR or not _COLOR_DESC.get(color):
        colour_instruction = _KEEP_COLOUR
    else:
        colour_instruction = _NEW_COLOUR.format(description=_COLOR_DESC[color])
    return _PROMPT.format(description=_STYLE_DESC[style], colour_instruction=colour_instruction)


# slug -> prompt with the original colour. Kept so existing `style in STYLES` checks still work.
STYLES: dict[str, str] = {slug: build_prompt(slug) for slug in _STYLE_DESC}