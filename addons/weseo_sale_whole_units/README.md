# WESEO Sale Whole Units

Odoo 19 copy on Modoole Staging. The upstream repository is not modified.
Odoo 19 has no product reference unit, so this copy adds `product.base.unit` and uses the Odoo 19 unit views.
Do not install this copy together with Website Sale: that module already defines `base_unit_count`.

Ein Großhändler verkauft Dichtmasse im Karton zu zwölf, nie eine einzelne Kartusche. Die
Kundin will trotzdem sehen, was eine Kartusche kostet und wie viele im Karton sind. Dieses
Modul macht das Gebinde zur Verkaufseinheit: Mengen werden auf ganze Gebinde aufgerundet,
Angebot, Auftrag und Rechnung zeigen Inhalt und Stückpreis.

Linie 20.0. Hängt nur an `sale`, läuft ohne Enterprise. Für den Shop gibt es
`weseo_website_sale_whole_units`, das sich von selbst installiert, sobald `website_sale` da
ist.

## Einrichtung

1. In den Verkaufseinstellungen **Einheiten & Verpackungen** einschalten und daneben
   **Grundpreis pro Einheit**. Den zweiten Schalter bringt dieses Modul in die
   Verkaufseinstellungen; im Standard steht er nur bei Website und Kassensystem. Ohne ihn
   ist das Feld *Referenzeinheit* am Produkt unsichtbar.
2. Über den Link *Einheiten & Verpackungen* unter dem Schalter (mit Lager auch unter
   *Lager → Konfiguration*) die Einheit für das Gebinde anlegen, etwa *Karton*, und
   **Nur ganze Einheiten** ankreuzen
   (`x_weseo_whole_units`). Eine Palette zu neun Kartons wird relativ zum Karton angelegt
   und bekommt das Häkchen ebenfalls.
3. Am Produkt die Einheit auf *Karton* setzen und unter *Referenzeinheit* den Inhalt
   pflegen: Anzahl `12`, Einheit *Stück* (oder *Dose*, *Liter*, was gezählt wird). Das
   Feld liegt an der Variante; eine 310-ml-Kartusche zu 12 und ein 600-ml-Schlauchbeutel
   zu 20 können Varianten eines Produkts sein.

Das Häkchen gehört an die Einheit, nicht ans Produkt. Ein Karton wird nie angebrochen,
egal was drin ist.

## Ganze Gebinde

Jede Angebots- und Auftragszeile in einer Einheit mit Häkchen wird auf eine ganze Zahl
**aufgerundet**: aus 2,5 Kartons werden 3, aus 0,2 wird 1. Gerundet wird beim Speichern
(`create` und `write` auf `sale.order.line`), also gleich für Backoffice, Portal, Import
und API. Im Formular passiert es schon beim Tippen, mit einem Hinweis, der die neue Menge
nennt.

Eine Palettenzeile wird in Paletten gerundet, nicht in Kartons: aus 1,5 Paletten werden 2.
Abschnitte, Notizen, Anzahlungen und Combo-Bestandteile bleiben unberührt.

## Inhalt und Stückpreis auf dem Beleg

Angebot, Auftrag und Rechnung bekommen bei Gebindezeilen zwei Spalten mehr:

| Menge | Inhalt | Stückpreis | Gebindepreis | Rabatt | Steuer | Betrag |
|---|---|---|---|---|---|---|
| 3 Karton | 12 Stück | 4,80 € | 57,60 € | | 20 % | 172,80 € |

*Gebindepreis* ist der Einzelpreis der Zeile unter neuem Namen. Der Stückpreis ist dieser
Preis geteilt durch den Inhalt, vor Rabatt, genau wie der Gebindepreis daneben. Eine
Palettenzeile zeigt den Inhalt der ganzen Palette, also 108 Stück.

Belege ohne Gebindezeile sehen aus wie der Standard, Spalten und Überschrift „Einzelpreis“
eingeschlossen. Abschnittszeilen bleiben bündig. Im Kundenportal
stehen Inhalt und Stückpreis klein unter Menge und Preis.

Die drei Werte sind berechnete Felder auf `sale.order.line` und `account.move.line`
(`x_weseo_pack_content`, `x_weseo_pack_unit_name`, `x_weseo_piece_price`), nicht
gespeichert. Eigene Berichte können sie direkt verwenden.

## Grenze: Grundpreis für Endkunden

Die Referenzeinheit trägt hier den Inhalt des Gebindes. Für einen gesetzlichen Grundpreis
(Preis je Liter oder Kilogramm im B2C-Shop) ist sie damit belegt. Wer beides braucht,
schreibt ein kleines Zusatzmodul, das `product.product._weseo_pack_content()`
überschreibt und den Inhalt aus einem eigenen Feld liest:

```python
def _weseo_pack_content(self):
    self.ensure_one()
    if not (self.uom_id.x_weseo_whole_units and self.x_pieces_per_pack):
        return 0.0, ''
    return self.x_pieces_per_pack, self.env._('Piece')
```

Rundung, Belege und Shop folgen ohne weitere Änderung.

## Nicht im Umfang

- Einkauf: Bestellungen beim Lieferanten runden nicht.
- Lieferungen: Lieferscheine bekommen keine eigenen Spalten.
- Stückverkauf in Vielfachen eines Gebindes (Einheit *Stück*, aber nur 12, 24, 36 …).
  Dafür ist die Gebindeeinheit selbst der Weg.

## Tests

```bash
~/Development/Odoo/bin/odoo-test.sh --serie 20.0 --library library-20 weseo_sale_whole_units
```

Rundung in allen Wegen (Formular, `create`, `write`, bestätigter Auftrag, Produktwechsel),
Kennzahlen für Karton, Palette, Varianten und Rechnungszeile, und die gerenderten Belege:
Spalten, Standardansicht ohne Gebinde, bündige Abschnitte, Portal.
