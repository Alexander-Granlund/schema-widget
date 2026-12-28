"""Hämtar kalendern och plockar ut händelserna för idag och imorgon."""
import re
import urllib.request
from datetime import date, datetime, time, timedelta
from pathlib import Path

import icalendar
import recurring_ical_events

ENV_FIL = Path(__file__).with_name(".env")


def las_adress():
    """Läser raden ICAL_URL=... från .env."""
    for rad in ENV_FIL.read_text(encoding="utf-8-sig").splitlines():
        namn, _, varde = rad.partition("=")
        if namn.strip() == "ICAL_URL" and varde.strip():
            # webcal:// är samma sak som https://, men Python kan bara https
            return varde.strip().strip("\"'").replace("webcal://", "https://", 1)
    raise ValueError("Fyll i ICAL_URL i .env")


def hamta_kalender():
    """Laddar ner kalendern och gör om texten till ett kalenderobjekt."""
    with urllib.request.urlopen(las_adress(), timeout=20) as svar:
        return icalendar.Calendar.from_ical(svar.read())


def hitta_sal(handelse):
    """Salen är platsen. Saknas plats letar vi i beskrivningen."""
    plats = str(handelse.get("LOCATION", "")).strip()
    if plats:
        return plats
    text = str(handelse.get("DESCRIPTION", ""))
    # Antingen "Sal: B204" (ta resten av raden) eller "sal B204" (ta ordet med siffra i)
    traff = re.search(
        r"\b(?:sal|lokal|rum|room)\b(?:[ \t]*:[ \t]*([^\n<;]+)|[ \t]+([^\s<;,]*\d[^\s<;,.]*))",
        text,
        re.IGNORECASE,
    )
    return (traff[1] or traff[2]).strip() if traff else ""


def notering_for(handelse, dag):
    """Meningar i beskrivningen som nämner dagens datum, t.ex. "2/2 även ED4220"."""
    meningar = re.split(r"<br>|\n|(?<=\.)\s+", str(handelse.get("DESCRIPTION", "")))
    datum = rf"(?<!\d){dag.day}/{dag.month}(?!\d)"  # 1/2 ska inte hittas i 11/2 eller 1/20
    return "\n".join(m.strip() for m in meningar if re.search(datum, m))


def handelser_for(kalender, dag):
    """Returnerar dagens händelser som en lista av (tid, titel, sal)."""
    # astimezone() utan argument betyder datorns egen tidszon
    dagens_start = datetime.combine(dag, time()).astimezone()
    dagens_slut = datetime.combine(dag + timedelta(days=1), time()).astimezone()

    rader = []
    # between() räknar ut alla upprepningar åt oss: RRULE, RDATE och undantag
    for h in recurring_ical_events.of(kalender).between(dagens_start, dagens_slut):
        if h.get("STATUS") == "CANCELLED":
            continue
        start, slut = h.start, h.end
        if isinstance(start, datetime):
            start, slut = start.astimezone(), slut.astimezone()
            tid = f"{start:%H:%M}–{slut:%H:%M}"
        else:  # bara ett datum, inget klockslag
            start = datetime.combine(start, time()).astimezone()
            tid = "Heldag"
        sal = "\n".join(filter(None, [hitta_sal(h), notering_for(h, dag)]))
        rader.append((start, tid, str(h.get("SUMMARY", "(utan titel)")), sal))

    rader.sort()
    return [rad[1:] for rad in rader]  # start behövdes bara för sorteringen


if __name__ == "__main__":
    kalender = hamta_kalender()
    for rubrik, dag in [("Idag", date.today()), ("Imorgon", date.today() + timedelta(days=1))]:
        print(rubrik)
        for tid, titel, sal in handelser_for(kalender, dag) or [("", "Inget inplanerat", "")]:
            print("  ", tid, titel, sal)
