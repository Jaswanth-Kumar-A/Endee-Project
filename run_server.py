#!/usr/bin/env python
"""
Direct server runner for RAG Agent API
"""
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Set environment for better Windows support
os.environ['PYTHONUNBUFFERED'] = '1'

from api.main import app, _initialize_system

# Initialize system before starting server
print("[*] Initializing RAG Agent System...")
try:
    _initialize_system()
    print("[+] System initialized. Starting server...")
except Exception as e:
    print(f"[!] Initialization error: {e}")
    sys.exit(1)

import uvicorn

if __name__ == "__main__":
    try:
        uvicorn.run(
            app,
            host="127.0.0.1",
            port=8000,
            log_level="warning"
        )
    except KeyboardInterrupt:
        print("\n[+] Server stopped")
    except Exception as e:
        print(f"[!] Error: {e}")
        sys.exit(1)
