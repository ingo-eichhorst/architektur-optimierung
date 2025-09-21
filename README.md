# LQN Performance Simulation Tool

Ein Python-basiertes Tool zur Visualisierung von gerichteten azyklischen Graphen (DAGs) und Simulation ihrer Performance mit Layered Queueing Network (LQN) Methoden und Mean Value Analysis (MVA).

## Features

- **DAG-Visualisierung**: Darstellung der Netzwerktopologie mit hierarchischem Layout
- **LQN-Simulation**: Performance-Analyse mit Mean Value Analysis und M/M/c Warteschlangenmodellen
- **Performance-Heatmaps**: Visuelle Darstellung von Auslastung und Antwortzeit-Engpässen
- **Detaillierte Berichte**: Umfassende Analyse mit Performance-Metriken und Optimierungsempfehlungen
- **Pure Python**: Keine externen LQN-Solver-Abhängigkeiten erforderlich

## Voraussetzungen

- Python 3.9+
- Abhängigkeiten: `networkx`, `matplotlib`, `numpy`, `seaborn`

## Installation

Installation der Abhängigkeiten mit uv (empfohlen):
```bash
uv add networkx matplotlib numpy seaborn
```

Oder mit pip:
```bash
pip install networkx matplotlib numpy seaborn
```

## Verwendung

### Grundlegende Verwendung

Simulation mit Visualisierungen ausführen:
```bash
uv run python performance_simulation.py dags/dag_01.json
```

### Nur-Bericht-Modus

Bericht ohne GUI-Visualisierungen generieren:
```bash
uv run python performance_simulation.py dags/dag_01.json --no-viz
```

### Kommandozeilen-Optionen

```bash
python performance_simulation.py [-h] [--no-viz] dag_file

Positionsargumente:
  dag_file    Pfad zur DAG-JSON-Datei

Optionen:
  -h, --help  Hilfenachricht anzeigen
  --no-viz    Visualisierung überspringen (nur Bericht)
```

## Eingabeformat

Das Tool akzeptiert DAG-Dateien im JSON-Format mit folgender Struktur:

```json
{
  "metadata": {
    "use_case": "Beschreibung des Systems"
  },
  "workload": {
    "arrival_rate_rps": 200,
    "think_time_ms": 0,
    "burstiness": { "cv": 2.0 }
  },
  "nodes": [
    {
      "id": "node_id",
      "name": "Node Name",
      "type": "service",
      "replicas": 3,
      "threads": 50,
      "processor": { "cpu_cores": 4, "mhz": 2800 },
      "service_demand_ms": { "mean": 15, "cv": 0.8 }
    }
  ],
  "edges": [
    {
      "from": "source_node",
      "to": "dest_node",
      "type": "sync_call",
      "visit_ratio": 1.0
    }
  ]
}
```

## Ausgabe

### Performance-Bericht

Das Tool generiert einen umfassenden Bericht mit:

- **Systemübersicht**: Ankunftsrate, End-to-End-Latenz, Durchsatz
- **Engpass-Analyse**: Knoten mit hoher Auslastung oder Antwortzeiten
- **Detaillierte Knoten-Metriken**: Auslastung, Verweilzeit, Warteschlangenlänge für jeden Knoten
- **Performance-Empfehlungen**: Umsetzbare Optimierungsvorschläge

### Visualisierungen

1. **DAG-Struktur**: Netzwerktopologie mit farbkodierten Knotentypen
2. **Performance-Heatmaps**:
   - Auslastungs-Heatmap (roter Gradient)
   - Verweilzeit-Heatmap (blauer Gradient)

## Beispiel-Ausgabe

```
============================================================
LQN PERFORMANCE SIMULATION REPORT
============================================================

SYSTEMÜBERSICHT:
  Ankunftsrate: 200,0 Anfragen/Sekunde
  End-to-End-Latenz: 95,65 ms
  Gesamtdurchsatz: 200,0 Anfragen/Sekunde
  Anzahl Knoten: 11

ENGPASS-ANALYSE:
  ⚠️  External LLM API (external_llm):
      Auslastung: 90,0%
      Verweilzeit: 429,11 ms
      Server: 50

DETAILLIERTE KNOTEN-METRIKEN:
------------------------------------------------------------
Knoten               Typ         Auslast%  VerweilZeit(ms)  Server
------------------------------------------------------------
External LLM API     external_service   90,0%     429,11      50
Cache Decision       decision        10,0%       0,56       1
Workflow Engine      service          2,0%      15,00     150
...

PERFORMANCE-EMPFEHLUNGEN:
  • 'External LLM API' skalieren - hohe Auslastung (90,0%)
  • 'External LLM API' optimieren - hohe Antwortzeit (429,1ms)
  • Caching für externen Service 'External LLM API' erwägen
============================================================
```

## Knotentypen

Das Tool unterstützt verschiedene Knotentypen mit entsprechender Farbkodierung:

- **client**: Hellblau - Client-Anwendungen
- **api_gateway**: Orange - API-Gateways und Load Balancer
- **service/function**: Hellgrün - Microservices und Funktionen
- **db**: Rosa - Datenbanksysteme
- **cache**: Gelb - Caching-Layer
- **external_service**: Rot - Externe APIs und Services
- **message_broker**: Grau - Message Queues und Broker

## Algorithmus-Details

### Mean Value Analysis (MVA)

Die Simulation verwendet Approximate Mean Value Analysis mit M/M/c Warteschlangenmodellen:

1. **Besuchshäufigkeits-Berechnung**: Berechnet, wie oft jeder Knoten pro Anfrage besucht wird
2. **M/M/c Simulation**: Modelliert jeden Knoten als Multi-Server-Warteschlange
3. **Performance-Metriken**: Berechnet Verweilzeit, Auslastung und Warteschlangenlänge
4. **Engpass-Identifikation**: Identifiziert Knoten mit hoher Auslastung (>70%)

### Wichtige Formeln

- **Auslastung**: ρ = λ/(c·μ) wobei λ die Ankunftsrate, c die Server-Anzahl, μ die Service-Rate ist
- **Verweilzeit**: R = W + S wobei W die Wartezeit, S die Service-Zeit ist
- **Warteschlangenlänge**: L = λ·R (Little's Law)

## Verfügbare DAG-Dateien

Im `dags/` Verzeichnis:

- `dag_00.json`: Grundlegendes Test-Szenario
- `dag_01.json`: Microservices-Workflow mit externer KI (11 Knoten)
- `dag_01_v2.json`: Erweiterter Microservices-Workflow
- `dag_02.json`: AWS Lambda-basierte Serverless-Architektur (12 Knoten)
- `dag_02_v2.json`: Erweiterte Serverless-Architektur
- `dag_02_v3.json`: Fortgeschrittene Serverless-Architektur
- `dag_03.json`: Zusätzliches Test-Szenario
- `dag_04.json`: Zusätzliches Test-Szenario

## Fehlerbehebung

### Fehlende Abhängigkeiten
Bei `ModuleNotFoundError` Abhängigkeiten installieren:
```bash
uv add networkx matplotlib numpy seaborn
```

### Visualisierungs-Probleme
In headless-Umgebungen `--no-viz` Flag verwenden:
```bash
python performance_simulation.py dags/dag_01.json --no-viz
```

### Große Graphen
Bei großen DAGs fällt das Tool automatisch auf einfachere Layouts zurück, wenn hierarchische Positionierung fehlschlägt.

## Performance-Hinweise

- Das Tool verarbeitet Systeme mit bis zu ~50 Knoten effizient
- M/M/c Approximation bietet gute Genauigkeit für die meisten verteilten Systeme
- Ergebnisse sind am genauesten für Systeme ohne signifikante Variabilität in Service-Zeiten