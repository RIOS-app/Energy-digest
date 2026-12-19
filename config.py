"""Sources, keywords and tuning knobs. Edit this file to change what the digest covers."""
from urllib.parse import quote

HOURS_BACK = 24
MAX_ARTICLES_TO_AI = 120     # raised from 90 so ESG doesn't crowd out the rest
MIN_AFRICA_SHARE = 30        # try to always include this many Africa-tagged items
MIN_ESG_SHARE = 20           # try to always include this many ESG-tagged items (used by collect.py)
TOP_STORIES = 5
MAX_PER_SECTION = 6

# (name, rss_url, region)  region: "global" or "africa"
FEEDS = [
    ("OilPrice.com", "https://oilprice.com/rss/main", "global"),
    ("Rigzone", "https://www.rigzone.com/news/rss/rigzone_latest.aspx", "global"),
    ("Utility Dive", "https://www.utilitydive.com/feeds/news/", "global"),
    ("Carbon Brief", "https://www.carbonbrief.org/feed/", "global"),
    ("Energy Monitor", "https://www.energymonitor.ai/feed/", "global"),
    ("CleanTechnica", "https://cleantechnica.com/feed/", "global"),
    ("Renewable Energy World", "https://www.renewableenergyworld.com/feed/", "global"),
    ("World Nuclear News", "https://www.world-nuclear-news.org/rss", "global"),
    ("Offshore Technology", "https://www.offshore-technology.com/feed/", "global"),
    ("Power Technology", "https://www.power-technology.com/feed/", "global"),
    ("Energy Capital & Power", "https://energycapitalpower.com/feed/", "africa"),
]


def _gnews(q, region):
    url = ("https://news.google.com/rss/search?q=" + quote(q + " when:1d")
           + "&hl=en-NG&gl=NG&ceid=NG:en")
    return (f"Google News: {q[:28]}", url, region)


# Google News queries act as a safety net (they carry many outlets, incl. African ones)
FEEDS += [
    _gnews("Nigeria oil gas NNPC Dangote refinery NUPRC", "africa"),
    _gnews("Africa energy power electricity grid", "africa"),
    _gnews("Africa solar wind renewable energy", "africa"),
    _gnews("OPEC oil price crude", "global"),
    _gnews("LNG natural gas market", "global"),
    _gnews("energy transition renewables policy", "global"),
]

# ESG / sustainability coverage
FEEDS += [
    _gnews("ESG energy sector", "global"),
    _gnews("sustainability sustainable energy", "global"),
    _gnews("net zero decarbonisation oil gas", "global"),
    _gnews('carbon credits OR "carbon market" OR "carbon tax"', "global"),
    _gnews('ISSB OR CSRD OR "climate disclosure" OR "sustainability reporting"', "global"),
    _gnews("ESG Nigeria OR Africa energy", "africa"),
    _gnews('"just energy transition" OR "clean cooking" OR "Mission 300" Africa', "africa"),
]

AFRICA_KEYWORDS = [
    "nigeria", "africa", "nnpc", "dangote", "nuprc", "ghana", "kenya", "angola", "egypt",
    "mozambique", "senegal", "namibia", "south africa", "eskom", "tanzania", "uganda",
    "ethiopia", "algeria", "libya", "morocco", "mauritania", "cote d'ivoire", "ivory coast",
    "gabon", "congo", "zambia", "zimbabwe", "lagos", "abuja", "niger delta", "sonatrach",
    "afdb", "african development bank", "ecowas", "mission 300", "sierra leone", "cameroon",
    "rwanda", "botswana", "tunisia", "sudan", "liberia", "sasol",
]

ENERGY_KEYWORDS = [
    "oil", "gas", "lng", "crude", "opec", "refinery", "pipeline", "solar", "wind", "grid",
    "power", "electric", "nuclear", "coal", "hydrogen", "battery", "renewable", "energy",
    "carbon", "emissions", "petroleum", "drilling", "offshore", "utility", "storage",
    # added for ESG / sustainability
    "esg", "sustainab", "climate", "net zero", "net-zero", "decarbon", "clean energy",
    "carbon credit", "carbon market", "biofuel", "clean cooking", "energy transition",
]

ESG_KEYWORDS = [
    "esg", "sustainab", "net zero", "net-zero", "decarbon", "carbon credit", "carbon market",
    "carbon tax", "climate disclosure", "csrd", "issb", "tcfd", "greenwashing", "scope 3",
    "just transition", "energy transition", "clean cooking", "green bond",
    "sustainability-linked",
]

CATEGORIES = ["Oil & Gas", "Power & Renewables", "Policy & Markets", "ESG & Sustainability", "Africa"]

FALLBACK_IMAGE = ""   # optional: URL of your logo/banner used when an article has no image