"""Ferramentas locais do Panorama Bíblico (servidor e verificador)."""

from pathlib import Path

# Raiz do site: a pasta que contém index.html, assets/ e livros/.
SITE_ROOT = Path(__file__).resolve().parents[2]
