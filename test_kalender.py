"""Testar kalender.py mot en påhittad kalender. Kör: py test_kalender.py"""
from datetime import date

import icalendar

from kalender import handelser_for

# Tiderna saknar tidszon och tolkas då som datorns egen tid.
KALENDER = icalendar.Calendar.from_ical("""BEGIN:VCALENDAR
VERSION:2.0
PRODID:test
BEGIN:VEVENT
UID:vecka
SUMMARY:Matte
LOCATION:B204
DTSTART:20270104T100000
DTEND:20270104T113000
RRULE:FREQ=WEEKLY;COUNT=4
EXDATE:20270118T100000
END:VEVENT
BEGIN:VEVENT
UID:rdate
SUMMARY:Labb
DESCRIPTION:Ta med dator\\nSal: Lab 3\\nLärare: X
DTSTART:20270104T080000
DTEND:20270104T090000
RDATE:20270106T130000,20270111T080000
END:VEVENT
BEGIN:VEVENT
UID:heldag
SUMMARY:Studiedag
DTSTART;VALUE=DATE:20270106
DTEND;VALUE=DATE:20270107
END:VEVENT
BEGIN:VEVENT
UID:installd
SUMMARY:Inställd
STATUS:CANCELLED
DTSTART:20270106T150000
DTEND:20270106T160000
END:VEVENT
BEGIN:VEVENT
UID:svensktid
SUMMARY:Möte
DESCRIPTION:Vi ses i sal C12.
DTSTART;TZID=Europe/Stockholm:20270108T003000
DTEND;TZID=Europe/Stockholm:20270108T010000
END:VEVENT
BEGIN:VEVENT
UID:extrasal
SUMMARY:Dator
LOCATION:SB-salar
DESCRIPTION:TMV216.<br>1/2: D209\\, D309<br>8/2\\, 15/2: L300. Obs 22/2 inställt.
DTSTART:20270201T080000
DTEND:20270201T094500
RRULE:FREQ=WEEKLY;COUNT=5
END:VEVENT
END:VCALENDAR
""".replace("\n", "\r\n"))

labb, matte = ("08:00–09:00", "Labb", "Lab 3"), ("10:00–11:30", "Matte", "B204")

assert handelser_for(KALENDER, date(2027, 1, 4)) == [labb, matte]
assert handelser_for(KALENDER, date(2027, 1, 5)) == []
# RDATE på en annan dag och tid, heldag först, inställd händelse borta
assert handelser_for(KALENDER, date(2027, 1, 6)) == [
    ("Heldag", "Studiedag", ""), ("13:00–14:00", "Labb", "Lab 3")]
assert handelser_for(KALENDER, date(2027, 1, 11)) == [labb, matte]  # RDATE + RRULE
assert handelser_for(KALENDER, date(2027, 1, 18)) == []  # EXDATE
# Strax efter midnatt ska hamna på rätt dag (gäller när datorn går på svensk tid)
assert handelser_for(KALENDER, date(2027, 1, 7)) == []
assert handelser_for(KALENDER, date(2027, 1, 8)) == [("00:30–01:00", "Möte", "C12")]
# Bara raden som nämner dagens datum följer med
for dag, sal in [(date(2027, 2, 1), "SB-salar\n1/2: D209, D309"),
                 (date(2027, 2, 15), "SB-salar\n8/2, 15/2: L300."),
                 (date(2027, 2, 22), "SB-salar\nObs 22/2 inställt."),
                 (date(2027, 3, 1), "SB-salar")]:
    assert handelser_for(KALENDER, dag) == [("08:00–09:45", "Dator", sal)]
print("Alla tester OK")
