
Bestandsführung – Malou (Streamlit App)

Installation (einmalig):
1) Python 3.10+ installieren
2) In der Konsole ausführen:
   pip install streamlit pandas openpyxl reportlab pdfminer.six

Starten:
1) In den Ordner wechseln:
   cd bestands_app
2) App starten:
   streamlit run app.py

Daten:
- Daten liegen unter bestands_app/data
- Produkte: products.csv
- Bewegungen: inventory_movements.csv
- Monatsberichte (PDF): bestands_app/reports

Erstbefüllung:
- Die App wurde bereits mit deinen Excel-Daten initialisiert (falls in dieser Session verfügbar).
- In der App kannst du weitere Produkte anlegen, Rechnung importieren und buchen.

Rabatt/ Einkaufswert-Faktoren:
- 0% (0 € Einkaufswert): Einkaufswert wird mit 0 bewertet
- 40% auf Einkaufswert: Faktor 0,60
- 45% auf Einkaufswert: Faktor 0,55
- 50% auf Einkaufswert: Faktor 0,50
- 60% auf Einkaufswert: Faktor 0,40

Hinweis:
- PDF-Import ist heuristisch (Produktnamen-Matching und einfache Mengenerkennung). Für bessere Ergebnisse CSV/Excel verwenden.
