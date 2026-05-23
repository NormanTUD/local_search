#!/bin/bash
set -e

echo "============================================"
echo "  LocalSearch - Lokale Suchmaschine"
echo "  http://localhost:1166/?param=%s"
echo "============================================"
echo ""

cd "$(dirname "$0")"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker ist nicht installiert!"
    echo "Installiere Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if docker compose is available
if docker compose version &> /dev/null 2>&1; then
    COMPOSE_CMD="docker compose"
elif command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker-compose"
else
    echo "ERROR: Docker Compose ist nicht installiert!"
    exit 1
fi

echo "[1/3] Stoppe alte Container (falls vorhanden)..."
$COMPOSE_CMD down 2>/dev/null || true

echo "[2/3] Baue und starte Container..."
$COMPOSE_CMD up --build -d

echo "[3/3] Warte auf Services..."
sleep 5

# Health check
echo ""
echo "Pruefe Services..."

if curl -s -o /dev/null -w "%{http_code}" http://localhost:1166/ | grep -q "200"; then
    echo "  Frontend:  OK (http://localhost:1166)"
else
    echo "  Frontend:  Startet noch... (http://localhost:1166)"
fi

if curl -s -o /dev/null -w "%{http_code}" http://localhost:8888/ | grep -q "200"; then
    echo "  SearXNG:   OK (http://localhost:8888)"
else
    echo "  SearXNG:   Startet noch... (http://localhost:8888)"
fi

echo ""
echo "============================================"
echo "  FERTIG! Oeffne im Browser:"
echo ""
echo "  Suche:    http://localhost:1166/?param=%s"
echo "  LaTeX:    http://localhost:1166/latex"
echo "  Plotter:  http://localhost:1166/plot"
echo "  Filter:   http://localhost:1166/filters"
echo "  SearXNG:  http://localhost:8888"
echo ""
echo "  Als Browser-Suchmaschine:"
echo "  http://localhost:1166/?param=%s"
echo "============================================"
echo ""
echo "Logs anzeigen: $COMPOSE_CMD logs -f"
echo "Stoppen:       $COMPOSE_CMD down"
