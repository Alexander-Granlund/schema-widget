# Schemawidget

En liten widget för Windows 11 som visar ditt schema på skrivbordet: tid, titel och sal. Den läser från en iCal-adress, till exempel Google Kalender eller TimeEdit.

![Widgeten med två dagars lektioner](skarmbild.png)

- Visar idag och imorgon, eller sju dagar framåt.
- Hämtar salen från händelsens plats eller beskrivning. Rader i beskrivningen som nämner dagens datum, som "2/2 även ED4220", visas också.
- Hanterar återkommande händelser, även RDATE och undantag.
- Ligger bakom andra fönster och syns när du trycker Win+D.
- Uppdaterar var 15:e minut och kan starta med Windows.

## Kom igång

Du behöver Windows 11 och Python 3. Widgeten är testad med Python 3.14.

1. Ladda ner projektet och öppna PowerShell i mappen.
2. Installera de två kalenderpaketen:

   ```powershell
   py -m pip install -r requirements.txt
   ```

3. Skapa din egen `.env`:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Öppna `.env` och klistra in din iCal-adress efter `ICAL_URL=`. I Google Kalender finns den under kalenderns inställningar som **Hemlig adress i iCal-format**.
5. Starta widgeten:

   ```powershell
   pyw widget.py
   ```

Dela aldrig din `.env`. Den som har adressen kan läsa hela din kalender. Filen är med i `.gitignore`, så Git tar inte med den.

## Använda

Dra widgeten dit du vill ha den, så minns den platsen. Högerklicka för att uppdatera, visa hela veckan, starta med Windows eller avsluta.

Flyttar du mappen behöver du slå av och på **Starta med Windows** igen.

## Filer

| Fil | Gör |
|---|---|
| `kalender.py` | Hämtar kalendern och plockar ut dagens händelser |
| `widget.py` | Fönstret, menyn, uppdateringen och autostarten |
| `test_kalender.py` | Tester, körs med `py test_kalender.py` |

## Licens

[MIT](LICENSE)
