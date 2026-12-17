"""FloraCure – DIMPSAR dataset class label mapping
Single source of truth for the DIMPSAR plant dataset 40 classes.
"""

DIMPSAR_LABELS: dict[int, dict[str, str]] = {
    0:  {"dataset_label": "Aloevera",       "common_name": "Aloe Vera"},
    1:  {"dataset_label": "Amla",           "common_name": "Amla"},
    2:  {"dataset_label": "Amruta_Balli",   "common_name": "Amruta Balli"},
    3:  {"dataset_label": "Arali",          "common_name": "Arali"},
    4:  {"dataset_label": "Ashoka",         "common_name": "Ashoka"},
    5:  {"dataset_label": "Ashwagandha",    "common_name": "Ashwagandha"},
    6:  {"dataset_label": "Avacado",        "common_name": "Avocado"},
    7:  {"dataset_label": "Bamboo",         "common_name": "Bamboo"},
    8:  {"dataset_label": "Basale",         "common_name": "Basale"},
    9:  {"dataset_label": "Betel",          "common_name": "Betel"},
    10: {"dataset_label": "Betel_Nut",      "common_name": "Betel Nut"},
    11: {"dataset_label": "Brahmi",         "common_name": "Brahmi"},
    12: {"dataset_label": "Castor",         "common_name": "Castor"},
    13: {"dataset_label": "Curry_Leaf",     "common_name": "Curry Leaf"},
    14: {"dataset_label": "Doddapatre",     "common_name": "Doddapatre"},
    15: {"dataset_label": "Ekka",           "common_name": "Ekka"},
    16: {"dataset_label": "Ganike",         "common_name": "Ganike"},
    17: {"dataset_label": "Gauva",          "common_name": "Guava"},
    18: {"dataset_label": "Geranium",       "common_name": "Geranium"},
    19: {"dataset_label": "Henna",          "common_name": "Henna"},
    20: {"dataset_label": "Hibiscus",       "common_name": "Hibiscus"},
    21: {"dataset_label": "Honge",          "common_name": "Honge"},
    22: {"dataset_label": "Insulin",        "common_name": "Insulin Plant"},
    23: {"dataset_label": "Jasmine",        "common_name": "Jasmine"},
    24: {"dataset_label": "Lemon",          "common_name": "Lemon"},
    25: {"dataset_label": "Lemon_grass",    "common_name": "Lemongrass"},
    26: {"dataset_label": "Mango",          "common_name": "Mango"},
    27: {"dataset_label": "Mint",           "common_name": "Mint"},
    28: {"dataset_label": "Nagadali",       "common_name": "Nagadali"},
    29: {"dataset_label": "Neem",           "common_name": "Neem"},
    30: {"dataset_label": "Nithyapushpa",   "common_name": "Nithyapushpa"},
    31: {"dataset_label": "Nooni",          "common_name": "Nooni"},
    32: {"dataset_label": "Pappaya",        "common_name": "Papaya"},
    33: {"dataset_label": "Pepper",         "common_name": "Pepper"},
    34: {"dataset_label": "Pomegranate",    "common_name": "Pomegranate"},
    35: {"dataset_label": "Raktachandini",  "common_name": "Raktachandini"},
    36: {"dataset_label": "Rose",           "common_name": "Rose"},
    37: {"dataset_label": "Sapota",         "common_name": "Sapota"},
    38: {"dataset_label": "Tulasi",         "common_name": "Tulsi"},
    39: {"dataset_label": "Wood_sorel",     "common_name": "Wood Sorrel"},
}

def get_common_name(class_index: int) -> str:
    """Return the corrected display name for a DIMPSAR class index."""
    return DIMPSAR_LABELS[class_index]["common_name"]

def get_dataset_label(class_index: int) -> str:
    """Return the original parquet label string for a DIMPSAR class index."""
    return DIMPSAR_LABELS[class_index]["dataset_label"]
