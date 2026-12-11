#!/bin/bash
cd "$(dirname "$0")"
if ! command -v node >/dev/null 2>&1; then
  echo ""
  echo "Node.js is not installed. Download the LTS version from https://nodejs.org"
  echo "Install it, then double-click this file again."
  read -p "Press Enter to close..."
  exit 1
fi
echo "Installing (first time takes a few minutes)..."
npm install --omit=optional || { echo "Install failed. Check internet."; read -p "Press Enter..."; exit 1; }
echo "Building the Mac app..."
CSC_IDENTITY_AUTO_DISCOVERY=false npm run dist:mac || { echo "Build failed."; read -p "Press Enter..."; exit 1; }
echo ""
echo "DONE! Your Mac app (.dmg) is in the dist folder."
open dist
read -p "Press Enter to close..."
