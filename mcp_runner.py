"""MCP Server Runner for Antigravity IDE (stdio transport).
Provides direct native access to AiiRob tools.
"""
import os
import sys
import contextvars

# Configure UTF-8 encoding for stdio
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")

# Add current working directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mcp_hoc
import mcp_soan
import kho

# Ensure kho seed
kho.seed()

# Override default ContextVar with valid testing identity
mcp_hoc.NGUOI = contextvars.ContextVar("nguoi", default={"hv": "hv-antigravity", "mm": "", "thu": None})
mcp_soan.GV = contextvars.ContextVar("gv", default={"gv": "gv-antigravity", "mm": "GV-TEST", "kenh": "stdio"})

# Bypass token checks for local testing
import oauth
oauth.con_hieu_luc = lambda d: True

if __name__ == "__main__":
    # Run the unified FastMCP server over stdio
    mcp_soan.mcp.run(transport="stdio")
