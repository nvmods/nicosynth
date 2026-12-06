#!/usr/bin/env bash
cd "$(dirname "$0")/jumeau_numerique" || exit 1
exec python3 lancer_local.py
