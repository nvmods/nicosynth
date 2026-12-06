#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Répare et valide les schémas KiCad générés par la V4.4.3.

Le bug corrigé vient de KiUtils 1.4.8 : Symbol.to_sexpr() ajoute déjà
``_<unit>_<style>`` à ``entryName``. L'ancien générateur lui passait pourtant
un nom déjà suffixé, ce qui produisait ``R_0_1_0_1`` et KiCad 9 refusait le
fichier.

Ce script sert de garde-fou après génération et peut également remettre en
forme les schémas générés avec l'ancienne version grâce à ``--repair``.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Union

Atom = str
Node = list[Union[Atom, "Node"]]

# Base_0_1_0_1 -> Base_0_1 ; Base_1_1_1_1 -> Base_1_1
_DUPLICATE_UNIT_STYLE = re.compile(
    r'(?P<quote>\")(?P<base>[^\"\r\n]+)_(?P<unit>[0-9]+)_(?P<style>[12])_(?P=unit)_(?P=style)(?P=quote)'
)
_VALID_UNIT_NAME = re.compile(r"^(?P<base>.+)_(?P<unit>[0-9]+)_(?P<style>[12])$")
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


class ParseError(RuntimeError):
    pass


def tokenize(text: str) -> Iterator[str]:
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if c in "()":
            yield c
            i += 1
            continue
        if c == '"':
            i += 1
            chars: list[str] = []
            while i < n:
                c = text[i]
                if c == "\\":
                    if i + 1 >= n:
                        raise ParseError("échappement incomplet dans une chaîne")
                    chars.append(text[i + 1])
                    i += 2
                    continue
                if c == '"':
                    i += 1
                    break
                chars.append(c)
                i += 1
            else:
                raise ParseError("chaîne non terminée")
            yield "\0" + "".join(chars)  # marque les chaînes sans perdre leur valeur
            continue
        start = i
        while i < n and not text[i].isspace() and text[i] not in "()":
            i += 1
        yield text[start:i]


def parse(text: str) -> Node:
    stack: list[Node] = []
    root: Node | None = None
    for token in tokenize(text):
        if token == "(":
            node: Node = []
            if stack:
                stack[-1].append(node)
            elif root is not None:
                raise ParseError("plusieurs expressions racines")
            else:
                root = node
            stack.append(node)
        elif token == ")":
            if not stack:
                raise ParseError("parenthèse fermante sans ouverture")
            stack.pop()
        else:
            if not stack:
                raise ParseError(f"atome hors expression: {token!r}")
            stack[-1].append(token)
    if stack:
        raise ParseError(f"{len(stack)} parenthèse(s) non fermée(s)")
    if root is None:
        raise ParseError("fichier vide")
    return root


def sval(value: object) -> str | None:
    if isinstance(value, str) and value.startswith("\0"):
        return value[1:]
    return None


def head(node: object) -> str | None:
    if not isinstance(node, list) or not node:
        return None
    first = node[0]
    return first if isinstance(first, str) and not first.startswith("\0") else None


def direct(node: Node, keyword: str) -> list[Node]:
    return [x for x in node if isinstance(x, list) and head(x) == keyword]


def recursive(node: Node, keyword: str) -> Iterator[Node]:
    for item in node:
        if isinstance(item, list):
            if head(item) == keyword:
                yield item
            yield from recursive(item, keyword)


def repair_text(text: str) -> tuple[str, int]:
    text, count = _DUPLICATE_UNIT_STYLE.subn(
        lambda m: f'"{m.group("base")}_{m.group("unit")}_{m.group("style")}"', text
    )
    text = re.sub(r"\(generator [^)]+\)", "(generator synthe_v4_4_3_kicad9_generator)", text, count=1)
    text = text.replace('V4.4.1', 'V4.4.3').replace('V4.4.2', 'V4.4.3')
    return text, count


@dataclass
class Result:
    path: Path
    symbols: int
    instances: int
    unit_symbols: int
    errors: list[str]


def validate_file(path: Path) -> Result:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    try:
        root = parse(text)
    except ParseError as exc:
        return Result(path, 0, 0, 0, [f"S-expression invalide: {exc}"])

    if head(root) != "kicad_sch":
        errors.append("racine différente de kicad_sch")

    libs_sections = direct(root, "lib_symbols")
    if len(libs_sections) != 1:
        errors.append(f"{len(libs_sections)} section(s) lib_symbols, attendu 1")
        return Result(path, 0, 0, 0, errors)

    lib_ids: set[str] = set()
    unit_count = 0
    for lib in direct(libs_sections[0], "symbol"):
        lib_id = sval(lib[1]) if len(lib) > 1 else None
        if not lib_id or ":" not in lib_id:
            errors.append(f"lib_symbol sans identifiant valide: {lib_id!r}")
            continue
        if lib_id in lib_ids:
            errors.append(f"lib_symbol dupliqué: {lib_id}")
        lib_ids.add(lib_id)
        base = lib_id.split(":", 1)[1]
        seen_units: set[tuple[int, int]] = set()
        for child in direct(lib, "symbol"):
            unit_name = sval(child[1]) if len(child) > 1 else None
            match = _VALID_UNIT_NAME.match(unit_name or "")
            if not match:
                errors.append(f"nom d'unité invalide dans {lib_id}: {unit_name!r}")
                continue
            if match.group("base") != base:
                errors.append(f"base d'unité incohérente dans {lib_id}: {unit_name}")
            key = (int(match.group("unit")), int(match.group("style")))
            if key in seen_units:
                errors.append(f"unité/style dupliqué dans {lib_id}: {key}")
            seen_units.add(key)
            unit_count += 1
        if (0, 1) not in seen_units or (1, 1) not in seen_units:
            errors.append(f"{lib_id}: unités graphiques 0_1 et 1_1 attendues")

    placed = direct(root, "symbol")
    placed_ids: list[str] = []
    placed_uuids: list[str] = []
    for sym in placed:
        lib_id_nodes = direct(sym, "lib_id")
        uuid_nodes = direct(sym, "uuid")
        lib_id = sval(lib_id_nodes[0][1]) if lib_id_nodes and len(lib_id_nodes[0]) > 1 else None
        uuid = uuid_nodes[0][1] if uuid_nodes and len(uuid_nodes[0]) > 1 else None
        if not lib_id:
            errors.append("symbole placé sans lib_id")
        else:
            placed_ids.append(lib_id)
            if lib_id not in lib_ids:
                errors.append(f"lib_id placé absent de lib_symbols: {lib_id}")
        if not isinstance(uuid, str) or uuid.startswith("\0") or not _UUID.match(uuid):
            errors.append(f"UUID de symbole invalide: {uuid!r}")
        else:
            placed_uuids.append(uuid)
    if len(placed_uuids) != len(set(placed_uuids)):
        errors.append("UUID de symboles placés dupliqués")

    inst_sections = direct(root, "symbol_instances")
    instance_paths: list[str] = []
    if len(inst_sections) != 1:
        errors.append(f"{len(inst_sections)} section(s) symbol_instances, attendu 1")
    else:
        for item in direct(inst_sections[0], "path"):
            value = sval(item[1]) if len(item) > 1 else None
            if value:
                instance_paths.append(value.lstrip("/"))
        missing = set(placed_uuids) - set(instance_paths)
        extra = set(instance_paths) - set(placed_uuids)
        if missing:
            errors.append(f"{len(missing)} instance(s) manquante(s)")
        if extra:
            errors.append(f"{len(extra)} instance(s) orpheline(s)")

    # Détection textuelle explicite du bug d'origine.
    bad = _DUPLICATE_UNIT_STYLE.findall(text)
    if bad:
        errors.append(f"{len(bad)} suffixe(s) unité/style doublé(s)")

    return Result(path, len(lib_ids), len(placed), unit_count, errors)


def check_generator(generator_dir: Path) -> list[str]:
    errors: list[str] = []
    source = (generator_dir / "kigen.py").read_text(encoding="utf-8")
    if 'entryName="%s_0_1" % name' in source or 'entryName="%s_1_1" % name' in source:
        errors.append("kigen.py contient encore un entryName pré-suffixé")
    if 'patchcore_v45' not in source:
        errors.append("identifiant du générateur RC1 absent")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    files = sorted((root / "kicad").glob("**/*.kicad_sch"))
    if not files:
        print("ERREUR: aucun .kicad_sch trouvé", file=sys.stderr)
        return 2

    repaired_total = 0
    if args.repair:
        for path in files:
            original = path.read_text(encoding="utf-8")
            fixed, count = repair_text(original)
            if fixed != original:
                path.write_text(fixed, encoding="utf-8", newline="\n")
            repaired_total += count

    all_errors = check_generator(root / "generateurs")
    results = [validate_file(path) for path in files]
    for result in results:
        rel = result.path.relative_to(root)
        state = "OK" if not result.errors else "ECHEC"
        print(f"{state:5} {rel}: {result.symbols} bibliothèques, "
              f"{result.instances} symboles, {result.unit_symbols} unités")
        for error in result.errors:
            print(f"      - {error}")
        all_errors.extend(f"{rel}: {e}" for e in result.errors)

    print(f"\nSchémas contrôlés : {len(files)}")
    if args.repair:
        print(f"Suffixes doublés réparés : {repaired_total}")
    if all_errors:
        print(f"Erreurs : {len(all_errors)}")
        for error in all_errors:
            print(" -", error)
        return 1
    print("Validation structurelle KiCad V4.5-RC1 : RÉUSSIE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
