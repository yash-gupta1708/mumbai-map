#!/usr/bin/env python3
"""Convert the Mumbai CSV into frontend-ready JSON/GeoJSON."""

from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE_CSVS = [
    ROOT / "data" / "mumbai_master_places_pipe.csv",
    ROOT / "data" / "mumbai_added_places_pipe.csv",
    ROOT / "data" / "mumbai_image_places_pipe.csv",
]
PLACES_JSON = ROOT / "data" / "places.json"
AREAS_GEOJSON = ROOT / "data" / "mumbai-areas.geojson"
TRANSIT_JSON = ROOT / "data" / "transit.json"
GEOCODE_CACHE = ROOT / "data" / "geocode-cache.json"


AREA_CENTERS = {
    "juhu": (19.1073, 72.8263),
    "andheri west": (19.1367, 72.8278),
    "lokhandwala": (19.1417, 72.8247),
    "versova": (19.1316, 72.8141),
    "bandra west": (19.0607, 72.8360),
    "pali hill": (19.0687, 72.8263),
    "linking road": (19.0653, 72.8338),
    "ranwar": (19.0604, 72.8331),
    "khar west": (19.0725, 72.8344),
    "mahim": (19.0358, 72.8400),
    "sion": (19.0434, 72.8610),
    "dadar": (19.0178, 72.8478),
    "matunga": (19.0274, 72.8553),
    "prabhadevi": (19.0166, 72.8295),
    "worli": (19.0096, 72.8154),
    "lower parel": (18.9985, 72.8258),
    "tardeo": (18.9722, 72.8148),
    "cumballa hill": (18.9686, 72.8051),
    "grant road": (18.9633, 72.8130),
    "marine drive": (18.9440, 72.8236),
    "churchgate": (18.9351, 72.8277),
    "fort": (18.9340, 72.8343),
    "kala ghoda": (18.9284, 72.8324),
    "colaba": (18.9067, 72.8147),
    "ballard estate": (18.9460, 72.8400),
    "csmt": (18.9398, 72.8355),
    "dhobi talao": (18.9447, 72.8318),
    "charni road": (18.9558, 72.8184),
    "girgaon": (18.9538, 72.8138),
    "chowpatty": (18.9546, 72.8137),
    "malabar hill": (18.9548, 72.7952),
    "walkeshwar": (18.9479, 72.7956),
    "bhuleshwar": (18.9520, 72.8286),
    "bhendi bazaar": (18.9590, 72.8338),
    "bohri mohalla": (18.9581, 72.8334),
    "nagpada": (18.9698, 72.8280),
    "agripada": (18.9750, 72.8295),
    "byculla": (18.9763, 72.8324),
    "borivali": (19.2307, 72.8567),
    "gorai": (19.2378, 72.7827),
    "sgnp": (19.2147, 72.9106),
    "powai": (19.1176, 72.9060),
    "vile parle east": (19.1007, 72.8513),
    "south mumbai": (18.9388, 72.8258),
    "new panvel": (19.0236, 73.1228),
    "vile parle west": (19.1048, 72.8368),
    "bkc": (19.0665, 72.8687),
    "vashi": (19.0760, 72.9986),
    "kharghar": (19.0470, 73.0660),
    "belapur": (19.0180, 73.0390),
    "seawoods": (19.0148, 73.0120),
    "turbhe": (19.0651, 73.0198),
    "juinagar": (19.0509, 73.0153),
    "vile parle": (19.1002, 72.8404),
    "santacruz": (19.0826, 72.8410),
}


AREA_POLYGONS = {
    "Juhu": [
        [72.8060, 19.0990],
        [72.8330, 19.0990],
        [72.8380, 19.1140],
        [72.8240, 19.1220],
        [72.8060, 19.1160],
        [72.8060, 19.0990],
    ],
    "Andheri West": [
        [72.8060, 19.1220],
        [72.8460, 19.1220],
        [72.8490, 19.1490],
        [72.8200, 19.1540],
        [72.8060, 19.1390],
        [72.8060, 19.1220],
    ],
    "Bandra West": [
        [72.8200, 19.0440],
        [72.8490, 19.0440],
        [72.8520, 19.0730],
        [72.8260, 19.0770],
        [72.8200, 19.0600],
        [72.8200, 19.0440],
    ],
    "Khar West": [
        [72.8240, 19.0690],
        [72.8480, 19.0690],
        [72.8500, 19.0830],
        [72.8290, 19.0860],
        [72.8240, 19.0780],
        [72.8240, 19.0690],
    ],
    "Mahim": [
        [72.8300, 19.0250],
        [72.8510, 19.0250],
        [72.8540, 19.0430],
        [72.8370, 19.0460],
        [72.8300, 19.0360],
        [72.8300, 19.0250],
    ],
    "Dadar": [
        [72.8380, 19.0040],
        [72.8590, 19.0040],
        [72.8620, 19.0240],
        [72.8420, 19.0280],
        [72.8380, 19.0150],
        [72.8380, 19.0040],
    ],
    "Matunga": [
        [72.8480, 19.0190],
        [72.8700, 19.0190],
        [72.8720, 19.0390],
        [72.8540, 19.0410],
        [72.8480, 19.0290],
        [72.8480, 19.0190],
    ],
    "Worli": [
        [72.7990, 18.9920],
        [72.8310, 18.9920],
        [72.8330, 19.0170],
        [72.8070, 19.0190],
        [72.7990, 19.0060],
        [72.7990, 18.9920],
    ],
    "Malabar Hill": [
        [72.7860, 18.9430],
        [72.8080, 18.9430],
        [72.8100, 18.9640],
        [72.7910, 18.9680],
        [72.7860, 18.9530],
        [72.7860, 18.9430],
    ],
    "Fort": [
        [72.8260, 18.9260],
        [72.8450, 18.9260],
        [72.8460, 18.9440],
        [72.8290, 18.9460],
        [72.8260, 18.9360],
        [72.8260, 18.9260],
    ],
    "Kala Ghoda": [
        [72.8270, 18.9230],
        [72.8370, 18.9230],
        [72.8380, 18.9320],
        [72.8290, 18.9340],
        [72.8270, 18.9290],
        [72.8270, 18.9230],
    ],
    "Colaba": [
        [72.8040, 18.8940],
        [72.8230, 18.8940],
        [72.8260, 18.9130],
        [72.8090, 18.9180],
        [72.8040, 18.9050],
        [72.8040, 18.8940],
    ],
    "Borivali / SGNP": [
        [72.8400, 19.1820],
        [72.9250, 19.1820],
        [72.9320, 19.2440],
        [72.8560, 19.2520],
        [72.8400, 19.2120],
        [72.8400, 19.1820],
    ],
    "Powai": [
        [72.8880, 19.1010],
        [72.9280, 19.1010],
        [72.9310, 19.1290],
        [72.8980, 19.1330],
        [72.8880, 19.1170],
        [72.8880, 19.1010],
    ],
}


AREA_KEYWORDS = [
    ("Lokhandwala", "lokhandwala"),
    ("Versova", "versova"),
    ("Juhu", "juhu"),
    ("Pali Hill", "pali hill"),
    ("Linking Road", "linking road"),
    ("Ranwar", "ranwar"),
    ("Bandra West", "bandra west"),
    ("Khar West", "khar west"),
    ("Mahim", "mahim"),
    ("Sion", "sion"),
    ("Matunga", "matunga"),
    ("Dadar", "dadar"),
    ("Prabhadevi", "prabhadevi"),
    ("Worli", "worli"),
    ("Lower Parel", "lower parel"),
    ("Tardeo", "tardeo"),
    ("Cumballa Hill", "cumballa hill"),
    ("Grant Road", "grant road"),
    ("Churchgate", "churchgate"),
    ("Marine Drive", "marine drive"),
    ("Kala Ghoda", "kala ghoda"),
    ("Ballard Estate", "ballard estate"),
    ("CSMT", "csmtr"),
    ("CSMT", "csmt"),
    ("Dhobi Talao", "dhobi talao"),
    ("Fort", "fort"),
    ("Colaba", "colaba"),
    ("Charni Road", "charni road"),
    ("Chowpatty", "chowpatty"),
    ("Girgaon", "girgaon"),
    ("Girgaon", "girgaum"),
    ("Walkeshwar", "walkeshwar"),
    ("Malabar Hill", "malabar hill"),
    ("Bhuleshwar", "bhuleshwar"),
    ("Bohri Mohalla", "bohri mohalla"),
    ("Bhendi Bazaar", "bhendi bazaar"),
    ("Nagpada", "nagpada"),
    ("Agripada", "agripada"),
    ("Byculla", "byculla"),
    ("Borivali", "borivali"),
    ("Gorai", "gorai"),
    ("SGNP", "sgnp"),
    ("SGNP", "sanjay gandhi national park"),
    ("Powai", "powai"),
    ("Vile Parle East", "vile parle east"),
    ("Vile Parle", "ville parle"),
    ("Vile Parle West", "vile parle west"),
    ("Santacruz", "santacruz"),
    ("South Mumbai", "south mumbai"),
    ("New Panvel", "new panvel"),
    ("Andheri West", "andheri west"),
    ("Oshiwara", "oshiwara"),
    ("BKC", "bkc"),
    ("Vashi", "vashi"),
    ("Kharghar", "kharghar"),
    ("Belapur", "belapur"),
    ("Seawoods", "seawoods"),
    ("Turbhe", "turbhe"),
    ("Juinagar", "juinagar"),
]


CATEGORY_RULES = [
    ("religious", ["temple", "mosque", "church", "dargah", "jain", "synagogue", "heritage zone"]),
    ("sightseeing", ["beach", "museum", "caves", "park", "precinct", "district", "promenade", "architecture", "unesco", "dock", "market", "archaeology", "walkable"]),
    ("eatery", ["bakery", "cafe", "food", "juice", "bar", "brewery", "thali", "desserts", "falooda", "restaurant", "steakhouse", "coffee", "kebabs", "seafood", "khichdi", "sandwiches", "street"]),
    ("activity", ["adventure", "water activity"]),
]


POPUP_COLORS = {
    "eatery": "#f97316",
    "sightseeing": "#0f766e",
    "religious": "#7c3aed",
    "activity": "#0284c7",
    "stay": "#dc2626",
    "other": "#475569",
}


POLYGON_CENTER_OVERRIDES = {
    "Oshiwara": "andheri west",
    "Pali Hill": "pali hill",
    "Linking Road": "linking road",
    "Vile Parle East": "vile parle east",
    "CSMT": "csmt",
    "SGNP": "sgnp",
    "Borivali / SGNP": "borivali",
}


AREA_GROUPS = {
    "Juhu": {"Juhu", "Vile Parle East"},
    "Andheri West": {"Andheri West", "Lokhandwala", "Versova", "Oshiwara"},
    "Bandra West": {"Bandra West", "Pali Hill", "Linking Road", "Ranwar"},
    "Khar West": {"Khar West"},
    "Mahim": {"Mahim"},
    "Dadar": {"Dadar", "Prabhadevi"},
    "Matunga": {"Matunga", "Sion"},
    "Worli": {"Worli", "Lower Parel", "Tardeo", "Cumballa Hill"},
    "Malabar Hill": {"Malabar Hill", "Walkeshwar", "Charni Road", "Chowpatty", "Girgaon"},
    "Fort": {"Fort", "Ballard Estate", "CSMT", "Churchgate", "Dhobi Talao"},
    "Kala Ghoda": {"Kala Ghoda"},
    "Colaba": {"Colaba", "South Mumbai"},
    "Borivali / SGNP": {"Borivali", "SGNP", "Gorai"},
    "Powai": {"Powai", "New Panvel"},
}


HOME = {
    "id": "kabra-prarthana",
    "name": "Kabra Prarthana",
    "category": "Stay",
    "normalizedCategory": "stay",
    "area": "Gulmohar Road / MHADA Colony Juhu / Vile Parle West",
    "rating": None,
    "famousFor": "Your home base for this Mumbai map.",
    "pricePoint": None,
    "lat": 19.1065,
    "lng": 72.8364,
    "anchorArea": "Juhu",
    "coordinateSource": "approximate-address-match",
    "color": POPUP_COLORS["stay"],
    "isHome": True,
}


STATIONS = [
    {"id": "churchgate", "name": "Churchgate", "lat": 18.9349, "lng": 72.8268, "mode": "local", "systems": ["Western Line"]},
    {"id": "marine-lines", "name": "Marine Lines", "lat": 18.9447, "lng": 72.8242, "mode": "local", "systems": ["Western Line"]},
    {"id": "charni-road", "name": "Charni Road", "lat": 18.9555, "lng": 72.8188, "mode": "local", "systems": ["Western Line"]},
    {"id": "grant-road", "name": "Grant Road", "lat": 18.9640, "lng": 72.8166, "mode": "local", "systems": ["Western Line"]},
    {"id": "mumbai-central", "name": "Mumbai Central", "lat": 18.9690, "lng": 72.8193, "mode": "local", "systems": ["Western Line"]},
    {"id": "mahalaxmi", "name": "Mahalaxmi", "lat": 18.9822, "lng": 72.8190, "mode": "local", "systems": ["Western Line"]},
    {"id": "lower-parel", "name": "Lower Parel", "lat": 18.9948, "lng": 72.8301, "mode": "local", "systems": ["Western Line"]},
    {"id": "prabhadevi", "name": "Prabhadevi", "lat": 19.0160, "lng": 72.8424, "mode": "local", "systems": ["Western Line"]},
    {"id": "dadar-wr", "name": "Dadar (Western)", "lat": 19.0185, "lng": 72.8439, "mode": "local", "systems": ["Western Line"]},
    {"id": "matunga-road", "name": "Matunga Road", "lat": 19.0271, "lng": 72.8464, "mode": "local", "systems": ["Western Line"]},
    {"id": "mahim-jn", "name": "Mahim Junction", "lat": 19.0367, "lng": 72.8464, "mode": "local", "systems": ["Western Line"]},
    {"id": "bandra", "name": "Bandra", "lat": 19.0548, "lng": 72.8402, "mode": "local", "systems": ["Western Line", "Harbour Line"]},
    {"id": "khar-road", "name": "Khar Road", "lat": 19.0694, "lng": 72.8397, "mode": "local", "systems": ["Western Line"]},
    {"id": "santacruz", "name": "Santacruz", "lat": 19.0810, "lng": 72.8415, "mode": "local", "systems": ["Western Line"]},
    {"id": "vile-parle", "name": "Vile Parle", "lat": 19.0991, "lng": 72.8463, "mode": "local", "systems": ["Western Line"]},
    {"id": "andheri-rail", "name": "Andheri", "lat": 19.1197, "lng": 72.8464, "mode": "local", "systems": ["Western Line"]},
    {"id": "jogeshwari", "name": "Jogeshwari", "lat": 19.1349, "lng": 72.8486, "mode": "local", "systems": ["Western Line"]},
    {"id": "goregaon", "name": "Goregaon", "lat": 19.1647, "lng": 72.8494, "mode": "local", "systems": ["Western Line", "Harbour Line"]},
    {"id": "borivali", "name": "Borivali", "lat": 19.2296, "lng": 72.8575, "mode": "local", "systems": ["Western Line"]},
    {"id": "csmt-rail", "name": "CSMT", "lat": 18.9398, "lng": 72.8354, "mode": "local", "systems": ["Central Line", "Harbour Line"]},
    {"id": "byculla", "name": "Byculla", "lat": 18.9767, "lng": 72.8331, "mode": "local", "systems": ["Central Line"]},
    {"id": "parel", "name": "Parel", "lat": 18.9988, "lng": 72.8402, "mode": "local", "systems": ["Central Line"]},
    {"id": "dadar-cr", "name": "Dadar (Central)", "lat": 19.0182, "lng": 72.8447, "mode": "local", "systems": ["Central Line"]},
    {"id": "matunga-cr", "name": "Matunga", "lat": 19.0283, "lng": 72.8578, "mode": "local", "systems": ["Central Line"]},
    {"id": "sion-rail", "name": "Sion", "lat": 19.0467, "lng": 72.8649, "mode": "local", "systems": ["Central Line"]},
    {"id": "kurla", "name": "Kurla", "lat": 19.0726, "lng": 72.8792, "mode": "local", "systems": ["Central Line", "Harbour Line"]},
    {"id": "ghatkopar-rail", "name": "Ghatkopar", "lat": 19.0865, "lng": 72.9080, "mode": "local", "systems": ["Central Line"]},
    {"id": "dockyard-road", "name": "Dockyard Road", "lat": 18.9666, "lng": 72.8442, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "reay-road", "name": "Reay Road", "lat": 18.9761, "lng": 72.8448, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "sewri", "name": "Sewri", "lat": 18.9989, "lng": 72.8549, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "wadala-road", "name": "Wadala Road", "lat": 19.0179, "lng": 72.8561, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "kings-circle", "name": "King's Circle", "lat": 19.0273, "lng": 72.8569, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "gtb-nagar", "name": "GTB Nagar", "lat": 19.0409, "lng": 72.8648, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "chunabhatti", "name": "Chunabhatti", "lat": 19.0515, "lng": 72.8726, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "chembur", "name": "Chembur", "lat": 19.0626, "lng": 72.8989, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "turbhe", "name": "Turbhe", "lat": 19.0666, "lng": 73.0150, "mode": "local", "systems": ["Harbour Line", "Trans-Harbour Line"]},
    {"id": "vashi", "name": "Vashi", "lat": 19.0765, "lng": 72.9978, "mode": "local", "systems": ["Harbour Line", "Trans-Harbour Line"]},
    {"id": "sanpada", "name": "Sanpada", "lat": 19.0670, "lng": 73.0060, "mode": "local", "systems": ["Harbour Line", "Trans-Harbour Line"]},
    {"id": "juinagar", "name": "Juinagar", "lat": 19.0547, "lng": 73.0171, "mode": "local", "systems": ["Harbour Line", "Trans-Harbour Line"]},
    {"id": "nerul", "name": "Nerul", "lat": 19.0330, "lng": 73.0180, "mode": "local", "systems": ["Harbour Line", "Trans-Harbour Line"]},
    {"id": "seawoods-darave", "name": "Seawoods-Darave", "lat": 19.0149, "lng": 73.0178, "mode": "local", "systems": ["Harbour Line", "Trans-Harbour Line"]},
    {"id": "cbd-belapur", "name": "CBD Belapur", "lat": 19.0249, "lng": 73.0401, "mode": "local", "systems": ["Harbour Line", "Trans-Harbour Line"]},
    {"id": "kharghar", "name": "Kharghar", "lat": 19.0336, "lng": 73.0632, "mode": "local", "systems": ["Harbour Line"]},
    {"id": "versova", "name": "Versova", "lat": 19.1292, "lng": 72.8200, "mode": "metro", "systems": ["Metro Line 1"]},
    {"id": "dn-nagar", "name": "D.N. Nagar", "lat": 19.1241, "lng": 72.8310, "mode": "metro", "systems": ["Metro Line 1", "Metro Line 2A"]},
    {"id": "azad-nagar", "name": "Azad Nagar", "lat": 19.1203, "lng": 72.8371, "mode": "metro", "systems": ["Metro Line 1"]},
    {"id": "andheri-metro", "name": "Andheri Metro", "lat": 19.1190, "lng": 72.8465, "mode": "metro", "systems": ["Metro Line 1"]},
    {"id": "western-express-highway", "name": "WEH Metro", "lat": 19.1169, "lng": 72.8552, "mode": "metro", "systems": ["Metro Line 1"]},
    {"id": "marol-naka", "name": "Marol Naka", "lat": 19.0956, "lng": 72.8821, "mode": "metro", "systems": ["Metro Line 1", "Metro Line 3"]},
    {"id": "saki-naka", "name": "Saki Naka", "lat": 19.1027, "lng": 72.8881, "mode": "metro", "systems": ["Metro Line 1"]},
    {"id": "ghatkopar-metro", "name": "Ghatkopar Metro", "lat": 19.0860, "lng": 72.9080, "mode": "metro", "systems": ["Metro Line 1"]},
    {"id": "andheri-west-metro", "name": "Andheri West", "lat": 19.1340, "lng": 72.8342, "mode": "metro", "systems": ["Metro Line 2A"]},
    {"id": "lower-oshiwara", "name": "Lower Oshiwara", "lat": 19.1438, "lng": 72.8355, "mode": "metro", "systems": ["Metro Line 2A"]},
    {"id": "oshiwara-metro", "name": "Oshiwara", "lat": 19.1526, "lng": 72.8388, "mode": "metro", "systems": ["Metro Line 2A"]},
    {"id": "bangur-nagar", "name": "Bangur Nagar", "lat": 19.1669, "lng": 72.8428, "mode": "metro", "systems": ["Metro Line 2A"]},
    {"id": "malad-west-metro", "name": "Malad West", "lat": 19.1820, "lng": 72.8400, "mode": "metro", "systems": ["Metro Line 2A"]},
    {"id": "kandivali-west-metro", "name": "Kandivali West", "lat": 19.2050, "lng": 72.8420, "mode": "metro", "systems": ["Metro Line 2A"]},
    {"id": "borivali-west-metro", "name": "Borivali West", "lat": 19.2241, "lng": 72.8568, "mode": "metro", "systems": ["Metro Line 2A"]},
    {"id": "dahisar-east", "name": "Dahisar East", "lat": 19.2501, "lng": 72.8590, "mode": "metro", "systems": ["Metro Line 2A", "Metro Line 7"]},
    {"id": "gundavali", "name": "Gundavali", "lat": 19.1249, "lng": 72.8546, "mode": "metro", "systems": ["Metro Line 7"]},
    {"id": "jogeshwari-east-metro", "name": "Jogeshwari East", "lat": 19.1340, "lng": 72.8548, "mode": "metro", "systems": ["Metro Line 7"]},
    {"id": "goregaon-east-metro", "name": "Goregaon East", "lat": 19.1624, "lng": 72.8604, "mode": "metro", "systems": ["Metro Line 7"]},
    {"id": "magathane", "name": "Magathane", "lat": 19.1930, "lng": 72.8635, "mode": "metro", "systems": ["Metro Line 7"]},
    {"id": "borivali-east-metro", "name": "Borivali East", "lat": 19.2291, "lng": 72.8615, "mode": "metro", "systems": ["Metro Line 7"]},
    {"id": "cuffe-parade", "name": "Cuffe Parade", "lat": 18.9105, "lng": 72.8109, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "churchgate-metro", "name": "Churchgate Metro", "lat": 18.9329, "lng": 72.8266, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "hutatma-chowk", "name": "Hutatma Chowk", "lat": 18.9314, "lng": 72.8347, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "csmt-metro", "name": "CSMT Metro", "lat": 18.9399, "lng": 72.8353, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "kalbadevi", "name": "Kalbadevi", "lat": 18.9510, "lng": 72.8295, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "girgaon-metro", "name": "Girgaon", "lat": 18.9582, "lng": 72.8177, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "grant-road-metro", "name": "Grant Road Metro", "lat": 18.9664, "lng": 72.8145, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "mahalaxmi-metro", "name": "Mahalaxmi Metro", "lat": 18.9795, "lng": 72.8210, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "science-museum", "name": "Science Museum", "lat": 18.9902, "lng": 72.8264, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "acharya-atre-chowk", "name": "Acharya Atre Chowk", "lat": 18.9995, "lng": 72.8193, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "worli-metro", "name": "Worli", "lat": 19.0095, "lng": 72.8158, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "siddhivinayak", "name": "Siddhivinayak", "lat": 19.0153, "lng": 72.8307, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "dadar-metro", "name": "Dadar Metro", "lat": 19.0186, "lng": 72.8445, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "shitaladevi", "name": "Shitaladevi", "lat": 19.0370, "lng": 72.8383, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "dharavi", "name": "Dharavi", "lat": 19.0467, "lng": 72.8562, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "bandra-colony", "name": "Bandra Colony", "lat": 19.0620, "lng": 72.8465, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "santacruz-metro", "name": "Santacruz Metro", "lat": 19.0790, "lng": 72.8410, "mode": "metro", "systems": ["Metro Line 3"]},
    {"id": "seepz", "name": "SEEPZ", "lat": 19.1258, "lng": 72.8736, "mode": "metro", "systems": ["Metro Line 3"]},
]


LINES = [
    {
        "id": "western-line",
        "name": "Western Line",
        "mode": "local",
        "color": "#16a34a",
        "stationIds": [
            "churchgate",
            "marine-lines",
            "charni-road",
            "grant-road",
            "mumbai-central",
            "mahalaxmi",
            "lower-parel",
            "prabhadevi",
            "dadar-wr",
            "matunga-road",
            "mahim-jn",
            "bandra",
            "khar-road",
            "santacruz",
            "vile-parle",
            "andheri-rail",
            "jogeshwari",
            "goregaon",
            "borivali",
        ],
    },
    {
        "id": "central-line",
        "name": "Central Line",
        "mode": "local",
        "color": "#2563eb",
        "stationIds": [
            "csmt-rail",
            "byculla",
            "parel",
            "dadar-cr",
            "matunga-cr",
            "sion-rail",
            "kurla",
            "ghatkopar-rail",
        ],
    },
    {
        "id": "harbour-line",
        "name": "Harbour Line",
        "mode": "local",
        "color": "#f59e0b",
        "stationIds": [
            "csmt-rail",
            "dockyard-road",
            "reay-road",
            "sewri",
            "wadala-road",
            "kings-circle",
            "bandra",
            "mahim-jn",
            "kurla",
            "gtb-nagar",
            "chunabhatti",
            "chembur",
            "turbhe",
            "vashi",
            "sanpada",
            "juinagar",
            "nerul",
            "seawoods-darave",
            "cbd-belapur",
            "kharghar",
        ],
    },
    {
        "id": "metro-line-1",
        "name": "Metro Line 1",
        "mode": "metro",
        "color": "#3b82f6",
        "stationIds": [
            "versova",
            "dn-nagar",
            "azad-nagar",
            "andheri-metro",
            "western-express-highway",
            "marol-naka",
            "saki-naka",
            "ghatkopar-metro",
        ],
    },
    {
        "id": "metro-line-2a",
        "name": "Metro Line 2A",
        "mode": "metro",
        "color": "#eab308",
        "stationIds": [
            "dn-nagar",
            "andheri-west-metro",
            "lower-oshiwara",
            "oshiwara-metro",
            "bangur-nagar",
            "malad-west-metro",
            "kandivali-west-metro",
            "borivali-west-metro",
            "dahisar-east",
        ],
    },
    {
        "id": "metro-line-3",
        "name": "Metro Line 3",
        "mode": "metro",
        "color": "#14b8a6",
        "stationIds": [
            "cuffe-parade",
            "churchgate-metro",
            "hutatma-chowk",
            "csmt-metro",
            "kalbadevi",
            "girgaon-metro",
            "grant-road-metro",
            "mahalaxmi-metro",
            "science-museum",
            "acharya-atre-chowk",
            "worli-metro",
            "siddhivinayak",
            "dadar-metro",
            "shitaladevi",
            "dharavi",
            "bandra-colony",
            "santacruz-metro",
            "marol-naka",
            "seepz",
        ],
    },
    {
        "id": "metro-line-7",
        "name": "Metro Line 7",
        "mode": "metro",
        "color": "#ef4444",
        "stationIds": [
            "gundavali",
            "jogeshwari-east-metro",
            "goregaon-east-metro",
            "magathane",
            "borivali-east-metro",
            "dahisar-east",
        ],
    },
]


MANUAL_COORDINATE_HINTS = {
    "Kabra Prarthana": {"query": "Kabra Prarthana Gulmohar Road Juhu Vile Parle West Mumbai Maharashtra India"},
    "Juhu Beach": {"query": "Juhu Beach Mumbai Maharashtra India"},
    "Juhu Beach Kayaking": {"query": "Juhu Beach Mumbai Maharashtra India"},
    "Kala Ghoda": {"query": "Kala Ghoda Mumbai Maharashtra India"},
    "Chor Bazaar": {"query": "Chor Bazaar Mumbai Maharashtra India"},
    "Kanheri Caves": {"query": "Kanheri Caves Mumbai Maharashtra India"},
    "Elephanta Caves": {"query": "Elephanta Caves Mumbai Maharashtra India"},
    "Sanjay Gandhi National Park": {"query": "Sanjay Gandhi National Park Mumbai Maharashtra India"},
    "Gateway of India": {"query": "Gateway of India Mumbai Maharashtra India"},
}


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return cleaned or "place"


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def parse_rating(value: str) -> float | None:
    value = (value or "").strip()
    if not value or value.upper() == "N/A":
        return None
    try:
        return float(value)
    except ValueError:
        return None


def normalize_price(value: str) -> str | None:
    value = (value or "").strip()
    return None if not value or value.upper() == "N/A" else value


def significant_area_tokens(area: str) -> list[str]:
    stopwords = {
        "mumbai",
        "india",
        "road",
        "near",
        "side",
        "west",
        "east",
        "south",
        "north",
        "complex",
        "restaurant",
        "cafe",
        "food",
        "and",
        "the",
    }
    tokens = re.findall(r"[a-z]+", area.lower())
    return [token for token in tokens if len(token) >= 4 and token not in stopwords]


def load_geocode_cache() -> dict:
    if GEOCODE_CACHE.exists():
        return json.loads(GEOCODE_CACHE.read_text(encoding="utf-8"))
    return {}


def row_score(row: dict) -> tuple[int, int]:
    fields = [
        row.get("Category"),
        row.get("Area/Address"),
        row.get("Rating"),
        row.get("Famous for"),
        row.get("Price point"),
    ]
    filled = sum(1 for field in fields if (field or "").strip())
    detail_length = sum(len((field or "").strip()) for field in fields)
    return filled, detail_length


def load_source_rows() -> list[dict]:
    deduped: dict[str, dict] = {}
    order: list[str] = []
    for path in SOURCE_CSVS:
        if not path.exists():
            continue
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle, delimiter="|")
            for row in reader:
                name = (row.get("Name") or "").strip()
                if not name:
                    continue
                normalized = name.lower()
                cleaned = {key: (value or "").strip() for key, value in row.items()}
                if normalized not in deduped:
                    deduped[normalized] = cleaned
                    order.append(normalized)
                    continue
                if row_score(cleaned) > row_score(deduped[normalized]):
                    deduped[normalized] = cleaned
    return [deduped[key] for key in order]


def classify_category(raw: str) -> str:
    text = normalize_text(raw)
    if "stay" in text or "hotel" in text or "hostel" in text:
        return "stay"
    for category, keywords in CATEGORY_RULES:
        if any(keyword in text for keyword in keywords):
            return category
    return "other"


def resolve_anchor(area: str) -> tuple[str, tuple[float, float]]:
    text = normalize_text(area)
    for label, keyword in AREA_KEYWORDS:
        if keyword in text:
            lookup = POLYGON_CENTER_OVERRIDES.get(label, label).lower()
            return label, AREA_CENTERS[lookup]
    return "South Mumbai", AREA_CENTERS["south mumbai"]


def offset_point(lat: float, lng: float, index: int) -> tuple[float, float]:
    if index == 0:
        return lat, lng
    ring = (index + 5) // 6
    angle = (index * 137.5) % 360
    distance = 0.0045 * ring
    lat_offset = distance * math.cos(math.radians(angle))
    lng_offset = distance * math.sin(math.radians(angle))
    return round(lat + lat_offset, 6), round(lng + lng_offset, 6)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius = 6371.0
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius * c


def closest_station(lat: float, lng: float) -> tuple[dict, float]:
    best_station = None
    best_distance = None
    for station in STATIONS:
        distance = haversine_km(lat, lng, station["lat"], station["lng"])
        if best_distance is None or distance < best_distance:
            best_station = station
            best_distance = distance
    assert best_station is not None and best_distance is not None
    return best_station, round(best_distance, 2)


def add_distance_fields(place: dict, home_lat: float, home_lng: float) -> dict:
    station, station_distance = closest_station(place["lat"], place["lng"])
    home_distance = round(haversine_km(place["lat"], place["lng"], home_lat, home_lng), 2)
    place["distanceFromHomeKm"] = home_distance
    place["nearestStation"] = {
        "id": station["id"],
        "name": station["name"],
        "mode": station["mode"],
        "systems": station["systems"],
        "distanceKm": station_distance,
    }
    return place


def geocoded_coordinates(name: str, area: str, cache: dict) -> tuple[float, float, str] | None:
    entry = cache.get(name)
    if not entry:
        return None
    lat = entry.get("lat")
    lng = entry.get("lng")
    if lat is None or lng is None:
        return None
    query = (entry.get("query") or "").lower()
    display_name = (entry.get("display_name") or "").lower()
    lowered_name = name.lower()
    source = entry.get("source") or "geocoded-cache"
    area_tokens = significant_area_tokens(area)
    if (
        source == "geocoded-nominatim"
        and area_tokens
        and display_name
        and not any(token in display_name for token in area_tokens)
    ):
        return None
    if source == "geocoded-nominatim":
        _, (anchor_lat, anchor_lng) = resolve_anchor(area)
        if haversine_km(float(lat), float(lng), anchor_lat, anchor_lng) > 8:
            return None
    if source == "geocoded-nominatim" and lowered_name not in query:
        source = "geocoded-area-fallback"
    return float(lat), float(lng), source


def build_places() -> list[dict]:
    geocode_cache = load_geocode_cache()
    rows = load_source_rows()

    area_counts: dict[str, int] = {"Juhu": 1}
    home = dict(HOME)
    home_geocoded = geocoded_coordinates(home["name"], home["area"], geocode_cache)
    if home_geocoded:
        home["lat"], home["lng"], home["coordinateSource"] = home_geocoded
    home_lat = home["lat"]
    home_lng = home["lng"]
    places = [add_distance_fields(home, home_lat, home_lng)]

    for row in rows:
        area = (row.get("Area/Address") or "").strip()
        anchor_label, (base_lat, base_lng) = resolve_anchor(area)
        area_index = area_counts.get(anchor_label, 0)
        area_counts[anchor_label] = area_index + 1
        lat, lng = offset_point(base_lat, base_lng, area_index)
        normalized_category = classify_category(row.get("Category") or "")

        place = {
            "id": slugify(row["Name"]),
            "name": row["Name"].strip(),
            "category": (row.get("Category") or "").strip(),
            "normalizedCategory": normalized_category,
            "area": area,
            "rating": parse_rating(row.get("Rating") or ""),
            "famousFor": (row.get("Famous for") or "").strip() or None,
            "pricePoint": normalize_price(row.get("Price point") or ""),
            "lat": lat,
            "lng": lng,
            "anchorArea": anchor_label,
            "coordinateSource": "approximate-area-centroid",
            "color": POPUP_COLORS[normalized_category],
            "isHome": False,
        }
        exact = geocoded_coordinates(place["name"], area, geocode_cache)
        if exact:
            place["lat"], place["lng"], place["coordinateSource"] = exact
        places.append(add_distance_fields(place, home_lat, home_lng))

    return places


def build_area_geojson(places: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for place in places:
        if place.get("isHome"):
            continue
        counts[place["anchorArea"]] = counts.get(place["anchorArea"], 0) + 1

    features = []
    for area_name, coordinates in AREA_POLYGONS.items():
        center_key = POLYGON_CENTER_OVERRIDES.get(area_name, area_name).lower()
        center_lat, center_lng = AREA_CENTERS[center_key]
        area_count = sum(counts.get(anchor, 0) for anchor in AREA_GROUPS.get(area_name, {area_name}))
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "name": area_name,
                    "center": [center_lng, center_lat],
                    "placeCount": area_count,
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [coordinates],
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


def build_transit_data(places: list[dict]) -> dict:
    station_lookup = {station["id"]: station for station in STATIONS}
    lines = []
    for line in LINES:
        coordinates = [
            [station_lookup[station_id]["lng"], station_lookup[station_id]["lat"]]
            for station_id in line["stationIds"]
        ]
        lines.append(
            {
                **line,
                "coordinates": coordinates,
            }
        )

    home = next((place for place in places if place.get("isHome")), dict(HOME))
    home_station, home_station_distance = closest_station(home["lat"], home["lng"])
    home["nearestStation"] = {
        "id": home_station["id"],
        "name": home_station["name"],
        "mode": home_station["mode"],
        "systems": home_station["systems"],
        "distanceKm": home_station_distance,
    }

    return {
        "home": home,
        "stations": STATIONS,
        "lines": lines,
        "notes": {
            "distanceMethod": "straight-line approximation",
            "coordinatePrecision": "major places and transit stations are plotted approximately for planning use",
        },
    }


def main() -> None:
    places = build_places()
    areas = build_area_geojson(places)
    transit = build_transit_data(places)
    PLACES_JSON.write_text(json.dumps(places, indent=2), encoding="utf-8")
    AREAS_GEOJSON.write_text(json.dumps(areas, indent=2), encoding="utf-8")
    TRANSIT_JSON.write_text(json.dumps(transit, indent=2), encoding="utf-8")
    print(f"Wrote {len(places)} places to {PLACES_JSON}")
    print(f"Wrote {len(areas['features'])} areas to {AREAS_GEOJSON}")
    print(f"Wrote {len(transit['stations'])} stations and {len(transit['lines'])} lines to {TRANSIT_JSON}")


if __name__ == "__main__":
    main()
