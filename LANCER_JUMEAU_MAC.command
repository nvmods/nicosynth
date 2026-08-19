#!/bin/bash

PORT=8765
HOST="127.0.0.1"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [ -f "$SCRIPT_DIR/index.html" ]; then
    WEB_DIR="$SCRIPT_DIR"
elif [ -f "$SCRIPT_DIR/jumeau_numerique/index.html" ]; then
    WEB_DIR="$SCRIPT_DIR/jumeau_numerique"
else
    echo
    echo "ERREUR : index.html introuvable."
    echo
    echo "Place LANCER_JUMEAU_MAC.command :"
    echo "  - soit dans le dossier jumeau_numerique"
    echo "  - soit à la racine du projet contenant jumeau_numerique/"
    echo
    read -r -p "Appuie sur Entrée pour fermer..."
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo
    echo "ERREUR : python3 n'est pas installé ou n'est pas dans le PATH."
    echo
    echo "Le jumeau peut aussi être lancé avec n'importe quel serveur HTTP local."
    echo
    read -r -p "Appuie sur Entrée pour fermer..."
    exit 1
fi

URL="http://${HOST}:${PORT}/"

echo "============================================================"
echo "  SYNTHÉ V4 - JUMEAU NUMÉRIQUE"
echo "============================================================"
echo
echo "Dossier : $WEB_DIR"
echo "Adresse : $URL"
echo
echo "Le serveur reste actif tant que cette fenêtre Terminal reste ouverte."
echo "Pour l'arrêter : Ctrl+C ou ferme cette fenêtre."
echo

cd "$WEB_DIR" || exit 1

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Le port $PORT est déjà utilisé."
    echo "Ouverture de $URL dans le navigateur."
    open "$URL"
    echo
    read -r -p "Appuie sur Entrée pour fermer..."
    exit 0
fi

(
    sleep 1
    open "$URL"
) &

python3 -m http.server "$PORT" --bind "$HOST"
