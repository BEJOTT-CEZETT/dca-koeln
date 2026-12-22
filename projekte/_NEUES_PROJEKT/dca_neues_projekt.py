# ============================================================
# DCA — Neues Projekt einrichten v6
# ============================================================

import os, sys, shutil, glob, re, time, html as html_mod

try:
    from PIL import Image
    PIL_OK = True
except ImportError:
    PIL_OK = False

MAX_KANTE = 2000        # längste Bildseite in Pixel
JPEG_QUALITAET = 82
DOMAIN = "https://www.dca.koeln"

# Seiten außerhalb von projekte/, die in die Sitemap gehören
SITEMAP_SEITEN = ["", "buero.html", "projekte.html", "werkliste.html",
                  "kontakt.html", "impressum.html", "datenschutz.html"]
PROJEKT_MUSTER = re.compile(r"^\d{3}-[A-Z0-9]+$")


def natuerlich(name):
    # Sortiert "Bild (2)" vor "Bild (10)"
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def bild_speichern(quelle, ziel):
    # Verkleinert auf MAX_KANTE und speichert als JPG; ohne Pillow wird nur kopiert
    if not PIL_OK:
        shutil.copy2(quelle, ziel)
        return
    with Image.open(quelle) as img:
        img = img.convert("RGB")
        w, h = img.size
        f = MAX_KANTE / max(w, h)
        if f < 1:
            img = img.resize((round(w * f), round(h * f)), Image.LANCZOS)
        img.save(ziel, "JPEG", quality=JPEG_QUALITAET, optimize=True)

if getattr(sys, 'frozen', False):
    exe_ordner = os.path.dirname(sys.executable)
else:
    exe_ordner = os.path.dirname(os.path.abspath(__file__))

proj_ordner  = os.path.dirname(exe_ordner)
basis        = os.path.dirname(proj_ordner)
js_pfad      = os.path.join(basis, "projekte.js")
vorlage_pfad = os.path.join(proj_ordner, "_VORLAGE", "index.html")
bilder_input = os.path.join(exe_ordner, "bilder_input")


def trennlinie():
    print("=" * 54)


def pfade_pruefen():
    ok = True
    if not os.path.exists(js_pfad):
        print(f"  ⚠  projekte.js nicht gefunden: {js_pfad}")
        ok = False
    if not os.path.exists(vorlage_pfad):
        print(f"  ⚠  Vorlage nicht gefunden: {vorlage_pfad}")
        ok = False
    if os.path.basename(exe_ordner).lower() == "dist":
        print(f"  ⚠  EXE liegt noch im dist/-Ordner!")
        ok = False
    return ok


def finde_textdatei():
    # Erst neue info.txt-Format, dann alte .txt
    info_pfad = os.path.join(exe_ordner, "info.txt")
    if os.path.exists(info_pfad):
        return info_pfad
    treffer = [f for f in glob.glob(os.path.join(exe_ordner, "*.txt")) if os.path.isfile(f)]
    return treffer[0] if treffer else None


def parse_info(pfad):
    """Liest die Projektdaten; ein Jahr im Status (z. B. "2022 abgeschlossen") wandert in das Feld Jahr."""
    daten = _parse_info_roh(pfad)
    m = re.search(r"\b(19|20)\d{2}\b", daten.get("status", ""))
    if m:
        if not daten.get("jahr"):
            daten["jahr"] = m.group(0)
        daten["status"] = re.sub(r"\s+", " ", daten["status"].replace(m.group(0), "")).strip()
    return daten


def _parse_info_roh(pfad):
    daten = {
        "titel": "", "untertitel": "", "auftraggeber": "",
        "ort": "", "bgf": "", "lph": "", "status": "", "jahr": "",
        "team": "", "fotos": "", "auszeichnung": "", "beschreibung": "",
    }
    with open(pfad, encoding="utf-8") as f:
        inhalt = f.read()

    # Neues Format: key=value
    if "=" in inhalt.split("\n")[0]:
        for zeile in inhalt.splitlines():
            if "=" in zeile:
                key, _, val = zeile.partition("=")
                key = key.strip().lower()
                val = val.strip()
                if key in daten:
                    daten[key] = val
        return daten

    # Altes Format: Fließtext mit Schlüssel:
    zeilen = [z.strip() for z in inhalt.splitlines()]
    nicht_leer = [z for z in zeilen if z and z != "Projektdaten:"]
    if len(nicht_leer) >= 1:
        daten["titel"] = nicht_leer[0]
    if len(nicht_leer) >= 2 and ":" not in nicht_leer[1]:
        daten["untertitel"] = nicht_leer[1]

    felder = {
        "Auftraggeber": "auftraggeber", "Ort": "ort", "Standort": "ort",
        "BGF": "bgf", "NUF": "bgf", "Fläche": "bgf", "LPH": "lph", "Leistungsphase": "lph",
        "Status": "status", "Jahr": "jahr", "Team": "team", "Fotos": "fotos",
        "Auszeichnung": "auszeichnung", "Beschreibung": "beschreibung",
        "Projektbeschreibung": "beschreibung",
    }
    aktives_feld = None
    puffer = []
    for zeile in zeilen:
        gefunden = False
        for schlüssel, feld in felder.items():
            if zeile.lower().startswith(schlüssel.lower() + ":"):
                if aktives_feld and puffer:
                    daten[aktives_feld] = " ".join(puffer).strip()
                wert = zeile[len(schlüssel)+1:].strip()
                aktives_feld = feld
                puffer = [wert] if wert else []
                gefunden = True
                break
        if not gefunden and aktives_feld:
            if zeile:
                puffer.append(zeile)
            else:
                if puffer:
                    daten[aktives_feld] = " ".join(puffer).strip()
                aktives_feld = None
                puffer = []
    if aktives_feld and puffer:
        daten[aktives_feld] = " ".join(puffer).strip()
    return daten


def bilder_umbenennen(bilder_output):
    quelle = os.path.realpath(bilder_input)
    ziel   = os.path.realpath(bilder_output)
    if quelle == ziel:
        print("  ⚠  Quelle und Ziel identisch.")
        return 0
    os.makedirs(bilder_output, exist_ok=True)
    gefunden = {}
    for f in glob.glob(os.path.join(bilder_input, "*")):
        ext = os.path.splitext(f)[1].lower()
        if ext in [".jpg", ".jpeg", ".png", ".tif"]:
            key = os.path.normcase(os.path.basename(f))
            if key not in gefunden:
                gefunden[key] = f
    dateien = sorted(gefunden.values(), key=lambda f: natuerlich(os.path.basename(f)))
    if not dateien:
        print("    ⚠  Keine Bilder in bilder_input gefunden.")
        return 0
    if not PIL_OK:
        print("    ⚠  Pillow fehlt — Bilder werden NICHT verkleinert (pip install Pillow)")
    for i, quelle_datei in enumerate(dateien, start=1):
        ziel_datei = os.path.join(bilder_output, f"DCA ({i}).jpg")
        bild_speichern(quelle_datei, ziel_datei)
        print(f"    {i:02d}  {os.path.basename(quelle_datei):<40} → DCA ({i}).jpg")
    shutil.copy2(
        os.path.join(bilder_output, "DCA (1).jpg"),
        os.path.join(bilder_output, "DCA-Titelbild.jpg")
    )
    print(f"    →  DCA-Titelbild.jpg erstellt")
    return len(dateien)


def projektseite_erstellen(ziel_pfad, daten, ordnername, anzahl):
    """Kopiert Vorlage und befüllt sie mit den Projektdaten."""
    ziel = os.path.join(ziel_pfad, "index.html")
    if not os.path.exists(vorlage_pfad):
        print(f"    ⚠  Vorlage nicht gefunden.")
        return

    with open(vorlage_pfad, encoding="utf-8") as f:
        html = f.read()

    # Kurztitel (ohne Ortsangabe nach |)
    kurztitel = daten["titel"].split("|")[0].strip() if "|" in daten["titel"] else daten["titel"]
    untertitel = daten["untertitel"].upper() if daten["untertitel"] else ""

    # Titel im <title>-Tag
    html = re.sub(r"<title>[^<]*</title>", f"<title>{kurztitel} | DCA Architekten</title>", html)

    # Suchmaschinen-Angaben (Beschreibung, Canonical, Vorschaubild)
    html = seo_kopf_einfuegen(html, kurztitel, daten, ordnername)

    # Projekttext als eigene Station nach dem ersten Bild (Absätze in der Textdatei mit " | " trennen)
    if daten["beschreibung"].strip():
        absaetze = [html_mod.escape(t.strip(), quote=False) for t in daten["beschreibung"].split(" | ") if t.strip()]
        block = ('<div class="projekt-bilder" id="bilderSpalte">\n'
                 '                <div class="projekt-text-block" id="projektText">\n'
                 '                    <h4>Konzept</h4>\n'
                 + "".join(f"                    <p>{t}</p>\n" for t in absaetze)
                 + '                </div>\n            </div>')
        html = html.replace('<div class="projekt-bilder" id="bilderSpalte"></div>', block, 1)

    # h2
    html = re.sub(r"<h2>[^<]*</h2>", f"<h2>{kurztitel}</h2>", html)

    # Untertitel
    html = re.sub(r'<div class="untertitel">[^<]*</div>', f'<div class="untertitel">{untertitel}</div>', html)

    # Bildanzahl
    html = re.sub(r"const BILDANZAHL = \d+[^;]*;", f"const BILDANZAHL = {anzahl};", html)

    # Projektdaten-Block ersetzen (leere Felder werden automatisch ausgeblendet)
    felder_anzeige = [
        ("Jahr", daten["jahr"]),
        ("Auftraggeber", daten["auftraggeber"]),
        ("Ort", daten["ort"]),
        ("Fläche", daten["bgf"]),
        ("Leistungsphase", daten["lph"]),
        ("Status", daten["status"]),
    ]
    zeilen_pd = [f"{label}: {wert}" for label, wert in felder_anzeige if wert]
    pd_inhalt = ('<br>\n                    '.join(zeilen_pd)) if zeilen_pd else ""
    projektdaten = (
        f'                <div class="info-block">\n'
        f'                    <h4>Projektdaten</h4>\n'
        f'                    <p>{pd_inhalt}</p>\n'
        f'                </div>'
    )

    # Auszeichnung einfügen wenn vorhanden
    aus_block = ""
    if daten["auszeichnung"]:
        aus_block = (
            f'                <div class="info-block">\n'
            f'                    <h4>Auszeichnung</h4>\n'
            f'                    <p class="auszeichnung">{daten["auszeichnung"].replace(" | ", "<br>")}</p>\n'
            f'                </div>\n'
        )

    # Fotos einfügen wenn vorhanden
    foto_block = ""
    if daten["fotos"]:
        foto_block = (
            f'\n                <div class="info-block">\n'
            f'                    <h4>Fotos</h4>\n'
            f'                    <p>{daten["fotos"]}</p>\n'
            f'                </div>'
        )

    # Alten Projektdaten-Platzhalter ersetzen
    html = re.sub(
        r'<!-- Auszeichnung.*?<!-- Fotos.*?-->\s*',
        aus_block,
        html,
        flags=re.DOTALL
    )
    html = re.sub(
        r'<div class="info-block">\s*<h4>Projektdaten</h4>.*?</div>',
        projektdaten + foto_block,
        html,
        flags=re.DOTALL
    )

    # Team steht in der linken Spalte unter den Projektdaten
    html = html.replace("<p>TEAM</p>", f"<p>{daten['team']}</p>", 1)

    with open(ziel, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"    → index.html erstellt und befüllt.")


def seo_kopf_einfuegen(html, kurztitel, daten, ordnername):
    """Setzt description, canonical, favicon und og-Tags direkt nach <title>."""
    if 'rel="canonical"' in html:
        return html
    teile = [daten["untertitel"].strip()] if daten["untertitel"].strip() else [kurztitel]
    beschreibung = html_mod.escape(f"{teile[0].rstrip('.')}. DCA Architekten, Köln.", quote=True)
    titel = html_mod.escape(f"{kurztitel} | DCA Architekten", quote=True)
    url = f"{DOMAIN}/projekte/{ordnername}/index.html"
    block = (
        f'\n    <meta name="description" content="{beschreibung}">'
        f'\n    <link rel="canonical" href="{url}">'
        f'\n    <link rel="icon" type="image/svg+xml" href="../../favicon.svg">'
        f'\n    <meta property="og:type" content="website">'
        f'\n    <meta property="og:title" content="{titel}">'
        f'\n    <meta property="og:description" content="{beschreibung}">'
        f'\n    <meta property="og:url" content="{url}">'
        f'\n    <meta property="og:image" content="{DOMAIN}/projekte/{ordnername}/bilder/DCA-Titelbild.jpg">'
    )
    return re.sub(r"(<title>[^<]*</title>)", lambda m: m.group(1) + block, html, count=1)


def sitemap_aktualisieren(neu=None):
    """Schreibt sitemap.xml neu: alle Hauptseiten und alle Projektordner.
    Bestehende Datumsangaben bleiben erhalten, neue Seiten bekommen das heutige Datum."""
    pfad = os.path.join(basis, "sitemap.xml")
    heute = time.strftime("%Y-%m-%d")
    alt = {}
    if os.path.exists(pfad):
        with open(pfad, encoding="utf-8") as f:
            for loc, lm in re.findall(r"<url><loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", f.read()):
                alt[loc] = lm
    urls = []
    for seite in SITEMAP_SEITEN:
        if seite == "" or os.path.exists(os.path.join(basis, seite)):
            urls.append(f"{DOMAIN}/{seite}")
    for name in sorted(os.listdir(proj_ordner)):
        if PROJEKT_MUSTER.match(name) and os.path.exists(os.path.join(proj_ordner, name, "index.html")):
            urls.append(f"{DOMAIN}/projekte/{name}/index.html")
    zeilen = []
    for u in urls:
        if neu and f"/projekte/{neu}/" in u:
            lm = heute
        else:
            lm = alt.get(u, heute)
        bilder = sitemap_bilder(u)
        if bilder:
            bl = "".join(f"\n      <image:image><image:loc>{b}</image:loc></image:image>" for b in bilder)
            zeilen.append(f"    <url><loc>{u}</loc><lastmod>{lm}</lastmod>{bl}\n    </url>")
        else:
            zeilen.append(f"    <url><loc>{u}</loc><lastmod>{lm}</lastmod></url>")
    inhalt = ('<?xml version="1.0" encoding="UTF-8"?>\n'
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
              '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
              + "\n".join(zeilen) + "\n</urlset>\n")
    with open(pfad, "w", encoding="utf-8", newline="\n") as f:
        f.write(inhalt)
    print(f"    → sitemap.xml aktualisiert ({len(urls)} Seiten).")


def sitemap_bilder(url):
    """Bild-URLs einer Projektseite (DCA (1).jpg … DCA (BILDANZAHL).jpg) für die Bilder-Sitemap."""
    if url.endswith("/buero.html"):
        return [f"{DOMAIN}/buero/DCA_Partner_4-3_web.jpg"] if os.path.exists(os.path.join(basis, "buero", "DCA_Partner_4-3_web.jpg")) else []
    m = re.search(r"/projekte/([^/]+)/index\.html$", url)
    if not m:
        return []
    seite = os.path.join(proj_ordner, m.group(1), "index.html")
    try:
        with open(seite, encoding="utf-8") as f:
            anzahl = int(re.search(r"BILDANZAHL = (\d+)", f.read()).group(1))
    except (OSError, AttributeError):
        return []
    basis_url = f"{DOMAIN}/projekte/{m.group(1)}/bilder/"
    return [basis_url + f"DCA%20({i}).jpg" for i in range(1, anzahl + 1)
            if os.path.exists(os.path.join(proj_ordner, m.group(1), "bilder", f"DCA ({i}).jpg"))]


def js_text(t):
    return t.replace("\\", "\\\\").replace('"', '\\"')


def version_hochzaehlen():
    # Hängt ?v=Zeitstempel an projekte.js, damit Browser die neue Liste sofort laden
    v = time.strftime("%Y%m%d%H%M")
    for name in ("index.html", "projekte.html"):
        pfad = os.path.join(basis, name)
        if not os.path.exists(pfad):
            continue
        with open(pfad, encoding="utf-8", newline="") as f:
            html = f.read()
        neu = re.sub(r'src="projekte\.js(\?v=\d+)?"', f'src="projekte.js?v={v}"', html)
        if neu != html:
            with open(pfad, "w", encoding="utf-8", newline="") as f:
                f.write(neu)
    print(f"    → Versionsnummer projekte.js?v={v} gesetzt.")


def in_js_eintragen(ordner, daten, anzahl):
    with open(js_pfad, encoding="utf-8") as f:
        inhalt = f.read()
    if f'ordner: "{ordner}"' in inhalt:
        print(f"    → '{ordner}' bereits eingetragen.")
        return
    titel = daten["titel"]
    if " | " not in titel and daten["ort"]:
        titel = f"{titel} | {daten['ort']}"
    block = (
        f'        {{\n'
        f'        ordner: "{ordner}",\n'
        f'        titel: "{titel}",\n'
        f'        untertitel: "{daten["untertitel"]}",\n'
        f'        auftraggeber: "{daten["auftraggeber"]}",\n'
        f'        ort: "{daten["ort"]}",\n'
        f'        bgf: "{daten["bgf"]}",\n'
        f'        lph: "{daten["lph"]}",\n'
        f'        status: "{daten["status"]}",\n'
        f'        team: "{daten["team"]}",\n'
        f'        fotos: "{daten["fotos"]}",\n'
        f'        auszeichnung: "{daten["auszeichnung"]}",\n'
        f'        beschreibung: "{js_text(daten["beschreibung"])}",\n'
        f'        bilder: {anzahl}\n'
        f'        }},\n'
    )
    marke = "const PROJEKTE = [\n"
    if marke not in inhalt:
        print("    ⚠  'const PROJEKTE = [' nicht gefunden.")
        return
    with open(js_pfad, "w", encoding="utf-8") as f:
        f.write(inhalt.replace(marke, marke + block, 1))
    print(f"    → In projekte.js eingetragen.")


def aufraeumen(txt_pfad):
    try:
        os.remove(txt_pfad)
        print(f"    → {os.path.basename(txt_pfad)} gelöscht.")
    except Exception as e:
        print(f"    ⚠  Konnte txt nicht löschen: {e}")
    if os.path.isdir(bilder_input):
        for f in os.scandir(bilder_input):
            if f.is_file():
                try:
                    os.remove(f.path)
                except Exception:
                    pass
        print(f"    → Rohbilder gelöscht.")


def main():
    print()
    trennlinie()
    print("  DCA — Neues Projekt einrichten v6")
    trennlinie()

    if not pfade_pruefen():
        input("\n  Fehler — Enter zum Beenden...")
        return

    txt_pfad = finde_textdatei()
    if not txt_pfad:
        print("\n  ⚠  Keine info.txt Datei gefunden.")
        input("  Enter zum Beenden...")
        return

    if not os.path.isdir(bilder_input):
        print(f"\n  ⚠  bilder_input/ nicht gefunden.")
        input("  Enter zum Beenden...")
        return

    ordnername = os.path.splitext(os.path.basename(txt_pfad))[0]
    # info.txt -> Ordnername aus Ordner-Dateiname (z.B. 121-XYZ.txt)
    if ordnername == "info":
        # Fallback: Ordnername des exe_ordners nehmen? Nein — Fehler ausgeben
        print("\n  ⚠  Datei muss [NUMMER-KÜRZEL].txt heißen, z.B. 121-XYZ.txt")
        print("     'info.txt' ist nur die Vorlage, nicht umbenennen!")
        input("  Enter zum Beenden...")
        return

    ziel_pfad = os.path.join(proj_ordner, ordnername)

    print(f"\n  Textdatei:  {os.path.basename(txt_pfad)}")
    print(f"  Zielordner: {ziel_pfad}")

    if os.path.exists(ziel_pfad):
        antwort = input(f"\n  ⚠  '{ordnername}' existiert bereits. Überschreiben? (j/n): ").strip().lower()
        if antwort != "j":
            input("  Abgebrochen. Enter zum Beenden...")
            return

    daten = parse_info(txt_pfad)
    print(f"\n  Titel:  {daten['titel']}")
    print(f"  Status: {daten['status']}")

    os.makedirs(ziel_pfad, exist_ok=True)

    print(f"\n  Bilder:")
    bilder_output = os.path.join(ziel_pfad, "bilder")
    anzahl = bilder_umbenennen(bilder_output)

    if anzahl == 0:
        print("\n  ⚠  Keine Bilder — Abbruch.")
        shutil.rmtree(ziel_pfad)
        input("  Enter zum Beenden...")
        return


    print(f"\n  Projektseite:")
    projektseite_erstellen(ziel_pfad, daten, ordnername, anzahl)

    print(f"\n  projekte.js:")
    in_js_eintragen(ordnername, daten, anzahl)

    version_hochzaehlen()

    print(f"\n  Sitemap:")
    sitemap_aktualisieren(neu=ordnername)

    print(f"\n  Aufräumen:")
    aufraeumen(txt_pfad)

    print()
    trennlinie()
    print(f"  ✓  {ordnername} abgeschlossen. {anzahl} Bilder.")
    trennlinie()
    print()
    input("  Enter zum Beenden...")


if __name__ == "__main__":
    if "--sitemap" in sys.argv:
        sitemap_aktualisieren()
    else:
        main()
