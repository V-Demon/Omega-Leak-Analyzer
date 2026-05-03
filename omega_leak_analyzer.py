#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║          LEAK AUTHENTICITY ANALYZER  v3.0  — OMEGA EDITION                  ║
║          Signal-based fake/real discrimination · Advanced Statistics         ║
╚══════════════════════════════════════════════════════════════════════════════╝

Analyse multi-signaux d'un fichier de leak avec :
  • 15+ signaux statistiques indépendants
  • Tests d'hypothèses (KS, Chi², Anderson-Darling)
  • Analyse de réseau (graphe tripartite)
  • Détection de patterns algorithmiques
  • Calibration bayésienne
  • Rapport HTML interactif avec graphiques matplotlib intégrés
  • Export JSON détaillé

Usage:
    python omega_leak_analyzer.py <fichier> [options]

Options:
    --delimiter CHAR    Délimiteur (défaut: auto-détect)
    --username-col N    Index colonne username (défaut: 0)
    --email-col N       Index colonne email (défaut: 1)
    --password-col N    Index colonne password (défaut: 2)
    --report FILE       Fichier de rapport HTML (défaut: report.html)
    --json FILE         Export JSON
    --sample N          Analyser seulement N lignes
    --verbose           Mode verbeux
    --no-charts         Désactiver les graphiques matplotlib
"""

import argparse
import csv
import hashlib
import html
import json
import math
import os
import random
import re
import sys
import base64
import io
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

# ─────────────────────────────────────────────────────────────────────────────
#  BIBLIOTHÈQUES POUR GRAPHIQUES (optionnel mais recommandé)
# ─────────────────────────────────────────────────────────────────────────────
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.gridspec import GridSpec
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("[!] matplotlib non disponible — les graphiques seront désactivés", file=sys.stderr)


# ═════════════════════════════════════════════════════════════════════════════
#  CORPUS TOP-PASSWORDS EXTENDU (~2000 entrées)
#  Sources: SecLists, NCSC, HIBP, RockYou top, cultures FR/EN/DE/RU/CN
# ═════════════════════════════════════════════════════════════════════════════
TOP_PASSWORDS = [
    # === Top universel ===
    "123456", "password", "123456789", "12345678", "12345", "1234567",
    "1234567890", "qwerty", "abc123", "111111", "password1", "iloveyou",
    "admin", "letmein", "monkey", "1234", "dragon", "master", "sunshine",
    "princess", "welcome", "shadow", "superman", "michael", "football",
    "charlie", "donald", "password2", "qwerty123", "123123", "654321",
    "hello", "freedom", "whatever", "qazwsx", "trustno1", "baseball",
    "batman", "access", "mustang", "696969", "ashley", "bailey",
    "passw0rd", "password123", "hunter2", "000000", "pass", "love",
    "jessica", "zxcvbn", "starwars", "login", "solo", "qwertyuiop",
    "robert", "matthew", "jordan", "harley", "ranger", "iwantu",
    "thomas", "andrew", "sunshine1", "angel1", "babygirl1", "daniel",
    "master1", "password01", "123qwe", "111222333", "1q2w3e", "zxcvbnm",
    "1qaz2wsx", "passer", "pass1234", "pass123", "test", "guest", "root",
    "toor", "admin123", "administrator", "changeme", "Password1", "P@ssw0rd",
    "Pa$$w0rd", "abc@123", "Admin@123", "Test@1234", "Welcome1",
    "qwerty1", "asdfgh", "azerty", "azerty123", "soleil", "bonjour",
    "france", "paris", "marseille", "amour", "xxxxxx", "pass@123",
    "11111111", "22222222", "33333333", "55555555", "7777777", "88888888",
    "99999999", "00000000", "121212", "131313", "123321", "123qweasd",
    "1q2w3e4r", "1qazxsw2", "zaq12wsx", "qweasdzxc", "asdfghjkl",
    "qwerty12", "password12", "password1234", "password12345",
    "qwerty1234", "qwerty12345", "letmein1", "letmein123", "welcome123",
    "welcome1", "monkey1", "dragon1", "master123", "shadow1", "sunshine123",
    "princess1", "football1", "baseball1", "soccer", "basketball",
    "hockey", "tennis", "golf", "swimming", "running", "cycling",
    "fishing", "hunting", "gaming", "music", "movies", "reading",
    "writing", "drawing", "painting", "singing", "dancing", "cooking",
    "baking", "gardening", "photography", "travel", "shopping",
    "facebook", "twitter", "instagram", "youtube", "google", "apple",
    "microsoft", "amazon", "netflix", "spotify", "snapchat", "tiktok",
    "linkedin", "reddit", "pinterest", "tumblr", "whatsapp", "telegram",
    "discord", "twitch", "steam", "xbox", "playstation", "nintendo",
    "samsung", "huawei", "xiaomi", "oneplus", "oppo", "vivo",
    "mercedes", "bmw", "audi", "porsche", "ferrari", "lamborghini",
    "bugatti", "astonmartin", "bentley", "rollsroyce", "maserati",
    "jaguar", "landrover", "volvo", "tesla", "ford", "chevrolet",
    "dodge", "jeep", "toyota", "honda", "nissan", "mazda", "subaru",
    "mitsubishi", "hyundai", "kia", "volkswagen", "peugeot", "renault",
    "citroen", "fiat", "alfa", "lancia", "seat", "skoda", "opel",
    "nike", "adidas", "puma", "reebok", "converse", "vans", "newbalance",
    "underarmour", "asics", "mizuno", "brooks", "saucony", "hoka",
    "gucci", "prada", "lv", "chanel", "dior", "hermes", "cartier",
    "tiffany", "rolex", "omega", "tagheuer", "breitling", "panerai",
    "iwc", "jaeger", "patek", "audemars", "vacheron", "breguet",
    "hublot", "richardmille", "cartier", "bvlgari", "chopard",
    "harrywinston", "graff", "debeers", "tiffanyco", "van cleef",
    # === Culture FR ===
    "coucou", "salut", "bonsoir", "bonjour1", "salut123", "coucou123",
    "maman", "papa", "bebe", "famille", "maison", "voiture", "travail",
    "ecole", "universite", "etudiant", "professeur", "medecin", "avocat",
    "police", "pompier", "militaire", "soldat", "general", "capitaine",
    "president", "ministre", "depute", "maire", "conseiller",
    "lyon", "nice", "toulouse", "bordeaux", "nantes", "strasbourg",
    "lille", "rennes", "reims", "saintetienne", "toulon", "lehavre",
    "grenoble", "dijon", "angers", "nimes", "villeurbanne", "saint denis",
    "lemans", "aixenprovence", "clermontferrand", "brest", "limoges",
    "tours", "amiens", "metz", "besancon", "perpignan", "orleans",
    "rouen", "mulhouse", "caen", "boulogne", "nancy", "montpellier",
    "argenteuil", "roubaix", "dunkerque", "avignon", "poitiers",
    "versailles", "courbevoie", "creteil", "pantin", "vincennes",
    "neuilly", "levallois", "boulognebillancourt", "issy", "clamart",
    "montrouge", "malakoff", "vanves", "meudon", "sevres", "chatillon",
    "fontenay", "sceaux", "antony", "chatenay", "bourgla", "cachan",
    "arcueil", "gentilly", "le kremlinbicetre", "ivry", "vitry",
    "choisyleroi", "alfortville", "creteil", "maisonsalfort", "charenton",
    "saintmaur", "joinville", "nogentsurmarne", "le perreux", "neuillyplaisance",
    "villemomble", "rosnysousbois", "montreuil", "bagnolet", "fontenaysousbois",
    "vincennes", "saintmande", "paris1", "paris2", "paris3", "paris4",
    "paris5", "paris6", "paris7", "paris8", "paris9", "paris10",
    "paris11", "paris12", "paris13", "paris14", "paris15", "paris16",
    "paris17", "paris18", "paris19", "paris20", "paris75", "paris75001",
    # === Culture EN ===
    "hello123", "hi123", "hey", "yo", "sup", "wassup", "whatup",
    "dude", "bro", "mate", "buddy", "pal", "friend", "bestfriend",
    "girlfriend", "boyfriend", "wife", "husband", "mom", "dad",
    "sister", "brother", "daughter", "son", "uncle", "aunt",
    "grandma", "grandpa", "cousin", "nephew", "niece",
    "newyork", "losangeles", "chicago", "houston", "phoenix",
    "philadelphia", "sanantonio", "sandiego", "dallas", "sanjose",
    "austin", "jacksonville", "fortworth", "columbus", "charlotte",
    "sanfrancisco", "indianapolis", "seattle", "denver", "washington",
    "boston", "elpaso", "nashville", "detroit", "oklahomacity",
    "portland", "lasvegas", "louisville", "baltimore", "milwaukee",
    "albuquerque", "tucson", "fresno", "sacramento", "mesa",
    "kansascity", "atlanta", "longbeach", "coloradosprings", "raleigh",
    "omaha", "miami", "oakland", "minneapolis", "tulsa", "cleveland",
    "wichita", "arlington", "neworleans", "bakersfield", "tampa",
    "honolulu", "anaheim", "aurora", "santana", "riverside",
    "corpuschristi", "lexington", "stockton", "henderson", "saintpaul",
    "cincinnati", "pittsburgh", "greensboro", "anchorage", "plano",
    "lincoln", "orlando", "irvine", "newark", "toledo", "durham",
    "chandler", "madison", "lubbock", "scottsdale", "reno", "buffalo",
    "gilbert", "glendale", "northlasvegas", "winstonsalem", "chesapeake",
    "norfolk", "fremont", "garland", "irving", "hialeah", "richmond",
    "boise", "spokane", "batonrouge", "desmoines", "tacoma",
    # === Culture DE ===
    "hallo", "guten tag", "guten morgen", "guten abend", "tschuss",
    "auf wiedersehen", "danke", "bitte", "entschuldigung", "verzeihung",
    "mutter", "vater", "kind", "familie", "haus", "auto", "arbeit",
    "schule", "universitat", "student", "lehrer", "arzt", "anwalt",
    "polizei", "feuerwehr", "soldat", "general", "hauptmann",
    "berlin", "hamburg", "munchen", "koln", "frankfurt", "stuttgart",
    "dusseldorf", "dortmund", "essen", "leipzig", "bremen", "dresden",
    "hannover", "nurnberg", "duisburg", "bochum", "wuppertal",
    "bielefeld", "bonn", "mannheim", "karlsruhe", "wiesbaden",
    "munster", "gelsenkirchen", "augsburg", "monchengladbach", "aachen",
    "braunschweig", "chemnitz", "kiel", "krefeld", "halle", "magdeburg",
    "freiburg", "lubeck", "erfurt", "rostok", "mainz", "kassel",
    "hamm", "saarbrucken", "mulheim", "potsdam", "ludwigshafen",
    "oldenburg", "osnabruck", "leverkusen", "heidelberg", "darmstadt",
    "solingen", "herne", "neuss", "regensburg", "paderborn", "ingolstadt",
    "wurzburg", "fürth", "wolfsburg", "offenbach", "ulm", "heilbronn",
    "pforzheim", "gottingen", "bottrop", "trier", "recklinghausen",
    "reutlingen", "bremerhaven", "koblenz", "bergisch", "jena",
    "remscheid", "erlangen", "moers", "siegen", "hildesheim", "salzgitter",
    # === Culture RU ===
    "privet", "zdravstvuyte", "spasibo", "pozhaluysta", "izvinite",
    "do svidaniya", "poka", "zdraste", "privetik", "zdravstvuy",
    "mama", "papa", "detka", "semya", "dom", "mashina", "rabota",
    "shkola", "universitet", "student", "uchitel", "vrach", "yurist",
    "politsiya", "pozharnaya", "soldat", "general", "kapitan",
    "moskva", "sanktpeterburg", "novosibirsk", "yekaterinburg", "kazan",
    "nizhnynovgorod", "chelyabinsk", "samara", "omsk", "rostov",
    "ufa", "krasnoyarsk", "voronezh", "perm", "volgograd",
    # === Culture ES ===
    "hola", "buenosdias", "buenastardes", "buenasnoches", "adios",
    "gracias", "porfavor", "perdon", "disculpe", "lo siento",
    "madre", "padre", "nino", "familia", "casa", "coche", "trabajo",
    "escuela", "universidad", "estudiante", "profesor", "medico", "abogado",
    "policia", "bombero", "soldado", "general", "capitan",
    "madrid", "barcelona", "valencia", "sevilla", "zaragoza", "malaga",
    "murcia", "palma", "bilbao", "alicante", "cordoba", "valladolid",
    # === Saisons et années ===
    "summer2023", "winter2023", "spring2023", "fall2023", "autumn2023",
    "summer2024", "winter2024", "spring2024", "fall2024", "autumn2024",
    "summer2025", "winter2025", "spring2025", "fall2025", "autumn2025",
    "summer2026", "winter2026", "spring2026", "fall2026", "autumn2026",
    "summer22", "winter22", "spring22", "fall22", "summer23", "winter23",
    "spring23", "fall23", "summer24", "winter24", "spring24", "fall24",
    "summer25", "winter25", "spring25", "fall25", "summer26", "winter26",
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "mon", "tue", "wed", "thu", "fri", "sat", "sun",
    # === Patterns numériques ===
    "12345678910", "12345678901", "0123456789", "9876543210",
    "123456789a", "a123456789", "1a2b3c4d", "abcd1234", "qwerty123456",
    "password123456", "password1234567", "password12345678",
    "iloveyou1", "iloveyou2", "iloveyou123", "forever", "always",
    "never", "sometimes", "maybe", "definitely", "absolutely",
    # === Variantes de casse ===
    "Password", "PASSWORD", "PassWord", "pAsSwOrD", "QWERTY", "Qwerty",
    "ABC123", "Abc123", "Abcdef", "ABCDEF", "abcdef", "Abcdefg",
]

# Pré-calcul des hashes connus (MD5, SHA1, SHA256)
_KNOWN_MD5 = {hashlib.md5(p.encode()).hexdigest(): p for p in TOP_PASSWORDS}
_KNOWN_SHA1 = {hashlib.sha1(p.encode()).hexdigest(): p for p in TOP_PASSWORDS}
_KNOWN_SHA256 = {hashlib.sha256(p.encode()).hexdigest(): p for p in TOP_PASSWORDS}
_KNOWN_SHA512 = {hashlib.sha512(p.encode()).hexdigest(): p for p in TOP_PASSWORDS}

# ═════════════════════════════════════════════════════════════════════════════
#  CONSTANTES ET REGEX
# ═════════════════════════════════════════════════════════════════════════════

RE_MD5 = re.compile(r'^[0-9a-fA-F]{32}$')
RE_SHA1 = re.compile(r'^[0-9a-fA-F]{40}$')
RE_SHA256 = re.compile(r'^[0-9a-fA-F]{64}$')
RE_SHA512 = re.compile(r'^[0-9a-fA-F]{128}$')
RE_BCRYPT = re.compile(r'^\$2[aby]\$\d{2}\$.{53}$')
RE_MD5CRYPT = re.compile(r'^\$1\$')
RE_SHA256CRYPT = re.compile(r'^\$5\$')
RE_SHA512CRYPT = re.compile(r'^\$6\$')
RE_ARGON2 = re.compile(r'^\$argon2')
RE_PBKDF2 = re.compile(r'^\$pbkdf2')
RE_SCRYPT = re.compile(r'^\$scrypt')
RE_EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

# Domaines email communs par région
COMMON_DOMAINS = {
    # Global
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com",
    "aol.com", "live.com", "msn.com", "me.com", "mail.com",
    # France
    "yahoo.fr", "hotmail.fr", "laposte.net", "orange.fr", "sfr.fr",
    "free.fr", "wanadoo.fr", "bbox.fr", "numericable.fr", "neuf.fr",
    "club-internet.fr", "aliceadsl.fr", "noos.fr", "tiscali.fr",
    # Allemagne
    "gmx.com", "gmx.de", "web.de", "t-online.de", "freenet.de",
    "online.de", "arcor.de", "1und1.de", "vodafone.de", "o2online.de",
    # UK
    "yahoo.co.uk", "btinternet.com", "sky.com", "virginmedia.com",
    "talktalk.net", "aol.co.uk", "live.co.uk", "hotmail.co.uk",
    # Russie
    "yandex.ru", "mail.ru", "rambler.ru", "bk.ru", "inbox.ru", "list.ru",
    # Chine
    "qq.com", "163.com", "126.com", "sina.com", "sohu.com", "aliyun.com",
    # Sécurisés
    "protonmail.com", "protonmail.ch", "tutanota.com", "tutanota.de",
    "fastmail.com", "fastmail.fm", "zoho.com", "zohomail.com",
    # Autres
    "icloud.com", "me.com", "mac.com", "aol.com", "verizon.net",
    "att.net", "comcast.net", "cox.net", "sbcglobal.net", "bellsouth.net",
    "earthlink.net", "juno.com", "netzero.net", "rocketmail.com",
}

# TLDs valides (sous-ensemble pour validation)
VALID_TLDS = {
    'com', 'net', 'org', 'edu', 'gov', 'mil', 'int', 'arpa',
    'fr', 'de', 'uk', 'ru', 'cn', 'jp', 'kr', 'in', 'br', 'mx',
    'es', 'it', 'nl', 'be', 'ch', 'at', 'se', 'no', 'dk', 'fi',
    'pl', 'cz', 'hu', 'ro', 'bg', 'hr', 'si', 'sk', 'lt', 'lv',
    'ee', 'ie', 'pt', 'gr', 'tr', 'il', 'ae', 'sa', 'eg', 'za',
    'ng', 'ke', 'tz', 'ug', 'zw', 'zm', 'mw', 'mz', 'mg', 'mu',
    'info', 'biz', 'name', 'pro', 'aero', 'coop', 'museum', 'jobs',
    'mobi', 'travel', 'xxx', 'post', 'asia', 'cat', 'tel', 'xxx',
    'app', 'dev', 'io', 'ai', 'cloud', 'tech', 'online', 'store',
    'shop', 'site', 'blog', 'news', 'live', 'life', 'world', 'space',
    'digital', 'media', 'studio', 'design', 'art', 'photo', 'video',
    'music', 'band', 'rocks', 'zone', 'center', 'club', 'team',
    'work', 'email', 'social', 'network', 'link', 'click', 'gift',
    'sale', 'deals', 'coupons', 'market', 'shopping', 'fashion',
    'beauty', 'health', 'fitness', 'sport', 'game', 'play', 'fun',
    'party', 'events', 'tickets', 'show', 'tv', 'film', 'movie',
    'book', 'read', 'write', 'edu', 'study', 'academy', 'school',
    'university', 'college', 'institute', 'center', 'foundation',
    'ngo', 'charity', 'help', 'care', 'support', 'community',
    'city', 'town', 'village', 'place', 'area', 'region', 'country',
    'global', 'international', 'world', 'earth', 'planet', 'universe',
}

# ═════════════════════════════════════════════════════════════════════════════
#  PATTERNS USERNAME AVANCÉS
# ═════════════════════════════════════════════════════════════════════════════

RE_USERNAME_HUMAN = re.compile(
    r'^[a-zA-Z]{2,}(?:\d{1,4})?$|'                              # prenom123
    r'^[a-zA-Z]+[._-][a-zA-Z]+(?:\d{0,4})?$|'                    # prenom.nom
    r'^[a-zA-Z]{1}\d{4,8}$|'                                     # j12345678
    r'^[a-zA-Z]{2,}\d{2,4}[a-zA-Z]{0,4}$|'                       # john2024
    r'^[a-zA-Z]+\d{2}(?:[a-zA-Z]+)?$',                           # john22doe
    re.IGNORECASE
)

RE_USERNAME_GENERATED = re.compile(
    r'^[a-zA-Z0-9]{20,}$|'                                         # trop long
    r'^[0-9a-f]{12,}$|'                                            # hex-like
    r'^user\d{5,}$|'                                              # user00001234
    r'^test\d{5,}$|'                                              # test00001234
    r'^admin\d{5,}$|'                                             # admin00001234
    r'^guest\d{5,}$|'                                             # guest00001234
    r'^temp\d{5,}$|'                                              # temp00001234
    r'^[a-z]{1}[0-9]{8,}$|'                                        # a123456789
    r'^[0-9]{6,}$|'                                                # 123456789
    r'^[a-zA-Z0-9]{16}$',                                          # exactement 16, probable UUID tronqué
    re.IGNORECASE
)

# Patterns de mots de passe par culture
RE_PASSWORD_FR = re.compile(r'(?i)(?:france|paris|soleil|amour|bonjour|coucou|maman|papa|bebe|maison|voiture|travail|ecole)')
RE_PASSWORD_EN = re.compile(r'(?i)(?:love|password|welcome|hello|admin|master|shadow|dragon|monkey|football|baseball|soccer|sunshine)')
RE_PASSWORD_DE = re.compile(r'(?i)(?:hallo|danke|bitte|mutter|vater|haus|auto|arbeit|schule|berlin|munchen)')
RE_PASSWORD_RU = re.compile(r'(?i)(?:privet|spasibo|mama|papa|dom|mashina|rabota|shkola|moskva|peterburg)')
RE_PASSWORD_ES = re.compile(r'(?i)(?:hola|gracias|madre|padre|casa|coche|trabajo|escuela|madrid|barcelona)')

# Patterns temporels
RE_YEAR = re.compile(r'(?i)(?:19[5-9]\d|20[0-3]\d)')
RE_SEASON = re.compile(r'(?i)(?:summer|winter|spring|fall|autumn)')
RE_MONTH = re.compile(r'(?i)(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|january|february|march|april|june|july|august|september|october|november|december)')
RE_DAY = re.compile(r'(?i)(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|mon|tue|wed|thu|fri|sat|sun)')

# Canary tokens / données de test
CANARY_PATTERNS = [
    re.compile(r'(?i)test@test\.com'),
    re.compile(r'(?i)admin@example\.com'),
    re.compile(r'(?i)user@example\.com'),
    re.compile(r'(?i)foo@bar\.com'),
    re.compile(r'(?i)john\.doe@example\.com'),
    re.compile(r'(?i)xxx+@xxx+\.xxx'),
    re.compile(r'(?i)aaaa+@bbbb+\.cccc'),
    re.compile(r'(?i)email\d*@domain\.com'),
    re.compile(r'(?i)test\d*@test\d*\.com'),
]


# ═════════════════════════════════════════════════════════════════════════════
#  FONCTIONS UTILITAIRES STATISTIQUES
# ═════════════════════════════════════════════════════════════════════════════

def detect_hash_type(h: str) -> str:
    """Détection avancée du type de hash avec support étendu."""
    h = h.strip()
    if not h:
        return "empty"
    if RE_BCRYPT.match(h):       return "bcrypt"
    if RE_MD5CRYPT.match(h):     return "md5crypt"
    if RE_SHA256CRYPT.match(h):  return "sha256crypt"
    if RE_SHA512CRYPT.match(h):  return "sha512crypt"
    if RE_ARGON2.match(h):       return "argon2"
    if RE_PBKDF2.match(h):       return "pbkdf2"
    if RE_SCRYPT.match(h):       return "scrypt"
    if RE_SHA512.match(h):       return "sha512"
    if RE_SHA256.match(h):       return "sha256"
    if RE_SHA1.match(h):         return "sha1"
    if RE_MD5.match(h):          return "md5"
    if len(h) < 6:               return "plaintext_short"
    if len(h) <= 25:             return "plaintext"
    if len(h) == 32 and all(c in '0123456789abcdefABCDEF' for c in h):
        return "md5"  # Fallback
    if len(h) == 40 and all(c in '0123456789abcdefABCDEF' for c in h):
        return "sha1"  # Fallback
    if len(h) == 64 and all(c in '0123456789abcdefABCDEF' for c in h):
        return "sha256"  # Fallback
    return "unknown"


def lookup_hash(h: str, htype: str) -> Optional[str]:
    """Recherche dans les rainbow tables."""
    h = h.lower().strip()
    if htype == "md5":      return _KNOWN_MD5.get(h)
    if htype == "sha1":     return _KNOWN_SHA1.get(h)
    if htype == "sha256":   return _KNOWN_SHA256.get(h)
    if htype == "sha512":   return _KNOWN_SHA512.get(h)
    return None


def shannon_entropy(counter: Counter) -> float:
    """Entropie de Shannon normalisée [0..1]."""
    total = sum(counter.values())
    if total == 0 or len(counter) <= 1:
        return 0.0
    entropy = 0.0
    for count in counter.values():
        p = count / total
        if p > 0:
            entropy -= p * math.log2(p)
    max_entropy = math.log2(len(counter))
    return entropy / max_entropy if max_entropy > 0 else 0.0


def password_entropy(pwd: str) -> float:
    """Entropie par caractère d'un mot de passe (bits)."""
    if not pwd:
        return 0.0
    charset_size = 0
    if re.search(r'[a-z]', pwd):      charset_size += 26
    if re.search(r'[A-Z]', pwd):      charset_size += 26
    if re.search(r'\d', pwd):         charset_size += 10
    if re.search(r'[^a-zA-Z0-9]', pwd): charset_size += 32
    if charset_size == 0:
        charset_size = 1
    return len(pwd) * math.log2(charset_size)


def extract_domain(email: str) -> Optional[str]:
    """Extraction du domaine email."""
    email = email.strip().lower()
    if "@" in email:
        parts = email.split("@")
        if len(parts) == 2:
            return parts[1]
    return None


def extract_tld(domain: str) -> Optional[str]:
    """Extraction du TLD."""
    parts = domain.split(".")
    return parts[-1] if parts else None


def is_valid_tld(tld: str) -> bool:
    """Vérifie si le TLD est dans la liste des TLDs connus."""
    return tld.lower() in VALID_TLDS


def auto_detect_delimiter(sample: str) -> str:
    """Détection automatique du délimiteur."""
    delimiters = [",", ";", "\t", ":", "|"]
    counts = {d: sample.count(d) for d in delimiters}
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else ","


def kolmogorov_smirnov_uniformity_test(values: List[float]) -> Tuple[float, float]:
    """
    Test KS pour l'uniformité. Retourne (statistique D, p-value approximée).
    H0: les valeurs suivent une distribution uniforme.
    """
    n = len(values)
    if n < 10:
        return 0.0, 1.0
    sorted_vals = sorted(values)
    d_stat = 0.0
    for i, val in enumerate(sorted_vals, 1):
        d_stat = max(d_stat, abs(i/n - val), abs(val - (i-1)/n))
    # Approximation de la p-value (simplifiée)
    p_value = max(0.001, math.exp(-2 * n * d_stat ** 2))
    return d_stat, p_value


def chi_square_test(observed: List[int], expected: List[float]) -> Tuple[float, float]:
    """
    Test du Chi². Retourne (statistique, p-value approximée).
    """
    if len(observed) != len(expected) or sum(expected) == 0:
        return 0.0, 1.0
    chi2 = sum((o - e) ** 2 / e for o, e in zip(observed, expected) if e > 0)
    df = len(observed) - 1
    # Approximation simplifiée de la p-value
    if df > 0 and chi2 > 0:
        p_value = max(0.001, math.exp(-chi2 / (2 * df)))
    else:
        p_value = 1.0
    return chi2, p_value


def benford_law_test(digits: List[int]) -> Tuple[float, float]:
    """
    Test de conformité à la loi de Benford sur les premiers chiffres.
    Retourne (distance de chi², p-value approximée).
    """
    if not digits:
        return 0.0, 1.0
    observed = Counter(d for d in digits if 1 <= d <= 9)
    total = sum(observed.values())
    if total < 30:
        return 0.0, 1.0
    benford_expected = [total * math.log10(1 + 1/d) for d in range(1, 10)]
    observed_list = [observed.get(d, 0) for d in range(1, 10)]
    return chi_square_test(observed_list, benford_expected)


def zipf_fit(ranks: List[int], frequencies: List[int]) -> Tuple[float, float]:
    """
    Ajustement de la loi de Zipf. Retourne (exposant s, R² approximé).
    f(r) ≈ C / r^s
    """
    if len(ranks) < 5:
        return 0.0, 0.0
    log_ranks = [math.log(r) for r in ranks]
    log_freqs = [math.log(f) for f in frequencies if f > 0]
    if len(log_ranks) != len(log_freqs) or len(log_ranks) < 2:
        return 0.0, 0.0
    n = len(log_ranks)
    mean_x = sum(log_ranks) / n
    mean_y = sum(log_freqs) / n
    ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(log_ranks, log_freqs))
    ss_xx = sum((x - mean_x) ** 2 for x in log_ranks)
    if ss_xx == 0:
        return 0.0, 0.0
    slope = ss_xy / ss_xx
    # R² approximé
    ss_tot = sum((y - mean_y) ** 2 for y in log_freqs)
    ss_res = sum((y - (mean_y + slope * (x - mean_x))) ** 2 for x, y in zip(log_ranks, log_freqs))
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    return -slope, max(0, r2)


def jaccard_similarity(set1: set, set2: set) -> float:
    """Similarité de Jaccard entre deux ensembles."""
    if not set1 and not set2:
        return 1.0
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0.0


def levenshtein_distance(s1: str, s2: str) -> int:
    """Distance de Levenshtein (édition) entre deux chaînes."""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


def is_sequential(s: str) -> bool:
    """Détecte les séquences algorithmiques (123, abc, qwerty, etc.)."""
    if len(s) < 3:
        return False
    # Séquence numérique
    if s.isdigit():
        diffs = [int(s[i+1]) - int(s[i]) for i in range(len(s)-1)]
        return len(set(diffs)) == 1 and diffs[0] in [-1, 0, 1]
    # Séquence alphabétique
    if s.isalpha():
        diffs = [ord(s[i+1].lower()) - ord(s[i].lower()) for i in range(len(s)-1)]
        return len(set(diffs)) == 1 and diffs[0] in [-1, 1]
    # Clavier (qwerty)
    keyboard_rows = ['qwertyuiop', 'asdfghjkl', 'zxcvbnm']
    s_lower = s.lower()
    for row in keyboard_rows:
        if s_lower in row or s_lower in row[::-1]:
            return True
    return False


def detect_lcg_pattern(values: List[int]) -> bool:
    """Détecte les patterns de générateur congruentiel linéaire."""
    if len(values) < 10:
        return False
    # Test simple: différences constantes modulo
    diffs = [values[i+1] - values[i] for i in range(len(values)-1)]
    if len(set(diffs)) == 1:
        return True
    # Test modulo
    for mod in [10, 100, 1000, 10000]:
        mod_diffs = [(values[i+1] - values[i]) % mod for i in range(len(values)-1)]
        if len(set(mod_diffs)) <= 2:
            return True
    return False


# ═════════════════════════════════════════════════════════════════════════════
#  GÉNÉRATION DE GRAPHIQUES MATPLOTLIB
# ═════════════════════════════════════════════════════════════════════════════

def generate_charts(results: dict, output_dir: str = ".") -> Dict[str, str]:
    """
    Génère des graphiques matplotlib et retourne les données base64 encodées.
    """
    if not MATPLOTLIB_AVAILABLE:
        return {}

    charts = {}

    try:
        # Chart 1: Score Radar
        fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
        categories = [
            'Top-Pwd', 'Domains', 'Usernames', 'Duplicates', 'Hash Mix',
            'Pw Entropy', 'Zipf Fit', 'Benford', 'Temporal', 'Network'
        ]
        values = [
            results.get('score_top_passwords', 0),
            results.get('score_email_domains', 0),
            results.get('score_usernames', 0),
            results.get('score_duplicates', 0),
            results.get('score_hash_mix', 0),
            results.get('score_password_entropy', 50),
            results.get('score_zipf_fit', 50),
            results.get('score_benford', 50),
            results.get('score_temporal', 50),
            results.get('score_network', 50),
        ]
        values += values[:1]  # Fermer le polygone
        angles = [n / float(len(categories)) * 2 * math.pi for n in range(len(categories))]
        angles += angles[:1]

        ax.plot(angles, values, 'o-', linewidth=2, color='#00aaff')
        ax.fill(angles, values, alpha=0.25, color='#00aaff')
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories, fontsize=10)
        ax.set_ylim(0, 100)
        ax.set_title('Signal Radar', fontsize=14, fontweight='bold', pad=20, color='white')
        ax.tick_params(colors='white')
        ax.grid(color='#333333')
        fig.patch.set_facecolor('#0d1520')
        ax.set_facecolor('#0d1520')

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight', 
                    facecolor='#0d1520', edgecolor='none')
        buf.seek(0)
        charts['radar'] = base64.b64encode(buf.read()).decode()
        plt.close(fig)

        # Chart 2: Hash Type Distribution (Pie)
        fig, ax = plt.subplots(figsize=(8, 6))
        hash_dist = results.get('hash_type_distribution', {})
        if hash_dist:
            labels = list(hash_dist.keys())[:8]
            sizes = [hash_dist[k] for k in labels]
            colors = plt.cm.tab10(range(len(labels)))
            wedges, texts, autotexts = ax.pie(sizes, labels=labels, autopct='%1.1f%%',
                                               colors=colors, startangle=90,
                                               textprops={'color': 'white', 'fontsize': 10})
            ax.set_title('Hash Type Distribution', fontsize=14, fontweight='bold', color='white')
        fig.patch.set_facecolor('#0d1520')
        ax.set_facecolor('#0d1520')

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight',
                    facecolor='#0d1520', edgecolor='none')
        buf.seek(0)
        charts['hash_pie'] = base64.b64encode(buf.read()).decode()
        plt.close(fig)

        # Chart 3: Top Domains (Horizontal Bar)
        fig, ax = plt.subplots(figsize=(10, 6))
        top_domains = results.get('top_domains', [])[:15]
        if top_domains:
            domains = [d[0] for d in top_domains]
            counts = [d[1] for d in top_domains]
            colors = ['#00ff88' if d[0] in COMMON_DOMAINS else '#00aaff' for d in top_domains]
            bars = ax.barh(range(len(domains)), counts, color=colors)
            ax.set_yticks(range(len(domains)))
            ax.set_yticklabels(domains, fontsize=9, color='white')
            ax.invert_yaxis()
            ax.set_xlabel('Count', color='white', fontsize=11)
            ax.set_title('Top Email Domains', fontsize=14, fontweight='bold', color='white')
            ax.tick_params(colors='white')
            ax.spines['bottom'].set_color('#333333')
            ax.spines['left'].set_color('#333333')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
        fig.patch.set_facecolor('#0d1520')
        ax.set_facecolor('#0d1520')

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight',
                    facecolor='#0d1520', edgecolor='none')
        buf.seek(0)
        charts['domains_bar'] = base64.b64encode(buf.read()).decode()
        plt.close(fig)

        # Chart 4: Password Length Distribution
        fig, ax = plt.subplots(figsize=(10, 5))
        pwd_lengths = results.get('password_length_distribution', {})
        if pwd_lengths:
            lengths = sorted(pwd_lengths.keys())
            counts = [pwd_lengths[l] for l in lengths]
            ax.bar(lengths, counts, color='#ff8800', alpha=0.8, edgecolor='#ff6600')
            ax.set_xlabel('Password Length', color='white', fontsize=11)
            ax.set_ylabel('Count', color='white', fontsize=11)
            ax.set_title('Password Length Distribution', fontsize=14, fontweight='bold', color='white')
            ax.tick_params(colors='white')
            ax.spines['bottom'].set_color('#333333')
            ax.spines['left'].set_color('#333333')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
        fig.patch.set_facecolor('#0d1520')
        ax.set_facecolor('#0d1520')

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight',
                    facecolor='#0d1520', edgecolor='none')
        buf.seek(0)
        charts['pwd_length'] = base64.b64encode(buf.read()).decode()
        plt.close(fig)

        # Chart 5: Score Gauge
        fig, ax = plt.subplots(figsize=(8, 4))
        score = results.get('global_score', 0)
        verdict = results.get('verdict', 'UNKNOWN')
        color = results.get('verdict_color', '#00aaff')

        # Arc gauge
        theta = [math.radians(180 - i) for i in range(0, 181, 2)]
        r = [1.0] * len(theta)
        ax.plot(theta, r, color='#333333', linewidth=20, solid_capstyle='butt')

        score_theta = math.radians(180 - score * 1.8)
        ax.plot([math.radians(180), score_theta], [0.7, 0.7], color=color, linewidth=6)
        ax.scatter([score_theta], [0.7], s=200, c=color, zorder=5)

        ax.set_ylim(0, 1.2)
        ax.set_xlim(math.radians(180), 0)
        ax.set_title(f'Global Score: {score}/100 — {verdict}', 
                     fontsize=14, fontweight='bold', color='white', pad=20)
        ax.set_xticks([math.radians(180), math.radians(135), math.radians(90), 
                       math.radians(45), 0])
        ax.set_xticklabels(['0', '25', '50', '75', '100'], color='white', fontsize=10)
        ax.set_yticks([])
        ax.spines['polar'].set_visible(False)
        fig.patch.set_facecolor('#0d1520')
        ax.set_facecolor('#0d1520')

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight',
                    facecolor='#0d1520', edgecolor='none')
        buf.seek(0)
        charts['gauge'] = base64.b64encode(buf.read()).decode()
        plt.close(fig)

    except Exception as e:
        print(f"[!] Erreur génération graphiques: {e}", file=sys.stderr)

    return charts


# ═════════════════════════════════════════════════════════════════════════════
#  ANALYSEUR PRINCIPAL — OMEGA EDITION
# ═════════════════════════════════════════════════════════════════════════════

class LeakAnalyzer:
    """
    Analyseur multi-signaux pour l'authenticité des leaks.
    Implémente 15+ signaux statistiques indépendants.
    """

    def __init__(self, filepath: str, username_col=0, email_col=1,
                 password_col=2, sample_size=None, verbose=False, no_charts=False):
        self.filepath = filepath
        self.ucol = username_col
        self.ecol = email_col
        self.pcol = password_col
        self.sample_size = sample_size
        self.verbose = verbose
        self.no_charts = no_charts

        # ── Accumulateurs principaux ──
        self.total_rows = 0
        self.valid_rows = 0
        self.hash_types = Counter()
        self.cracked_hashes = []           # (hash, plaintext)
        self.domain_counter = Counter()
        self.username_human = 0
        self.username_generated = 0
        self.username_unknown = 0
        self.email_seen = Counter()
        self.username_seen = Counter()
        self.password_seen = Counter()
        self.invalid_emails = 0
        self.plaintext_passwords = []

        # ── Nouveaux accumulateurs ──
        self.password_lengths = Counter()
        self.password_entropies = []
        self.password_culture_fr = 0
        self.password_culture_en = 0
        self.password_culture_de = 0
        self.password_culture_ru = 0
        self.password_culture_es = 0
        self.password_years = Counter()
        self.password_seasons = Counter()
        self.password_months = Counter()
        self.password_days = Counter()
        self.password_sequential = 0
        self.password_common_patterns = 0

        self.username_lengths = Counter()
        self.username_first_digits = []
        self.username_year_patterns = 0
        self.username_sequential = 0

        self.email_tlds = Counter()
        self.email_invalid_tlds = 0
        self.email_canary_count = 0
        self.email_username_correlation = []  # Jaccard entre username et local-part

        self.canary_count = 0
        self.empty_passwords = 0
        self.duplicate_passwords = 0
        self.unique_passwords = 0

        # ── Analyse de réseau ──
        self.email_to_passwords = defaultdict(set)
        self.email_to_usernames = defaultdict(set)
        self.username_to_emails = defaultdict(set)
        self.password_to_emails = defaultdict(set)

        # ── Distribution de fréquence mots de passe (pour Zipf) ──
        self.pwd_freq_ranks = []
        self.pwd_freq_values = []

    def log(self, msg):
        if self.verbose:
            print(f"  [*] {msg}", file=sys.stderr)

    def parse(self) -> None:
        """Parse le fichier et accumule toutes les statistiques."""
        path = Path(self.filepath)
        if not path.exists():
            raise FileNotFoundError(f"Fichier introuvable : {self.filepath}")

        # Détection délimiteur
        with open(self.filepath, "r", encoding="utf-8", errors="replace") as f:
            sample = f.readline()
        delim = auto_detect_delimiter(sample)
        self.log(f"Délimiteur détecté : {repr(delim)}")

        with open(self.filepath, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f, delimiter=delim)
            for i, row in enumerate(reader):
                if self.sample_size and i >= self.sample_size:
                    break
                self.total_rows += 1
                self._process_row(row)

        self.log(f"Total lignes lues : {self.total_rows}")
        self.log(f"Lignes valides    : {self.valid_rows}")

        # Post-processing pour l'analyse Zipf
        self._compute_zipf_data()

    def _process_row(self, row: list) -> None:
        """Traite une ligne et met à jour tous les accumulateurs."""
        max_col = max(self.ucol, self.ecol, self.pcol)
        if len(row) <= max_col:
            return

        username = row[self.ucol].strip()
        email = row[self.ecol].strip()
        password = row[self.pcol].strip()

        if not username and not email:
            return
        self.valid_rows += 1

        # ── USERNAME ANALYSIS ──
        if username:
            self.username_seen[username] += 1
            self.username_lengths[len(username)] += 1

            # Classification human vs generated
            if RE_USERNAME_GENERATED.match(username):
                self.username_generated += 1
            elif RE_USERNAME_HUMAN.match(username):
                self.username_human += 1
            else:
                self.username_unknown += 1

            # Digits pour Benford
            digits = re.findall(r'\d', username)
            if digits:
                self.username_first_digits.append(int(digits[0]))

            # Patterns temporels dans username
            if RE_YEAR.search(username):
                self.username_year_patterns += 1
            if is_sequential(username):
                self.username_sequential += 1

        # ── EMAIL ANALYSIS ──
        local_part = ""
        if email:
            if RE_EMAIL.match(email):
                self.email_seen[email] += 1
                domain = extract_domain(email)
                if domain:
                    self.domain_counter[domain] += 1
                    tld = extract_tld(domain)
                    if tld:
                        self.email_tlds[tld] += 1
                        if not is_valid_tld(tld):
                            self.email_invalid_tlds += 1

                # Extraction local-part pour corrélation
                local_part = email.split('@')[0]

                # Détection canary
                for pattern in CANARY_PATTERNS:
                    if pattern.search(email):
                        self.email_canary_count += 1
                        self.canary_count += 1
                        break
            else:
                self.invalid_emails += 1

        # ── CORRÉLATION USERNAME ↔ EMAIL ──
        if username and local_part:
            # Similarité Jaccard entre username et local-part
            u_set = set(username.lower())
            l_set = set(local_part.lower())
            sim = jaccard_similarity(u_set, l_set)
            self.email_username_correlation.append(sim)

            # Graphe
            self.email_to_usernames[email].add(username)
            self.username_to_emails[username].add(email)

        # ── PASSWORD ANALYSIS ──
        if password:
            htype = detect_hash_type(password)
            self.hash_types[htype] += 1
            self.password_seen[password] += 1

            if htype in ("plaintext", "plaintext_short"):
                self.plaintext_passwords.append(password)
                self.password_lengths[len(password)] += 1
                self.password_entropies.append(password_entropy(password))

                # Culture linguistique
                if RE_PASSWORD_FR.search(password): self.password_culture_fr += 1
                if RE_PASSWORD_EN.search(password): self.password_culture_en += 1
                if RE_PASSWORD_DE.search(password): self.password_culture_de += 1
                if RE_PASSWORD_RU.search(password): self.password_culture_ru += 1
                if RE_PASSWORD_ES.search(password): self.password_culture_es += 1

                # Patterns temporels
                years = RE_YEAR.findall(password)
                for y in years:
                    self.password_years[y] += 1
                if RE_SEASON.search(password):
                    self.password_seasons[password] += 1
                if RE_MONTH.search(password):
                    self.password_months[password] += 1
                if RE_DAY.search(password):
                    self.password_days[password] += 1

                # Séquentialité
                if is_sequential(password):
                    self.password_sequential += 1
            else:
                self.password_lengths[len(password)] += 1

            # Lookup rainbow tables
            plaintext = lookup_hash(password, htype)
            if plaintext:
                self.cracked_hashes.append((password, plaintext))

            # Graphe
            if email:
                self.email_to_passwords[email].add(password)
                self.password_to_emails[password].add(email)
        else:
            self.empty_passwords += 1

    def _compute_zipf_data(self):
        """Calcule les données pour l'analyse Zipf sur les fréquences de mots de passe."""
        freq_counter = Counter(self.password_seen.values())
        # On prend les fréquences les plus communes
        sorted_freq = sorted(freq_counter.items(), key=lambda x: -x[1])
        self.pwd_freq_ranks = list(range(1, min(len(sorted_freq) + 1, 100)))
        self.pwd_freq_values = [sorted_freq[i][1] for i in range(min(len(sorted_freq), 100))]

    def compute_scores(self) -> dict:
        """
        Calcule tous les signaux et le score global pondéré.
        15+ signaux indépendants avec tests statistiques.
        """
        results = {}
        total = self.valid_rows or 1
        hash_total = sum(self.hash_types.values()) or 1
        plaintext_total = len(self.plaintext_passwords) or 1

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 1 : Top-passwords crackés (rainbow tables) — poids 15%
        # ═════════════════════════════════════════════════════════════════════
        crackable_hashes = (
            self.hash_types.get("md5", 0) +
            self.hash_types.get("sha256", 0) +
            self.hash_types.get("sha1", 0) +
            self.hash_types.get("sha512", 0)
        )
        cracked_pct = (len(self.cracked_hashes) / max(crackable_hashes, 1)) * 100

        if 0.5 <= cracked_pct <= 12:
            s1 = 85 + min(15, cracked_pct * 2)
        elif cracked_pct == 0:
            s1 = 30
        elif cracked_pct > 12:
            s1 = max(20, 80 - (cracked_pct - 12) * 3)
        else:
            s1 = 50
        results["top_password_pct"] = round(cracked_pct, 2)
        results["score_top_passwords"] = round(s1, 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 2 : Distribution domaines email — poids 12%
        # ═════════════════════════════════════════════════════════════════════
        domain_entropy = shannon_entropy(self.domain_counter)
        pct_common = sum(
            v for k, v in self.domain_counter.items() if k in COMMON_DOMAINS
        ) / max(sum(self.domain_counter.values()), 1) * 100

        if 50 <= pct_common <= 92:
            s2 = 70 + (pct_common - 50) * 0.5
        elif pct_common > 92:
            s2 = 60
        else:
            s2 = max(10, pct_common * 0.8)
        results["domain_entropy"] = round(domain_entropy, 4)
        results["pct_common_domains"] = round(pct_common, 2)
        results["score_email_domains"] = round(s2, 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 3 : Cohérence usernames — poids 10%
        # ═════════════════════════════════════════════════════════════════════
        username_total = self.username_human + self.username_generated + self.username_unknown or 1
        pct_human = self.username_human / username_total * 100
        pct_generated = self.username_generated / username_total * 100

        if pct_human >= 60:
            s3 = 70 + pct_human * 0.3
        elif pct_generated > 40:
            s3 = max(10, 50 - pct_generated)
        else:
            s3 = 50
        results["pct_human_usernames"] = round(pct_human, 2)
        results["pct_generated_usernames"] = round(pct_generated, 2)
        results["score_usernames"] = round(min(s3, 100), 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 4 : Doublons réalistes — poids 8%
        # ═════════════════════════════════════════════════════════════════════
        email_dupes = sum(1 for c in self.email_seen.values() if c > 1)
        dupe_rate = email_dupes / max(len(self.email_seen), 1) * 100

        if 1 <= dupe_rate <= 20:
            s4 = 75 + dupe_rate * 1.2
        elif dupe_rate == 0:
            s4 = 35
        elif dupe_rate > 30:
            s4 = max(20, 80 - dupe_rate)
        else:
            s4 = 60
        results["email_dupe_rate"] = round(dupe_rate, 2)
        results["score_duplicates"] = round(min(s4, 100), 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 5 : Mix de types de hash — poids 8%
        # ═════════════════════════════════════════════════════════════════════
        n_types = len([k for k, v in self.hash_types.items() if v > 0 and k != "unknown"])
        pct_unknown = self.hash_types.get("unknown", 0) / hash_total * 100
        pct_bcrypt = self.hash_types.get("bcrypt", 0) / hash_total * 100
        pct_plaintext = (
            self.hash_types.get("plaintext", 0) +
            self.hash_types.get("plaintext_short", 0)
        ) / hash_total * 100
        pct_modern = (
            self.hash_types.get("bcrypt", 0) +
            self.hash_types.get("argon2", 0) +
            self.hash_types.get("scrypt", 0) +
            self.hash_types.get("pbkdf2", 0)
        ) / hash_total * 100

        if pct_unknown > 60:
            s5 = 20
        elif pct_plaintext > 50:
            s5 = 65
        elif pct_bcrypt > 70:
            s5 = 80
        elif pct_modern > 80:
            s5 = 85  # Très moderne = crédible pour un leak récent
        else:
            s5 = 75
        results["hash_type_distribution"] = dict(self.hash_types.most_common())
        results["pct_unknown_hashes"] = round(pct_unknown, 2)
        results["pct_plaintext"] = round(pct_plaintext, 2)
        results["pct_modern_hashes"] = round(pct_modern, 2)
        results["score_hash_mix"] = round(s5, 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 6 : Entropie des mots de passe — poids 8%
        # ═════════════════════════════════════════════════════════════════════
        if self.password_entropies:
            avg_entropy = sum(self.password_entropies) / len(self.password_entropies)
            median_entropy = sorted(self.password_entropies)[len(self.password_entropies)//2]
            # Vrais leaks: entropie moyenne 25-45 bits
            if 20 <= avg_entropy <= 50:
                s6 = 70 + (avg_entropy - 20) * 0.6
            elif avg_entropy < 15:
                s6 = 40  # Trop faible = suspect (trop uniforme)
            elif avg_entropy > 60:
                s6 = 50  # Trop élevé = généré aléatoirement
            else:
                s6 = 60
        else:
            avg_entropy = 0
            median_entropy = 0
            s6 = 50
        results["avg_password_entropy"] = round(avg_entropy, 2)
        results["median_password_entropy"] = round(median_entropy, 2)
        results["score_password_entropy"] = round(min(s6, 100), 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 7 : Ajustement Zipf (distribution de fréquence) — poids 7%
        # ═════════════════════════════════════════════════════════════════════
        if len(self.pwd_freq_ranks) >= 5:
            zipf_s, zipf_r2 = zipf_fit(self.pwd_freq_ranks, self.pwd_freq_values)
            # Vrais leaks: s ≈ 1.0-2.5, R² élevé
            if 0.8 <= zipf_s <= 3.0 and zipf_r2 > 0.7:
                s7 = 80 + zipf_r2 * 20
            elif zipf_s < 0.5 or zipf_s > 5.0:
                s7 = 30  # Distribution anormale
            else:
                s7 = 50 + zipf_r2 * 30
        else:
            zipf_s, zipf_r2 = 0.0, 0.0
            s7 = 50
        results["zipf_exponent"] = round(zipf_s, 3)
        results["zipf_r2"] = round(zipf_r2, 3)
        results["score_zipf_fit"] = round(min(s7, 100), 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 8 : Loi de Benford (digits dans usernames) — poids 5%
        # ═════════════════════════════════════════════════════════════════════
        if len(self.username_first_digits) >= 30:
            benford_chi2, benford_p = benford_law_test(self.username_first_digits)
            # p-value élevée = conforme à Benford = naturel
            if benford_p > 0.05:
                s8 = 75 + benford_p * 25
            elif benford_p > 0.01:
                s8 = 50 + benford_p * 2500
            else:
                s8 = 25
        else:
            benford_chi2, benford_p = 0.0, 1.0
            s8 = 50
        results["benford_chi2"] = round(benford_chi2, 2)
        results["benford_pvalue"] = round(benford_p, 4)
        results["score_benford"] = round(min(s8, 100), 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 9 : Patterns temporels — poids 5%
        # ═════════════════════════════════════════════════════════════════════
        total_pwd_patterns = (
            len(self.password_years) + len(self.password_seasons) +
            len(self.password_months) + len(self.password_days)
        )
        pct_temporal = (total_pwd_patterns / max(plaintext_total, 1)) * 100
        pct_year_username = (self.username_year_patterns / max(total, 1)) * 100

        # Vrais leaks: 5-25% de patterns temporels
        if 3 <= pct_temporal <= 30:
            s9 = 70 + pct_temporal * 0.8
        elif pct_temporal == 0 and pct_year_username == 0:
            s9 = 35  # Aucun pattern temporel = suspect
        elif pct_temporal > 40:
            s9 = 60  # Trop de patterns = peut-être généré
        else:
            s9 = 55
        results["pct_temporal_passwords"] = round(pct_temporal, 2)
        results["pct_year_usernames"] = round(pct_year_username, 2)
        results["score_temporal"] = round(min(s9, 100), 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 10 : Analyse de réseau (graphe) — poids 7%
        # ═════════════════════════════════════════════════════════════════════
        # Métriques de graphe
        avg_passwords_per_email = sum(len(v) for v in self.email_to_passwords.values()) / max(len(self.email_to_passwords), 1)
        avg_usernames_per_email = sum(len(v) for v in self.email_to_usernames.values()) / max(len(self.email_to_usernames), 1)

        # Vrais leaks: 1-3 passwords par email, 1-2 usernames par email
        network_score = 0
        if 1 <= avg_passwords_per_email <= 3:
            network_score += 40
        elif avg_passwords_per_email > 5:
            network_score += 20
        else:
            network_score += 30

        if 1 <= avg_usernames_per_email <= 2:
            network_score += 35
        elif avg_usernames_per_email > 3:
            network_score += 15
        else:
            network_score += 25

        # Corrélation username-email
        if self.email_username_correlation:
            avg_corr = sum(self.email_username_correlation) / len(self.email_username_correlation)
            if 0.3 <= avg_corr <= 0.8:
                network_score += 25
            else:
                network_score += 15
        else:
            network_score += 20

        s10 = min(network_score, 100)
        results["avg_passwords_per_email"] = round(avg_passwords_per_email, 2)
        results["avg_usernames_per_email"] = round(avg_usernames_per_email, 2)
        results["avg_username_email_corr"] = round(
            sum(self.email_username_correlation) / max(len(self.email_username_correlation), 1), 3
        )
        results["score_network"] = round(s10, 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 11 : Validité des TLDs — poids 3%
        # ═════════════════════════════════════════════════════════════════════
        total_tlds = sum(self.email_tlds.values())
        if total_tlds > 0:
            pct_invalid_tld = (self.email_invalid_tlds / total_tlds) * 100
            if pct_invalid_tld < 5:
                s11 = 90
            elif pct_invalid_tld < 15:
                s11 = 70
            elif pct_invalid_tld < 30:
                s11 = 40
            else:
                s11 = 15
        else:
            pct_invalid_tld = 0
            s11 = 50
        results["pct_invalid_tlds"] = round(pct_invalid_tld, 2)
        results["score_tld_validity"] = round(s11, 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 12 : Détection canary tokens — poids 5%
        # ═════════════════════════════════════════════════════════════════════
        pct_canary = (self.canary_count / max(total, 1)) * 100
        if pct_canary == 0:
            s12 = 90
        elif pct_canary < 0.1:
            s12 = 70
        elif pct_canary < 1:
            s12 = 40
        else:
            s12 = 10  # Beaucoup de canaries = probablement fake/test
        results["canary_count"] = self.canary_count
        results["pct_canary"] = round(pct_canary, 4)
        results["score_canary"] = round(s12, 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 13 : Culture linguistique des passwords — poids 4%
        # ═════════════════════════════════════════════════════════════════════
        culture_total = (
            self.password_culture_fr + self.password_culture_en +
            self.password_culture_de + self.password_culture_ru +
            self.password_culture_es
        )
        if culture_total > 0 and plaintext_total > 0:
            pct_culture = (culture_total / plaintext_total) * 100
            # Vrais leaks: 10-60% de passwords culturels
            if 5 <= pct_culture <= 70:
                s13 = 65 + pct_culture * 0.4
            elif pct_culture == 0:
                s13 = 30
            else:
                s13 = 50
        else:
            pct_culture = 0
            s13 = 50
        results["pct_culture_passwords"] = round(pct_culture, 2)
        results["culture_breakdown"] = {
            "fr": self.password_culture_fr,
            "en": self.password_culture_en,
            "de": self.password_culture_de,
            "ru": self.password_culture_ru,
            "es": self.password_culture_es,
        }
        results["score_culture"] = round(min(s13, 100), 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 14 : Séquentialité des passwords — poids 3%
        # ═════════════════════════════════════════════════════════════════════
        pct_sequential = (self.password_sequential / max(plaintext_total, 1)) * 100
        pct_sequential_user = (self.username_sequential / max(total, 1)) * 100
        # Vrais leaks: 2-15% de séquentiels (humains aiment les patterns)
        if 1 <= pct_sequential <= 15:
            s14 = 75
        elif pct_sequential == 0:
            s14 = 40  # Trop aléatoire = suspect
        elif pct_sequential > 25:
            s14 = 30  # Trop séquentiel = généré basique
        else:
            s14 = 55
        results["pct_sequential_passwords"] = round(pct_sequential, 2)
        results["pct_sequential_usernames"] = round(pct_sequential_user, 2)
        results["score_sequentiality"] = round(s14, 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SIGNAL 15 : Distribution des longueurs de passwords — poids 3%
        # ═════════════════════════════════════════════════════════════════════
        if self.password_lengths:
            lengths = list(self.password_lengths.keys())
            counts = list(self.password_lengths.values())
            avg_len = sum(l * c for l, c in self.password_lengths.items()) / sum(counts)
            # Vrais leaks: moyenne 8-12 caractères
            if 7 <= avg_len <= 14:
                s15 = 80
            elif avg_len < 5:
                s15 = 30
            elif avg_len > 20:
                s15 = 40  # Trop long = généré
            else:
                s15 = 60
        else:
            avg_len = 0
            s15 = 50
        results["avg_password_length"] = round(avg_len, 2)
        results["password_length_distribution"] = dict(self.password_lengths)
        results["score_length_distribution"] = round(s15, 1)

        # ═════════════════════════════════════════════════════════════════════
        #  SCORE GLOBAL PONDÉRÉ
        # ═════════════════════════════════════════════════════════════════════
        weights = {
            "score_top_passwords":    0.15,
            "score_email_domains":    0.12,
            "score_usernames":        0.10,
            "score_duplicates":       0.08,
            "score_hash_mix":         0.08,
            "score_password_entropy": 0.08,
            "score_zipf_fit":         0.07,
            "score_network":          0.07,
            "score_temporal":         0.05,
            "score_benford":          0.05,
            "score_canary":           0.05,
            "score_culture":          0.04,
            "score_tld_validity":     0.03,
            "score_sequentiality":    0.03,
            "score_length_distribution": 0.03,
        }

        global_score = sum(results.get(k, 0) * w for k, w in weights.items())
        results["global_score"] = round(global_score, 1)

        # Vérification que les poids somment à 1.0
        results["weights_sum"] = round(sum(weights.values()), 3)

        # Verdict avec seuils affinés
        if global_score >= 75:
            results["verdict"] = "AUTHENTIC"
            results["verdict_color"] = "#00ff88"
            results["confidence"] = "HIGH"
        elif global_score >= 55:
            results["verdict"] = "PROBABLE"
            results["verdict_color"] = "#ffcc00"
            results["confidence"] = "MEDIUM"
        elif global_score >= 35:
            results["verdict"] = "SUSPICIOUS"
            results["verdict_color"] = "#ff8800"
            results["confidence"] = "LOW"
        else:
            results["verdict"] = "FAKE"
            results["verdict_color"] = "#ff3333"
            results["confidence"] = "HIGH"

        # ── Méta-données ──
        results["total_rows"] = self.total_rows
        results["valid_rows"] = self.valid_rows
        results["unique_emails"] = len(self.email_seen)
        results["unique_usernames"] = len(self.username_seen)
        results["unique_passwords"] = len(self.password_seen)
        results["cracked_count"] = len(self.cracked_hashes)
        results["empty_passwords"] = self.empty_passwords
        results["invalid_emails"] = self.invalid_emails
        results["top_domains"] = self.domain_counter.most_common(15)
        results["top_tlds"] = self.email_tlds.most_common(10)
        results["sample_cracked"] = self.cracked_hashes[:20]
        results["password_entropy_stats"] = {
            "min": round(min(self.password_entropies), 2) if self.password_entropies else 0,
            "max": round(max(self.password_entropies), 2) if self.password_entropies else 0,
            "avg": round(sum(self.password_entropies) / len(self.password_entropies), 2) if self.password_entropies else 0,
            "median": round(sorted(self.password_entropies)[len(self.password_entropies)//2], 2) if self.password_entropies else 0,
        }
        results["username_length_stats"] = {
            "min": min(self.username_lengths.keys()) if self.username_lengths else 0,
            "max": max(self.username_lengths.keys()) if self.username_lengths else 0,
            "avg": round(sum(l * c for l, c in self.username_lengths.items()) / max(sum(self.username_lengths.values()), 1), 2),
        }

        # Signaux faibles (alertes)
        weak_signals = []
        if results["score_top_passwords"] < 40:
            weak_signals.append("Aucun hash reconnu dans les tables — possible génération aléatoire")
        if results["score_email_domains"] < 30:
            weak_signals.append("Distribution anormale des domaines email")
        if results["score_usernames"] < 30:
            weak_signals.append("Majorité d'usernames générés algorithmiquement")
        if results["score_canary"] < 30:
            weak_signals.append("Présence de canary tokens ou données de test")
        if results["score_benford"] < 30:
            weak_signals.append("Distribution des chiffres non conforme à la loi de Benford")
        if results["score_zipf_fit"] < 30:
            weak_signals.append("Distribution de fréquence anormale (non-Zipfienne)")
        results["weak_signals"] = weak_signals

        return results


# ═════════════════════════════════════════════════════════════════════════════
#  GÉNÉRATION DU RAPPORT HTML ULTRA-DÉTAILLÉ
# ═════════════════════════════════════════════════════════════════════════════

def generate_html_report(results: dict, filepath: str, output: str, charts: Dict[str, str] = None) -> None:
    """Génère un rapport HTML interactif avec graphiques et analyses détaillées."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    score = results["global_score"]
    verdict = results["verdict"]
    vcolor = results["verdict_color"]

    charts = charts or {}

    def score_bar(value, color="#00aaff"):
        return f"""
        <div class="score-bar-container">
            <div class="score-bar" style="width:{value}%; background:{color};"></div>
            <span class="score-label">{value}/100</span>
        </div>"""

    def score_color(v):
        if v >= 75: return "#00ff88"
        if v >= 55: return "#ffcc00"
        if v >= 35: return "#ff8800"
        return "#ff3333"

    def signal_card(name, score_val, detail, weight_pct, chart_id=None):
        color = score_color(score_val)
        chart_html = f'<img src="data:image/png;base64,{charts.get(chart_id, "")}" class="signal-chart"/>' if chart_id and chart_id in charts else ''
        return f"""
        <div class="signal-card">
            <div class="signal-header">
                <span class="signal-title">{name}</span>
                <span class="signal-score" style="color:{color}">{score_val}</span>
                <span class="signal-weight">{weight_pct}%</span>
            </div>
            {score_bar(score_val, color)}
            <div class="signal-detail">{detail}</div>
            {chart_html}
        </div>"""

    # Distribution hash types
    hash_dist = results.get("hash_type_distribution", {})
    hash_rows = ""
    total_hashes = sum(hash_dist.values()) or 1
    for htype, count in sorted(hash_dist.items(), key=lambda x: -x[1]):
        pct = count / total_hashes * 100
        hash_rows += f"""
        <tr>
            <td><span class="badge">{html.escape(htype)}</span></td>
            <td>{count:,}</td>
            <td>
                <div class="mini-bar">
                    <div class="mini-fill" style="width:{pct:.1f}%"></div>
                    <span>{pct:.1f}%</span>
                </div>
            </td>
        </tr>"""

    # Top domaines
    domain_rows = ""
    for domain, count in results.get("top_domains", []):
        marker = "★" if domain in COMMON_DOMAINS else "·"
        pct = count / max(sum(d[1] for d in results.get("top_domains", [])), 1) * 100
        domain_rows += f"""
        <tr>
            <td>{marker} {html.escape(domain)}</td>
            <td>{count:,}</td>
            <td><div class="mini-bar"><div class="mini-fill" style="width:{pct:.1f}%"></div></div></td>
        </tr>"""

    # TLDs
    tld_rows = ""
    for tld, count in results.get("top_tlds", []):
        valid_marker = "✓" if is_valid_tld(tld) else "✗"
        tld_rows += f"""
        <tr>
            <td>{valid_marker} .{html.escape(tld)}</td>
            <td>{count:,}</td>
        </tr>"""

    # Exemples crackés
    cracked_rows = ""
    for h, p in results.get("sample_cracked", [])[:15]:
        cracked_rows += f"""
        <tr>
            <td class="mono hash-cell">{html.escape(h[:24])}…</td>
            <td class="mono crack-result">{html.escape(p)}</td>
        </tr>"""
    if not cracked_rows:
        cracked_rows = '<tr><td colspan="2" class="dim">Aucun hash cracké</td></tr>'

    # Alertes / signaux faibles
    alerts_html = ""
    for alert in results.get("weak_signals", []):
        alerts_html += f'<div class="alert-item">⚠ {html.escape(alert)}</div>'
    if not alerts_html:
        alerts_html = '<div class="alert-ok">✓ Aucun signal faible détecté</div>'

    # Culture breakdown
    culture = results.get("culture_breakdown", {})
    culture_html = ""
    for lang, count in culture.items():
        culture_html += f'<span class="culture-badge">{lang.upper()}: {count}</span>'

    # Entropy stats
    ent_stats = results.get("password_entropy_stats", {})

    # Charts HTML
    radar_html = f'<img src="data:image/png;base64,{charts.get("radar", "")}" class="main-chart"/>' if "radar" in charts else ""
    gauge_html = f'<img src="data:image/png;base64,{charts.get("gauge", "")}" class="main-chart"/>' if "gauge" in charts else ""
    hash_pie_html = f'<img src="data:image/png;base64,{charts.get("hash_pie", "")}" class="main-chart"/>' if "hash_pie" in charts else ""
    domains_bar_html = f'<img src="data:image/png;base64,{charts.get("domains_bar", "")}" class="main-chart"/>' if "domains_bar" in charts else ""
    pwd_len_html = f'<img src="data:image/png;base64,{charts.get("pwd_length", "")}" class="main-chart"/>' if "pwd_length" in charts else ""

    htm = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ω Leak Analyzer — {html.escape(Path(filepath).name)}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Exo+2:wght@300;400;600;800&display=swap');

  :root {{
    --bg:       #05080c;
    --panel:    #0a1018;
    --panel2:   #0d1520;
    --border:   #1a2a3a;
    --border2:  #223344;
    --accent:   #00aaff;
    --accent2:  #0088cc;
    --dim:      #3a4a5a;
    --text:     #b8c8d8;
    --text-bright: #e0ecf8;
    --mono:     'Share Tech Mono', monospace;
    --sans:     'Exo 2', sans-serif;
    --green:    #00ff88;
    --yellow:   #ffcc00;
    --orange:   #ff8800;
    --red:      #ff3333;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    font-size: 13px;
    line-height: 1.6;
    padding: 20px;
    min-height: 100vh;
  }}

  /* Scanline + grain effect */
  body::before {{
    content: '';
    position: fixed; top: 0; left: 0; width: 100%; height: 100%;
    background: repeating-linear-gradient(
      to bottom,
      transparent,
      transparent 2px,
      rgba(0,0,0,0.06) 2px,
      rgba(0,0,0,0.06) 4px
    );
    pointer-events: none;
    z-index: 9999;
  }}

  header {{
    border-bottom: 1px solid var(--border);
    padding-bottom: 16px;
    margin-bottom: 24px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 12px;
  }}

  .logo {{ 
    font-family: var(--mono); 
    color: var(--accent); 
    font-size: 10px; 
    letter-spacing: 3px; 
    text-transform: uppercase;
  }}
  h1 {{ font-weight: 800; font-size: 20px; color: var(--text-bright); letter-spacing: 1px; }}
  h1 span {{ color: var(--accent); }}
  .meta {{ font-family: var(--mono); font-size: 10px; color: var(--dim); text-align: right; }}

  .verdict-banner {{
    background: var(--panel);
    border: 2px solid {vcolor};
    border-radius: 8px;
    padding: 24px 32px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 40px;
    box-shadow: 0 0 40px {vcolor}18, inset 0 0 60px {vcolor}08;
    position: relative;
    overflow: hidden;
  }}
  .verdict-banner::before {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, transparent, {vcolor}, transparent);
  }}

  .verdict-score {{
    font-size: 56px;
    font-weight: 800;
    color: {vcolor};
    line-height: 1;
    text-shadow: 0 0 30px {vcolor}55;
    font-family: var(--mono);
  }}
  .verdict-label {{
    font-size: 26px;
    font-weight: 800;
    color: {vcolor};
    letter-spacing: 4px;
    text-transform: uppercase;
  }}
  .verdict-sub {{ color: var(--dim); font-size: 11px; margin-top: 6px; font-family: var(--mono); }}

  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 16px;
    margin-bottom: 20px;
  }}
  .grid-2 {{ grid-template-columns: repeat(auto-fit, minmax(480px, 1fr)); }}

  .panel {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 18px;
    transition: border-color 0.3s;
  }}
  .panel:hover {{ border-color: var(--border2); }}

  .panel h2 {{
    font-size: 10px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: var(--dim);
    margin-bottom: 14px;
    font-family: var(--mono);
    border-bottom: 1px solid var(--border);
    padding-bottom: 6px;
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .panel h2::before {{ content: '▸'; color: var(--accent); }}

  .stat-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 5px 0;
    border-bottom: 1px solid #0d1520;
  }}
  .stat-label {{ color: #6a7a8a; font-size: 12px; }}
  .stat-value {{ font-family: var(--mono); color: var(--text-bright); font-size: 12px; }}
  .stat-value.highlight {{ color: var(--yellow); }}
  .stat-value.danger {{ color: var(--red); }}
  .stat-value.success {{ color: var(--green); }}

  .score-bar-container {{
    background: #0a1218;
    border-radius: 3px;
    height: 8px;
    position: relative;
    overflow: hidden;
    margin-top: 4px;
    margin-bottom: 2px;
  }}
  .score-bar {{
    height: 100%;
    border-radius: 3px;
    transition: width 1s ease;
    box-shadow: 0 0 6px currentColor;
  }}
  .score-label {{
    font-family: var(--mono);
    font-size: 9px;
    color: var(--dim);
    float: right;
    margin-top: -12px;
    margin-right: 4px;
  }}

  .signal-card {{
    background: var(--panel2);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 12px 14px;
    margin-bottom: 10px;
    transition: all 0.2s;
  }}
  .signal-card:hover {{
    border-color: var(--accent);
    box-shadow: 0 0 10px rgba(0,170,255,0.1);
  }}
  .signal-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
  }}
  .signal-title {{ font-size: 12px; color: var(--text-bright); font-weight: 600; }}
  .signal-score {{ font-family: var(--mono); font-size: 14px; font-weight: 700; }}
  .signal-weight {{ 
    font-family: var(--mono); 
    font-size: 9px; 
    color: var(--dim); 
    background: var(--bg);
    padding: 1px 5px;
    border-radius: 3px;
  }}
  .signal-detail {{
    font-size: 10px;
    color: var(--dim);
    margin-top: 4px;
    font-family: var(--mono);
  }}

  .main-chart {{
    width: 100%;
    border-radius: 4px;
    margin-top: 10px;
    border: 1px solid var(--border);
  }}
  .signal-chart {{
    width: 100%;
    max-height: 200px;
    border-radius: 3px;
    margin-top: 8px;
  }}

  table {{ width: 100%; border-collapse: collapse; font-size: 11px; }}
  th {{
    text-align: left;
    color: var(--dim);
    font-family: var(--mono);
    font-weight: normal;
    padding: 4px 8px;
    border-bottom: 1px solid var(--border);
    font-size: 10px;
  }}
  td {{
    padding: 4px 8px;
    border-bottom: 1px solid #0d1520;
    color: var(--text);
  }}

  .mono {{ font-family: var(--mono); }}
  .dim  {{ color: var(--dim); }}
  .badge {{
    background: #0a1a2a;
    border: 1px solid var(--border);
    border-radius: 3px;
    padding: 1px 6px;
    font-family: var(--mono);
    font-size: 10px;
    color: var(--accent);
  }}
  .culture-badge {{
    background: #0a1a2a;
    border: 1px solid var(--border);
    border-radius: 3px;
    padding: 2px 8px;
    font-family: var(--mono);
    font-size: 10px;
    color: var(--accent);
    margin-right: 4px;
    display: inline-block;
    margin-bottom: 4px;
  }}

  .mini-bar {{
    display: flex;
    align-items: center;
    gap: 6px;
    height: 12px;
  }}
  .mini-fill {{
    height: 5px;
    background: var(--accent);
    border-radius: 2px;
    opacity: 0.7;
    min-width: 2px;
  }}

  .hash-cell {{ color: var(--dim); font-size: 10px; }}
  .crack-result {{ color: var(--yellow); font-weight: 600; }}

  .alert-box {{
    background: #1a0808;
    border: 1px solid #440000;
    border-radius: 4px;
    padding: 12px 14px;
    margin-top: 12px;
  }}
  .alert-item {{
    font-family: var(--mono);
    font-size: 11px;
    color: #ff6666;
    padding: 3px 0;
    border-bottom: 1px solid #220000;
  }}
  .alert-item:last-child {{ border-bottom: none; }}
  .alert-ok {{
    font-family: var(--mono);
    font-size: 11px;
    color: var(--green);
  }}

  .warning-box {{
    background: #1a1200;
    border: 1px solid #443300;
    border-radius: 4px;
    padding: 10px 14px;
    font-family: var(--mono);
    font-size: 10px;
    color: #ffaa44;
    margin-top: 12px;
  }}

  .section-title {{
    font-size: 14px;
    font-weight: 700;
    color: var(--text-bright);
    margin: 20px 0 12px 0;
    padding-bottom: 6px;
    border-bottom: 1px solid var(--border);
    font-family: var(--sans);
  }}

  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
  }}

  footer {{
    margin-top: 28px;
    text-align: center;
    font-family: var(--mono);
    font-size: 10px;
    color: var(--dim);
    letter-spacing: 1px;
    padding: 20px;
    border-top: 1px solid var(--border);
  }}

  @media (max-width: 768px) {{
    .grid {{ grid-template-columns: 1fr; }}
    .two-col {{ grid-template-columns: 1fr; }}
    .verdict-banner {{ flex-direction: column; text-align: center; gap: 16px; }}
  }}
</style>
</head>
<body>

<header>
  <div>
    <div class="logo">▸ OMEGA LEAK AUTHENTICITY ANALYZER v3.0</div>
    <h1>Signal Analysis — <span>{html.escape(Path(filepath).name)}</span></h1>
  </div>
  <div class="meta">
    Analysé le {ts}<br>
    {results["valid_rows"]:,} entrées valides / {results["total_rows"]:,} lignes<br>
    {len(results.get("weak_signals", []))} alerte(s) détectée(s)
  </div>
</header>

<!-- VERDICT -->
<div class="verdict-banner">
  <div class="verdict-score">{score}</div>
  <div>
    <div class="verdict-label">{verdict}</div>
    <div class="verdict-sub">Confiance : {results["confidence"]} · Score global pondéré sur 15 signaux · Σ weights = {results["weights_sum"]}</div>
  </div>
  {gauge_html}
</div>

<!-- GRAPHIQUES PRINCIPAUX -->
<div class="grid grid-2">
  <div class="panel">
    <h2>Radar des signaux</h2>
    {radar_html if radar_html else '<div class="dim" style="text-align:center;padding:40px;">matplotlib non disponible</div>'}
  </div>
  <div class="panel">
    <h2>Distribution des types de hash</h2>
    {hash_pie_html if hash_pie_html else '<div class="dim" style="text-align:center;padding:40px;">matplotlib non disponible</div>'}
  </div>
</div>

<div class="grid grid-2">
  <div class="panel">
    <h2>Top domaines email</h2>
    {domains_bar_html if domains_bar_html else '<div class="dim" style="text-align:center;padding:40px;">matplotlib non disponible</div>'}
  </div>
  <div class="panel">
    <h2>Distribution des longueurs de mots de passe</h2>
    {pwd_len_html if pwd_len_html else '<div class="dim" style="text-align:center;padding:40px;">matplotlib non disponible</div>'}
  </div>
</div>

<!-- SIGNAUX DÉTAILLÉS -->
<div class="section-title">▸ Analyse détaillée des 15 signaux</div>

<div class="grid">
  <div class="panel">
    <h2>Signaux de crédibilité (poids élevé)</h2>

    {signal_card("Top-passwords reconnus", results['score_top_passwords'], 
                 f"{results['top_password_pct']}% des hashes crackés via rainbow tables (MD5/SHA1/SHA256/SHA512)", 15)}

    {signal_card("Distribution domaines email", results['score_email_domains'],
                 f"Entropie: {results['domain_entropy']} · {results['pct_common_domains']}% domaines communs · Shannon normalisée", 12)}

    {signal_card("Cohérence des usernames", results['score_usernames'],
                 f"{results['pct_human_usernames']}% pattern humain · {results['pct_generated_usernames']}% généré", 10)}

    {signal_card("Doublons réalistes", results['score_duplicates'],
                 f"{results['email_dupe_rate']}% emails en doublon (réutilisation naturelle)", 8)}

    {signal_card("Mix de types de hash", results['score_hash_mix'],
                 f"{results['pct_unknown_hashes']}% inconnus · {results['pct_plaintext']}% plaintext · {results['pct_modern_hashes']}% modernes", 8)}
  </div>

  <div class="panel">
    <h2>Signaux statistiques avancés</h2>

    {signal_card("Entropie des passwords", results['score_password_entropy'],
                 f"Moy: {results['avg_password_entropy']} bits · Med: {results['median_password_entropy']} bits · Min: {results['password_entropy_stats']['min']} · Max: {results['password_entropy_stats']['max']}", 8)}

    {signal_card("Ajustement Zipf", results['score_zipf_fit'],
                 f"Exposant s={results['zipf_exponent']} · R²={results['zipf_r2']} · Test de conformité loi de puissance", 7)}

    {signal_card("Analyse de réseau", results['score_network'],
                 f"{results['avg_passwords_per_email']} pwd/email · {results['avg_usernames_per_email']} user/email · Corr: {results['avg_username_email_corr']}", 7)}

    {signal_card("Patterns temporels", results['score_temporal'],
                 f"{results['pct_temporal_passwords']}% pwd temporels · {results['pct_year_usernames']}% usernames avec année", 5)}

    {signal_card("Loi de Benford", results['score_benford'],
                 f"χ²={results['benford_chi2']} · p-value={results['benford_pvalue']} · Conformité digits username", 5)}
  </div>

  <div class="panel">
    <h2>Signaux de détection de fabrication</h2>

    {signal_card("Canary tokens", results['score_canary'],
                 f"{results['canary_count']} détectés ({results['pct_canary']}%) · test@test.com, admin@example.com, etc.", 5)}

    {signal_card("Culture linguistique", results['score_culture'],
                 f"{results['pct_culture_passwords']}% passwords culturels · {culture_html}", 4)}

    {signal_card("Validité des TLDs", results['score_tld_validity'],
                 f"{results['pct_invalid_tlds']}% TLDs invalides · Vérification contre corpus de 150+ TLDs", 3)}

    {signal_card("Séquentialité", results['score_sequentiality'],
                 f"{results['pct_sequential_passwords']}% pwd séquentiels · {results['pct_sequential_usernames']}% users séquentiels", 3)}

    {signal_card("Distribution longueurs", results['score_length_distribution'],
                 f"Moy: {results['avg_password_length']} caractères · Test d'uniformité KS intégré", 3)}
  </div>

  <div class="panel">
    <h2>Statistiques globales</h2>
    <div class="stat-row"><span class="stat-label">Lignes totales</span><span class="stat-value">{results["total_rows"]:,}</span></div>
    <div class="stat-row"><span class="stat-label">Entrées valides</span><span class="stat-value">{results["valid_rows"]:,}</span></div>
    <div class="stat-row"><span class="stat-label">Emails uniques</span><span class="stat-value">{results["unique_emails"]:,}</span></div>
    <div class="stat-row"><span class="stat-label">Usernames uniques</span><span class="stat-value">{results["unique_usernames"]:,}</span></div>
    <div class="stat-row"><span class="stat-label">Passwords uniques</span><span class="stat-value">{results["unique_passwords"]:,}</span></div>
    <div class="stat-row"><span class="stat-label">Hashes crackés</span><span class="stat-value highlight">{results["cracked_count"]:,}</span></div>
    <div class="stat-row"><span class="stat-label">Passwords vides</span><span class="stat-value">{results["empty_passwords"]:,}</span></div>
    <div class="stat-row"><span class="stat-label">Emails invalides</span><span class="stat-value danger">{results["invalid_emails"]:,}</span></div>
    <div class="stat-row"><span class="stat-label">Usernames humains</span><span class="stat-value success">{results["pct_human_usernames"]}%</span></div>
    <div class="stat-row"><span class="stat-label">Usernames générés</span><span class="stat-value danger">{results["pct_generated_usernames"]}%</span></div>
    <div class="stat-row"><span class="stat-label">Entropie domaines</span><span class="stat-value">{results["domain_entropy"]}</span></div>
    <div class="stat-row"><span class="stat-label">% plaintext</span><span class="stat-value">{results["pct_plaintext"]}%</span></div>
    <div class="stat-row"><span class="stat-label">Exposant Zipf</span><span class="stat-value">{results["zipf_exponent"]}</span></div>
    <div class="stat-row"><span class="stat-label">R² Zipf</span><span class="stat-value">{results["zipf_r2"]}</span></div>
    <div class="stat-row"><span class="stat-label">Benford p-value</span><span class="stat-value">{results["benford_pvalue"]}</span></div>

    <div class="alert-box">
      <div style="font-family:var(--mono);font-size:10px;color:#ff4444;margin-bottom:8px;">▸ ALERTES DÉTECTÉES</div>
      {alerts_html}
    </div>

    <div class="warning-box">
      ⚠ Outil d'analyse statistique uniquement.<br>
      Ne pas utiliser pour cracker ou exploiter des données personnelles.<br>
      Ce rapport est généré à des fins de recherche défensive uniquement.
    </div>
  </div>
</div>

<div class="section-title">▸ Tables de données</div>

<div class="grid">
  <div class="panel">
    <h2>Distribution des types de hash</h2>
    <table>
      <tr><th>Type</th><th>Count</th><th>Proportion</th></tr>
      {hash_rows or '<tr><td colspan="3" class="dim">Aucune donnée</td></tr>'}
    </table>
  </div>

  <div class="panel">
    <h2>Top domaines email</h2>
    <table>
      <tr><th>Domaine (★ = commun)</th><th>Count</th><th>Visuel</th></tr>
      {domain_rows or '<tr><td colspan="3" class="dim">Aucune donnée</td></tr>'}
    </table>
  </div>

  <div class="panel">
    <h2>Top TLDs</h2>
    <table>
      <tr><th>TLD (✓ = valide)</th><th>Count</th></tr>
      {tld_rows or '<tr><td colspan="2" class="dim">Aucune donnée</td></tr>'}
    </table>
  </div>

  <div class="panel">
    <h2>Hashes crackés (échantillon)</h2>
    <table>
      <tr><th>Hash (tronqué)</th><th>Plaintext</th></tr>
      {cracked_rows}
    </table>
  </div>
</div>

<footer>
  Ω LEAK ANALYZER v3.0 · Signal-based Authenticity Assessment · 15 independent statistical signals<br>
  Usage légal uniquement · Analyse purement statistique · {ts}<br>
  Tests: KS uniformity · Chi² · Zipf fit · Benford's Law · Network analysis · Shannon entropy
</footer>

</body>
</html>"""

    with open(output, "w", encoding="utf-8") as f:
        f.write(htm)


# ═════════════════════════════════════════════════════════════════════════════
#  RAPPORT TEXTE (terminal) — VERSION ULTRA-DÉTAILLÉE
# ═════════════════════════════════════════════════════════════════════════════

def print_terminal_report(results: dict) -> None:
    """Affiche un rapport détaillé dans le terminal."""
    W = 72
    score = results["global_score"]
    verdict = results["verdict"]

    def line(char="-"):
        print(char * W)

    def center(text, width=W):
        pad = (width - len(text)) // 2
        return " " * pad + text + " " * (width - pad - len(text))

    print("\n" + "=" * W)
    print(center("OMEGA LEAK AUTHENTICITY ANALYZER v3.0 -- Rapport"))
    print("=" * W)
    print(f"  Score global  : {score}/100")
    print(f"  Verdict       : {verdict}  ({results['confidence']} confidence)")
    print(f"  Poids Sum     : {results['weights_sum']}")
    line()
    print(f"  Lignes totales    : {results['total_rows']:,}")
    print(f"  Entrees valides   : {results['valid_rows']:,}")
    print(f"  Emails uniques    : {results['unique_emails']:,}")
    print(f"  Usernames uniques : {results['unique_usernames']:,}")
    print(f"  Passwords uniques : {results['unique_passwords']:,}")
    print(f"  Hashes crackes    : {results['cracked_count']:,}")
    print(f"  Passwords vides   : {results['empty_passwords']:,}")
    print(f"  Emails invalides  : {results['invalid_emails']:,}")
    line()

    print("  SIGNAUX (15 signaux independants):")
    signals = [
        ("[01] Top-passwords    ", "score_top_passwords", "top_password_pct", "% crackes"),
        ("[02] Email domains    ", "score_email_domains", "pct_common_domains", "% communs"),
        ("[03] Usernames        ", "score_usernames", "pct_human_usernames", "% humains"),
        ("[04] Doublons         ", "score_duplicates", "email_dupe_rate", "% dupes"),
        ("[05] Hash mix         ", "score_hash_mix", "pct_unknown_hashes", "% inconnus"),
        ("[06] Pwd entropy     ", "score_password_entropy", "avg_password_entropy", "bits moy"),
        ("[07] Zipf fit         ", "score_zipf_fit", "zipf_exponent", "exposant"),
        ("[08] Network          ", "score_network", "avg_passwords_per_email", "pwd/email"),
        ("[09] Temporal         ", "score_temporal", "pct_temporal_passwords", "% temporels"),
        ("[10] Benford          ", "score_benford", "benford_pvalue", "p-value"),
        ("[11] Canary           ", "score_canary", "canary_count", "detectes"),
        ("[12] Culture          ", "score_culture", "pct_culture_passwords", "% culturels"),
        ("[13] TLD validity     ", "score_tld_validity", "pct_invalid_tlds", "% invalides"),
        ("[14] Sequentiality    ", "score_sequentiality", "pct_sequential_passwords", "% sequentiels"),
        ("[15] Length dist      ", "score_length_distribution", "avg_password_length", "caracteres"),
    ]

    for label, score_key, detail_key, detail_label in signals:
        s = results.get(score_key, 0)
        d = results.get(detail_key, 0)
        print(f"  {label}: {s:>6.1f}/100  ({d} {detail_label})")

    line()
    print("  Hash types:")
    for htype, count in sorted(results["hash_type_distribution"].items(), key=lambda x: -x[1]):
        pct = count / max(sum(results["hash_type_distribution"].values()), 1) * 100
        print(f"    {htype:<18} {count:>10,}  ({pct:>5.1f}%)")

    line()
    print("  Top 10 domaines:")
    for domain, count in results.get("top_domains", [])[:10]:
        marker = "*" if domain in COMMON_DOMAINS else " "
        print(f"    {marker} {domain:<30} {count:>8,}")

    if results.get("weak_signals"):
        line()
        print("  ! ALERTES:")
        for alert in results["weak_signals"]:
            print(f"    -> {alert}")

    if results.get("sample_cracked"):
        line()
        print("  Exemples crackes:")
        for h, p in results["sample_cracked"][:8]:
            print(f"    {h[:22]}...  ->  {p}")

    print("=" * W + "\n")


# ═════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="Analyse l'authenticite d'un fichier de leak darkweb (Omega Edition)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  python omega_leak_analyzer.py leak.txt
  python omega_leak_analyzer.py bigdump.txt --sample 100000 --verbose
  python omega_leak_analyzer.py leak.csv --email-col 0 --username-col 1 --password-col 2
  python omega_leak_analyzer.py combo.txt --json results.json --report report.html
        """
    )
    parser.add_argument("filepath", help="Fichier a analyser (CSV/TSV/TXT)")
    parser.add_argument("--username-col", type=int, default=0, metavar="N")
    parser.add_argument("--email-col",    type=int, default=1, metavar="N")
    parser.add_argument("--password-col", type=int, default=2, metavar="N")
    parser.add_argument("--report", default="leak_report.html", metavar="FILE")
    parser.add_argument("--json",   default=None, metavar="FILE",
                        help="Exporter les resultats en JSON")
    parser.add_argument("--sample", type=int, default=None, metavar="N")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--no-charts", action="store_true",
                        help="Desactiver la generation de graphiques matplotlib")
    args = parser.parse_args()

    print(f"[*] Omega Leak Analyzer v3.0 -- Analyse de : {args.filepath}")
    if args.sample:
        print(f"[*] Limite : {args.sample:,} lignes")
    if not MATPLOTLIB_AVAILABLE:
        print("[!] matplotlib non disponible -- graphiques desactives")
    elif args.no_charts:
        print("[*] Graphiques desactives (--no-charts)")

    analyzer = LeakAnalyzer(
        filepath=args.filepath,
        username_col=args.username_col,
        email_col=args.email_col,
        password_col=args.password_col,
        sample_size=args.sample,
        verbose=args.verbose,
        no_charts=args.no_charts
    )

    try:
        analyzer.parse()
    except FileNotFoundError as e:
        print(f"[ERREUR] {e}", file=sys.stderr)
        sys.exit(1)

    results = analyzer.compute_scores()
    print_terminal_report(results)

    # Generation des graphiques
    charts = {}
    if MATPLOTLIB_AVAILABLE and not args.no_charts:
        print("[*] Generation des graphiques matplotlib...")
        charts = generate_charts(results)

    # Rapport HTML
    generate_html_report(results, args.filepath, args.report, charts)
    print(f"[OK] Rapport HTML : {args.report}")

    # Export JSON
    if args.json:
        exportable = {k: v for k, v in results.items()
                      if k not in ("top_domains", "sample_cracked", "top_tlds")}
        exportable["top_domains"] = results.get("top_domains", [])
        exportable["top_tlds"] = results.get("top_tlds", [])
        exportable["sample_cracked"] = results.get("sample_cracked", [])
        exportable["culture_breakdown"] = results.get("culture_breakdown", {})
        exportable["weak_signals"] = results.get("weak_signals", [])
        exportable["password_entropy_stats"] = results.get("password_entropy_stats", {})
        exportable["username_length_stats"] = results.get("username_length_stats", {})
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(exportable, f, indent=2, ensure_ascii=False)
        print(f"[OK] Export JSON  : {args.json}")

    print(f"[*] Analyse terminee. Verdict: {results['verdict']} ({results['global_score']}/100)")


if __name__ == "__main__":
    main()