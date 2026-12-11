#!/usr/bin/env python3

import re
import sys
from pathlib import Path

# ----設定----
PROJECCT_DIR = Path(__file__).resolve().parent.parent # スクリプト自身のパス
CONTENT_DIR = PROJECT_DIR / "Content" # Contentディレクトリ"
OUTPUT_FILE = PROJECT_DIR / "Source" / "kojin" / "Public" / "Assets" / "GameAssetPath.h" # 書き込むファイル

ROOT_NAMESPACE = "Asset"

MAX_NAMESPACE_DEPTH = 1 # 最大のネームスペースの深さ

# 統合したアセットにフォルダ名の接頭辞を付けるか
# False : アセット名のまま。同名が衝突した時だけ接頭辞を付ける
# True  : 常に付ける。衝突せず、名前も安定する
PREFIX_ON_FLATTEN = False

DIGIT_PREFIX = "N" # 数字で始まる名前の前に付ける接頭辞

#走査しないフォルダ名
EXCLUDE_DIR_NAMES = {
    "Developers",
    "Collections",
    "__ExternalActors__",
    "__ExternalObjects__",
    "Textures",
}

#除外するアセット名の末尾
EXCLUDE_PREFIXES = ("ABP_", "BP_", "WBP_")

IDENTIFIER = r"[a-zA-Z_][a-zA-Z0-9_]*" # C++の識別子の正規表現

# C++の予約語
# classとかnewなどの予約語は、アセット名として使えないので、接頭辞を付ける必要がある
CPP_KEYWORDS = set(
    "alignas alignof and auto bool break case catch char class const continue "
    "default delete do double else enum explicit extern false float for friend "
    "goto if inline int long mutable namespace new nullptr operator private "
    "protected public register return short signed sizeof static struct switch "
    "template this throw true try typedef typename union unsigned using virtual "
    "void volatile while".split()
)

skipped = [] # 変換できずに飛ばした名前
renamed = [] # 名前を変更した記録

def to_identifier(name):
    """C++の識別子に変換する"""
    if (IDENTIFIER.fullmatch(name)):
        ident = name
    else:
        ident = re.sub(r"[^a-zA-Z0-9_]", "_", name) # 記号をアンダースコアに置換
        ident = re.sub(r"_+", "_", ident) # 連続するアンダースコアを1つにまとめる
        ident = ident.lstrip("_") # 先頭のアンダースコアを削除

        if ident == "":
            return None

    if (ident[0].isdigit()):
        ident = DIGIT_PREFIX + ident # 数字で始まる名前の前に接頭辞を付ける

    if (ident in CPP_KEYWORDS):
        ident += "_" # C++の予約語の場合は末尾にアンダースコアを付ける

    return ident

def unique_name(name, taken):
    """変換後の名前が衝突しないようにする"""

    candidate = name
    n = 2

    while candidate in taken:
       candidate = f"{name}_{n}"
       n += 1
    return candidate 

def build_tree(directory, path):
    node = {"dirs": {}, "assets": {}} # ディレクトリとアセットの辞書を作る(dirs: ディレクトリ名, assets: アセット名)

    # directory.iterdir()は、指定したディレクトリ内のすべてのファイルとディレクトリを返す
    # sorted(key=lambda p: p.name.lower)で、名前を小文字にしてソートする(並び順を固定するため)
    for entry in sorted(directory.iterdir(), key = lambda p: p.name.lower()):
        if entry.is_dir():
            if entry.name in EXCLUDE_DIR_NAMES:
                continue
            node["dirs"][entry.name] = build_tree(entry, path + [entry.name]) # 再帰的に呼び出す
        elif entry.is_file():
            if entry.suffix.lower() in (".uasset", ".umap"):
                if entry.stem.startswith(EXCLUDE_PREFIXES):
                    continue
                node["assets"][entry.stem] = path + [entry.stem] # アセット名とパスを保存する