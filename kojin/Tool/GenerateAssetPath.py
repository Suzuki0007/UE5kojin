#!/usr/bin/env python3

import re
import sys
from pathlib import Path

# ----設定----
PROJECCT_DIR = Path(__file__).resolve().parent.parent # スクリプト自身のパス
CONTENT_DIR = PROJECT / "Content" # Contentディレクトリ"