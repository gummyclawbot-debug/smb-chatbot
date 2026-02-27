#!/usr/bin/env python3
"""Launch the SMB Chatbot server."""
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(__file__))

from app.server import main

if __name__ == "__main__":
    main()
