# Milestone 2 — α-Algorithmus auf BPI Challenge 2017

**Projekt:** prom2026 · **Notebook:** `BPI17_alpha.ipynb`  
**Logs:** `BPI17-clean.xes`, `BPI17-noised.xes` (polluted), `BPI17-cleaned.xes` (recovered)  
**Werkzeug:** PM4Py (`discover_footprints`, `discover_petri_net_alpha`, Token-Based Replay)

Dieser Bericht fasst die Ergebnisse der drei Teilaufgaben (a–c) zusammen und interpretiert sie im Sinne der Aufgabenstellung: Wie hält ein formal aus dem Log abgeleitetes Modell bei abnehmender Datenqualität stand?

---

## Überblick

| Log | Fälle (XES) | Aktivitäten \(T_L\) | \|DF\| | Footprint (a) | α-Netz (b) | Metriken (c) |
|-----|-------------|---------------------|--------|---------------|------------|--------------|
| **clean** | 31 509 | 26 | 178 | ✓ | ✓ (12 Places, 26 Transitions) | ✓ |
| **noised** | 28 692 | **2 594** | 6 521 | ✓ (Heatmap Top‑30) | ✗ (praktisch nicht laufbar) | ✗ |
| **cleaned** | 31 509 | 100 | 787 | ✓ | ✓ (43 Places, 100 Transitions) | ✓ |

Für **noised** wurden Footprint und Directly-Follows-Relation vollständig berechnet; **α-Miner und Konformitätsmetriken** wurden im Notebook bewusst ausgelassen (`LOGS_without_noised`), weil die Label-Explosion durch die Pollution-Patterns (v. a. „polluted labels“ mit eindeutigen Incident-Nummern) den klassischen α-Algorithmus rechnerisch und konzeptionell sprengt.

---

## a) Footprint-Matrix und Begründung von Zellen

### Methode

Aus jedem Log wurde mit `pm4py.discover_footprints` die Menge der **directly-follows**-Paare \(DF(L)\) und daraus die vier **log-basierten Ordnungsrelationen** abgeleitet. Die Matrix verwendet die Symbole aus der Vorlesung:

| Symbol | Bedeutung (Blick von Zeile \(a\) auf Spalte \(b\)) |
|--------|---------------------------------------------------|
| **→** | \(a \rightarrow_L b\) (Kausalität): \((a,b) \in DF(L)\) **und** \((b,a) \notin DF(L)\) |
| **←** | \(a \leftarrow_L b\) (umgekehrte Kausalität): \((a,b) \notin DF(L)\) **und** \((b,a) \in DF(L)\) |
| **\|\|** | \(a \parallel_L b\) (Parallelität): \((a,b) \in DF(L)\) **und** \((b,a) \in DF(L)\) (beide Richtungen kommen direkt vor) |
| **#** | \(a \#_L b\) (keine direkte Ordnung): \((a,b) \notin DF(L)\) **und** \((b,a) \notin DF(L)\) |

Pro Log liegen die Footprint-Matrix in `outputs/{log}/alpha_footprint.csv` und die Visualisierung in `outputs/{log}/alpha_footprint_matrix_all_activities.png` (bzw. bei noised `alpha_footprint_matrix_top30_activities.png` und `alpha_footprint_matrix_complete_no_labels.png`).

### Vergleich der drei Logs

| Log | Zellen (off-Diag.) | **→** | **←** | **\|\|** | **#** | Anteil **#** |
|-----|-------------------|-------|-------|---------|-------|--------------|
| clean | 650 | 81 | 81 | 84 | 404 | **62,2 %** |
| noised | 6 726 242 | 4 705 | 4 705 | 1 730 | 6 715 102 | **99,8 %** |
| cleaned | 9 900 | 333 | 333 | 406 | 8 828 | **89,2 %** |

**Interpretation:** Im **clean**-Log ist die Ordnungsstruktur noch erkennbar (ca. 12,5 % Kausalitätspfeile). **Noised** zerstört fast jede stabile direkte Ordnung: fast jede Aktivitätenpaar-Kombination steht in **#**-Beziehung — typisch für fragmentierte Label und eingefügte Störereignisse. **Cleaned** liegt dazwischen: Recovery reduziert das Alphabet (100 vs. 2 594 Aktivitäten), stellt aber nicht die kompakte Struktur von clean wieder her (mehr **#**, mehr parallele und kausale Kanten als bei clean, aber bei weitem nicht die 2 594-Dimension-Matrix von noised).

### Begründung von drei Matrix-Zellen (clean)

Die Beispiele stützen sich auf `outputs/clean/alpha_example_traces_pair0.json` (Paar mit erstem Kausalitätspaar in der DF-Menge) und die Footprint-Matrix.

#### 1. Kausalität **→**: `(A_Accepted, O_Create Offer)`

- **Definition:** \((A\_Accepted, O\_Create\_Offer) \in DF(L)\) **und** \((O\_Create\_Offer, A\_Accepted) \notin DF(L)\) ⇒ in der Matrix steht an dieser Stelle **→**.
- **Beleg im Log:** In allen drei exportierten Spuren folgt `O_Create Offer` **unmittelbar** auf `A_Accepted`, z. B.:
  - `… → A_Concept → … → A_Accepted → O_Create Offer → O_Created → …`
- **Fazit:** Die Zelle ist durch ein **directly-follows**-Paar in konkreten Traces gerechtfertigt.

#### 2. Parallelität **||**: `(A_Accepted, W_Complete application)`

- **Definition:** **Beide** Paare liegen in \(DF(L)\), d. h. \((A\_Accepted, W\_Complete\_application) \in DF(L)\) **und** \((W\_Complete\_application, A\_Accepted) \in DF(L)\) ⇒ **||**.
- **Beleg im Log:** In den Beispielspuren folgt `W_Complete application` mal **unmittelbar vor** und mal **unmittelbar nach** `A_Accepted` (Wiederholungen, Schleifen im Loan-Prozess). Da das direkte Folgen in **beide** Richtungen auftritt, lässt sich keine eindeutige Kausalitätsrichtung festlegen.
- **Fazit:** **||** drückt echte Nebenläufigkeit / Reordering im Log aus — direkte DF-Kanten in beide Richtungen, daher keine gerichtete Kausalität.

#### 3. Keine direkte Beziehung **#**: `(A_Accepted, A_Cancelled)`

- **Definition:** Kein direkter DF-Kontakt in beide Richtungen ⇒ **#**.
- **Beleg im Log:** In den Beispieltraces trennen zwischen `A_Accepted` und `A_Cancelled` typischerweise viele Zwischenaktivitäten (`O_Create Offer`, `W_Call after offers`, `A_Complete`, …). Ein direktes `A_Accepted → A_Cancelled` kommt in den gezogenen Spuren nicht vor.
- **Fazit:** **#** bedeutet nicht „nie in einer Spur zusammen“, sondern nur: **kein** unmittelbares direktes Folgen — die α-Matrix unterscheidet eben genau diese log-basierte direkte Ordnung.

*(Zusätzlich: `(A_Create Application, A_Submitted) = →` als Start des Antragsflows — ebenfalls klassisches DF-Paar.)*

### Noised & cleaned (Footprint ohne Zell-Detail)

- **Noised:** Vollmatrix 2 594×2 594; Visualisierung nur **Top‑30** häufigster Aktivitäten (`alpha_footprint_matrix_top30_activities.png`) plus Gesamtübersicht ohne Beschriftung (`alpha_footprint_matrix_complete_no_labels.png`). Die Dominanz von **#** zeigt, dass Pollution die Voraussetzung „stabile log-basierte Ordnung“ für α praktisch aufhebt.
- **Cleaned:** 100 Aktivitäten — teils **synonyme/homonyme** Recovery-Artefakte (z. B. `Start new application` **→** `A_Create Application` parallel zu originalen Kanten). Die Footprint-Struktur ist **reicher** als clean, aber **inkonsistenter** (viele Start-/End-Aktivitäten, siehe b).

---

## b) α-Miner und Workflow Nets

### Voraussetzungen des α-Algorithmus

Der α-Algorithmus setzt u. a. voraus:

1. **Eindeutige Start- und Endaktivität** (\(|T_I| = 1\), \(|T_O| = 1\)) für ein **Workflow Net** (eine Source-, eine Sink-Place).
2. **Saubere log-basierte Ordnung** ohne starke Invisible-Task-Probleme, kurze Schleifen und „noise“-Labels.
3. Endliche, interpretierbare Aktivitätenmenge \(T_L\).

### Ergebnisse

| Log | \|T_L\| | \|T_I\| | \|T_O\| | \|X_L\| (Sequenz) | \|Y_L\| (Places) | Places | Transitions | Arcs |
|-----|--------|--------|--------|------------------|-----------------|--------|-------------|------|
| **clean** | 26 | **1** | 12 | 81 | 10 | 12 | 26 | 55 |
| **noised** | 2 594 | — | — | — | — | *nicht berechnet* | | |
| **cleaned** | 100 | **25** | **39** | 333 | 41 | 43 | 100 | 248 |

**Export:** `outputs/clean/alpha_petri_net.png`, `alpha_petri_net.pnml`, `alpha_yl.json` sowie analog `outputs/cleaned/`.

### Clean — workflow-nahes Netz

- **Ein** Start: `A_Create Application`.
- **Zwölf** verschiedene Endaktivitäten im Log — α erzeugt dennoch ein Netz mit **12 Places** und **10** aus dem Netz extrahierten Place-Paaren \(Y_L\). Das Modell bildet den Kreditangebots-/Antragsprozess der BPI17 in grober Struktur ab, bleibt aber durch parallele Workflows und mehrere Endpfade **unvollständig** gegenüber dem realen Log (siehe niedrige Fitness in c).

### Noised — α nicht anwendbar

Bei 2 594 Aktivitäten und einer Footprint-Matrix mit über 6,7 Mio. off-diagonalen Zellen ist die Place-Kandidatensuche des α-Algorithmus **nicht praktikabel** (Laufzeiten von vielen Stunden ohne Ergebnis). Fachlich ist das erwartbar: Pollution erzeugt ein **überfragmentiertes Alphabet** — α interpretiert jedes distinct Label als eigene Transition.

**Bewertung:** Das Fehlen eines noised-Netzes ist selbst ein **Befund**: Formal discovery skaliert nicht mit „jedes Event ein neues Label“.

### Cleaned — Netz vorhanden, Workflow-Annahme verletzt

Recovery reduziert Aktivitäten von 2 594 auf 100, aber:

- **25 Start-** und **39 Endaktivitäten** — klare Verletzung der Workflow-Net-Definition (\(|T_I| = |T_O| = 1\)).
- PM4Py liefert trotzdem ein Petri-Netz (43 Places, 100 Transitions) — strukturell **kein sauberes Workflow Net** im Lehrbuch-Sinn.
- Größeres Modell als clean → **geringere Simplicity**, mehr Schein-Struktur aus verbliebenen Recovery-Labels.

**Vergleich clean vs. cleaned (α-Limitationen):**

| Phänomen | clean | cleaned |
|----------|-------|---------|
| Eindeutiger Start/Ende | Start ja, Ende mehrdeutig (12) | Start/Ende stark fragmentiert |
| Aktivitätenzahl | stabil (26) | aufgebläht (100) |
| Modellgröße | kompakt | deutlich größer |
| Interpretierbarkeit | PNML/PNG nutzbar | sehr dicht, schwer lesbar |

---

## c) Qualitätsmetriken (Fitness, Precision, Simplicity, Generalization)

Berechnung mit PM4Py **Token-Based Replay** und `precision_token_based_replay` / `generalization_tbr` auf dem jeweils **mit α entdeckten** Modell. Nur **clean** und **cleaned** (kein Referenzmodell für noised).

| Log | Fitness | Precision | Generalization | Simplicity | Places | Transitions |
|-----|---------|-----------|----------------|------------|--------|-------------|
| **clean** | **0,404** | **0,090** | **0,982** | **0,528** | 12 | 26 |
| **cleaned** | **0,254** | **0,264** | **0,741** | **0,405** | 43 | 100 |

*(Werte aus dem Notebook-Lauf, Teilaufgabe c.)*

### Fitness (wie gut passt der Log zum Modell?)

- **Clean (0,40):** Mehr als die Hälfte des Verhaltens lässt sich nicht vollständig replayen. Ursachen im Footprint: viele **#**- und **||**-Zellen (62 % **#**), **12 Endaktivitäten**, wiederholte Work-Activities (`W_Call after offers`, `W_Complete application`) — α modelliert nur **direkte** Kausalität, keine komplexen Schleifen/Invisible Tasks.
- **Cleaned (0,25) — niedriger als clean:** Trotz „Recovery“ passt das **größere**, aus 100 Labels abgeleitete Netz **schlechter** zum Log. Footprint von cleaned hat mehr Kanten, aber auch **89 % #** und viele parallele/restliche Pollution-Labels → Modell und Log sprechen noch nicht dieselbe „Sprache“.
- **Noised:** Keine Metrik — ohne α-Netz keine Replay-Basis.

**Bezug Footprint:** Viele **#**-Paare im cleaned-Footprint bedeuten: α sieht keine Kante, der Log enthält aber indirekte Pfade → **Replay bricht ab** → Fitness sinkt.

### Precision (wie spezifisch ist das Modell für den Log?)

- **Clean (0,09) — sehr niedrig:** Das α-Netz erlaubt **viel Verhalten**, das im Log selten/nie vorkommt (untergeneralisierend in der Struktur, übergeneralisierend im Verhalten). Passt zu vielen **||**- und multiplen Endpfaden: das Netz „ratet“ Nebenläufigkeit, die im Log nicht strikt parallel ist.
- **Cleaned (0,26) — höher:** Das größere Modell mit 100 Transitionen ist **restriktiver** — weniger Spurious Traces im Replay-Sinn. Das ist **kein Qualitätsgewinn per se**: ein großes, fragmentiertes Modell kann precision erhöhen, während fitness sinkt (Trade-off).
- **Änderung clean → cleaned:** Precision steigt, Fitness fällt — typisch für **überangepasste/strukturell falsche** Modelle nach unvollständiger Bereinigung.

### Simplicity (strukturelle Einfachheit)

PM4Py: `simplicity_petri_net` (u. a. bezogen auf Places/Transitions/Arcs).

- **Clean (0,53):** Wenige Places/Transitions — direkt aus kompaktem Footprint (26 Aktivitäten).
- **Cleaned (0,41):** Mehr Places (43), Transitions (100), Arcs (248) — Footprint-Matrix 100×100 mit mehr **→**/**||**, aber überwiegend **#** → α baut trotzdem ein **komplexes** Netz.
- **Noised:** Hypothetisch extrem niedrig bei durchführbarem α (tausende Transitionen).

### Generalization (wie gut generalisiert das Modell über den Log?)

- **Clean (0,98) — sehr hoch:** Das kleine α-Netz deckt die **Varianz im Log** in der TBR-Generalization-Metrik ab — konsistent mit niedriger Precision („das Modell erklärt viel, aber zu viel“).
- **Cleaned (0,74):** Sinkt deutlich — das größere, aus Rest-Noise gebaute Modell passt **weniger einheitlich** zu allen Traces; mehr modell-spezifische Struktur, weniger „eine einfache Story für alle Fälle“.

### Konkrete Footprint-Zellen: clean → cleaned

Die Metrikänderungen lassen sich an **einzelnen Zellen** der Footprint-Matrizen festmachen. Verglichen werden die 26 in beiden Logs gemeinsamen Aktivitäten (`outputs/clean/alpha_footprint.csv` vs. `outputs/cleaned/alpha_footprint.csv`; DF-Richtungen aus `alpha_directly_follows.json`). Insgesamt ändern sich darunter **u. a.** 4 Zellen von **→** zu **#**, 42 von **#** zu **→**, sowie 32 von **→** zu **\|\|**.

#### Zelle A — `(O_Returned, O_Create Offer)`: **→** (clean) → **#** (cleaned) ⇒ **Fitness ↓**

- **Beleg DF:** clean enthält \((O\_Returned, O\_Create\_Offer) \in DF(L)\); in cleaned ist **keine** Richtung mehr in \(DF(L)\) (\(\#\)).
- **Wirkung:** Im clean-α-Netz erzeugt diese Kausalität ein verbindendes Place; Spuren mit der Teilsequenz `O_Returned` → `O_Create Offer` sind replaybar. Im cleaned-Netz fehlt dieser Pfad — Recovery hat die Teilsequenz fragmentiert/aufgelöst. Cases, die das Verhalten dennoch enthalten, erzeugen beim Token-Based Replay **fehlende/übrige Tokens** → **Fitness sinkt** (0,40 → 0,25).

#### Zelle B — `(A_Cancelled, O_Create Offer)`: **#** (clean) → **→** (cleaned) ⇒ **Precision ↑**

- **Beleg DF:** clean hat in **keiner** Richtung ein DF-Paar (\(\#\)); cleaned hat **neu** \((A\_Cancelled, O\_Create\_Offer) \in DF(L)\) (\(\rightarrow\)).
- **Wirkung:** Die neue Kausalität fügt im cleaned-Netz ein zusätzliches Place mit gerichteter Ordnung ein. Das **schränkt** das erlaubte Verhalten ein (das Netz „erlaubt weniger frei kombinierbares Spiel“ als das sehr lockere clean-Netz) → **Precision steigt** (0,09 → 0,26). Da diese Kante aber aus Recovery-Artefakten stammt, ist der Precision-Gewinn **strukturell, nicht semantisch** sinnvoll.

#### Zelle C — `(A_Create Application, A_Concept)`: **→** (clean) → **\|\|** (cleaned) ⇒ **Simplicity ↓ / Generalization ↓**

- **Beleg DF:** clean hat nur \((A\_Create\_Application, A\_Concept) \in DF(L)\) (Vorwärts, also \(\rightarrow\)); cleaned hat **zusätzlich** die Rückrichtung \((A\_Concept, A\_Create\_Application) \in DF(L)\) → daraus wird \(\parallel\).
- **Wirkung:** Aus einer klaren Start-Sequenz wird **Schein-Nebenläufigkeit**. Der α-Miner baut für \(\parallel\) keine ordnende Place-Struktur, sondern lässt **beide Reihenfolgen** zu — Verhalten, das real kaum auftritt. Das vergrößert/verkompliziert das Netz (43 Places, 248 Arcs) → **Simplicity sinkt**, und das Modell passt weniger einheitlich zu allen Spuren → **Generalization sinkt** (0,98 → 0,74).

### Zusammenfassung der Metrik-Dimensionen

| Dimension | clean → cleaned | Hauptursache (Footprint + α-Limits) | Beleg-Zelle |
|-----------|-----------------|-------------------------------------|-------------|
| Fitness ↓ | 0,40 → 0,25 | Kausale Kante verschwindet → Pfad im Netz fehlt | A: `(O_Returned, O_Create Offer)` → → # |
| Precision ↑ | 0,09 → 0,26 | Neue Kausalität schränkt Verhalten ein | B: `(A_Cancelled, O_Create Offer)` # → → |
| Simplicity ↓ | 0,53 → 0,41 | Schein-Parallelität bläht Netz auf | C: `(A_Create Application, A_Concept)` → → ∥ |
| Generalization ↓ | 0,98 → 0,74 | Heterogeneres Log, künstliche Nebenläufigkeit | C (s. o.) |
|-----------|-----------------|-------------------------------------|
| Fitness ↓ | 0,40 → 0,25 | Mehr Labels, **#**-Dominanz, viele Starts/Ends |
| Precision ↑ | 0,09 → 0,26 | Größeres Modell, weniger erlaubtes „Extraspiel“ |
| Simplicity ↓ | 0,53 → 0,41 | \|T_L\|, Places, Arcs gestiegen |
| Generalization ↓ | 0,98 → 0,74 | Heterogeneres Log nach Recovery |

**Noised:** Konformitätsmetriken entfallen; der Footprint (99,8 % **#**) zeigt bereits, dass **keine verlässliche α-Modellierung** möglich ist — das ist die zentrale Aussage für das polluted Log.

---

## Schlussfolgerungen

1. **Datenqualität und Alphabet:** Pollution treibt \|T_L\| von 26 auf 2 594 — α ist für noised **weder praktisch noch methodisch** geeignet. Footprint-Analyse allein genügt, um den Zusammenbruch der log-basierten Ordnung zu zeigen.

2. **Recovery ≠ clean:** `cleaned` verbessert die Footprint-Dimension gegenüber noised, erreicht aber nicht die Struktur von clean (100 Aktivitäten, 25/39 Starts/Ends). α produziert ein Netz, das **kein Workflow Net** im strengen Sinn ist.

3. **α-Algorithmus-Limitationen** erklären die Metriken besser als „schlechte Implementierung“:
   - nur **direkte** Folgebeziehungen (Footprint **#** für indirekte Pfade),
   - Probleme mit **Mehrfach-Start/Ende** und **Schleifen**,
   - **Label-Noise** als scheinbar neue Aktivitäten.

4. **Empfehlung für die Abgabe:** clean und cleaned vollständig dokumentieren (Footprint, PNML/PNG, Metriktabelle); noised mit Footprint-Statistik und **begründetem Auslassen** von (b)/(c) — das entspricht der Aufgabenintention („hält das Modell stand, wenn die Datenqualität sinkt?“ → **nein**).

---

## Artefakte (Auszug)

```
notebooks/milestone2/outputs/
├── clean/    alpha_footprint.csv, alpha_footprint_matrix_all_activities.png, alpha_petri_net.png, alpha_petri_net.pnml, alpha_example_traces_pair0.json
├── noised/   alpha_footprint.csv, alpha_footprint_matrix_top30_activities.png, alpha_footprint_matrix_complete_no_labels.png
└── cleaned/  alpha_footprint.csv, alpha_footprint_matrix_all_activities.png, alpha_petri_net.png, alpha_petri_net.pnml
```

*Erstellt auf Basis des Notebook-Laufs und der exportierten Outputs.*
