"""
tools/list_voices.py — print every Kokoro voice you can use.

Usage: python tools/list_voices.py
Prefix: a=American, b=British, z=Mandarin, j=Japanese, e=Spanish, h=Hindi, i=Italian, p=Portuguese;
        f=female, m=male.  e.g. am_michael = American male.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config

if __name__ == "__main__":
    for v in config.KOKORO_VOICES:
        print(v)
    print(f"\n{len(config.KOKORO_VOICES)} voices · default: {config.KOKORO_DEFAULT_VOICE}")
