import ast
import os
import string
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from expertball import actions, config as cfg, i18n  # noqa: E402

PACKAGE = os.path.join(ROOT, "expertball")
SAME_IN_ITALIAN = {"Esc", "Mouse", "Multimedia", "Volume", "Volume +", "Volume −"}


def functions():
    for name in sorted(os.listdir(PACKAGE)):
        if name.endswith(".py") and name != "i18n.py":
            with open(os.path.join(PACKAGE, name), encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    yield name, node


def translated_calls(node):
    return [n for n in ast.walk(node) if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name) and n.func.id == "_"]


def used_texts():
    texts = {n.args[0].value for _file, f in functions() for n in translated_calls(f)
             if isinstance(n.args[0], ast.Constant)}
    for category, items in actions.CATALOG:
        texts |= {category} | {label for label, _action in items}
    return texts | set(actions.RING_LABELS.values())


def test_every_text_has_an_italian_translation():
    assert used_texts() - set(i18n.ITALIAN) - SAME_IN_ITALIAN == set()


def test_placeholders_match():
    def fields(text):
        return sorted(f[1:] for f in string.Formatter().parse(text) if f[1])
    for english, italian in i18n.ITALIAN.items():
        assert fields(english) == fields(italian), english


def test_translation_function_is_never_shadowed():
    for name, function in functions():
        stored = any(isinstance(n, ast.Name) and n.id == "_" and isinstance(n.ctx, ast.Store)
                     for n in ast.walk(function))
        assert not (stored and translated_calls(function)), (name, function.name)


def test_language_setting():
    old = cfg.default_config()
    del old["language"]         # written by version 0.1
    assert cfg.normalize(old)["language"] == "en"
    with pytest.raises(cfg.ConfigError):
        cfg.normalize({"language": "xx"})
    try:
        i18n.set_language("it")
        assert actions.describe({"type": "drag_lock"}) == "Blocco trascinamento"
    finally:
        i18n.set_language("en")
    assert actions.describe({"type": "drag_lock"}) == "Drag lock"
