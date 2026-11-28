"""Owned scratch root for sandbox sockets and temporary test folders.

Override with BANK_AGENT_SCRATCH; the default is ~/scratch/bank-ai-agent-runtime/build-loop.
"""
import os
from pathlib import Path


def scratch_root():
    value=os.environ.get('BANK_AGENT_SCRATCH')
    return Path(value).expanduser() if value else Path.home()/'scratch/bank-ai-agent-runtime/build-loop'
