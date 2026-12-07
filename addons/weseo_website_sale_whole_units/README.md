# WESEO Website Sale Whole Units

Die Shop-Seite von `weseo_sale_whole_units`. Installiert sich von selbst, sobald beide
Module da sind, `weseo_sale_whole_units` und `website_sale`. Eigene Einstellungen hat es
nicht.

Linie 20.0, läuft ohne Enterprise.

## Was sich im Shop ändert

- **Warenkorb rundet auf und sagt es.** Kommt eine Menge in einer Einheit mit *Nur ganze
  Einheiten* in den Warenkorb, wird sie aufgerundet, und die Kundin liest: *Dichtmasse
  wird nur in ganzen Einheiten (Karton) verkauft. Die Menge wurde auf 3 aufgerundet.* Das
  läuft über `sale.order._verify_updated_quantity`, also beim Hinzufügen und beim Ändern
  der Menge im Warenkorb. Speichern würde die Zeile ohnehin runden; hier kommt die neue
  Menge mit der Antwort des Warenkorbs zurück, damit sie nicht kommentarlos springt.
- **Produktseite nennt den Inhalt.** Unter dem Knopf *In den Warenkorb* steht
  *1 Karton = 12 Stück*. Der Hinweis hängt am Knopfbereich und nicht am Mengenwähler, er
  bleibt also auch, wenn eine Website den Mengenwähler ausblendet.
- **Warenkorbzeile nennt den Inhalt.** Unter dem Produktnamen: *12 Stück / Karton*, für
  die Einheit der Zeile.

## Stückpreis

Dafür braucht es keinen Code. In den Website-Einstellungen **Produktreferenzpreis**
einschalten; dann zeigt Odoo den Stückpreis auf der Produktseite und in der Warenkorbzeile,
gerechnet aus dem Preis, den die angemeldete Kundin tatsächlich zahlt, Preisliste
eingeschlossen. Der Schalter setzt auch *Grundpreis pro Einheit*, den das Basismodul
braucht.

## Grenze

Die Produktseite wird mit dem Produkt gerendert, nicht mit der Variante. Der Hinweis
erscheint deshalb nur, wenn alle Varianten gleich viel enthalten; bei Varianten mit
unterschiedlichem Inhalt fehlt er, statt beim Variantenwechsel das Falsche zu zeigen. Die
Warenkorbzeile stimmt in beiden Fällen.

## Tests

```bash
~/Development/Odoo/bin/odoo-test.sh --serie 20.0 --library library-20 weseo_website_sale_whole_units
```

Warenkorb (Hinzufügen und Ändern mit Bruchmenge, ganze Menge ohne Meldung, Hinweis in der
Zeile) und Produktseite (Hinweis vorhanden, fehlt bei Varianten mit unterschiedlichem
Inhalt).
