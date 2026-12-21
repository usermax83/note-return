# SPDX-License-Identifier: Apache-2.0
"""Check the bundled tide-gauge proof and demonstrate isolated publishing errors."""

from copy import deepcopy
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


CASES = Path(__file__).resolve().parent / "cases"
X = "{http://www.w3.org/1999/xhtml}"


def difference(label, expected, actual):
    """Report the first differing character or sequence item, using zero-based positions."""
    if expected == actual:
        return
    position = next((i for i, (a, b) in enumerate(zip(expected, actual)) if a != b),
                    min(len(expected), len(actual)))
    wanted = expected[position:position + 1]
    found = actual[position:position + 1]
    raise ValueError(f"{label} at position {position}: expected {wanted!r}, got {found!r}")


def text_of(element):
    return "".join(element.itertext())


def mixed_content(element, proof=False):
    """Retain text slots, including space-only slots and tails, in document order."""
    events = []

    def visit(parent):
        if parent.text:
            events.append(("text", parent.text))
        for child in parent:
            if child.tag == (X + "a" if proof else "ref"):
                events.append(("call", child.get("id"), text_of(child)))
            elif child.tag == (X + "em" if proof else "em"):
                events.append(("start", "em"))
                visit(child)
                events.append(("end", "em"))
            else:
                raise ValueError(f"unexpected inline element {child.tag!r}")
            if child.tail:
                events.append(("text", child.tail))

    visit(element)
    return events


def check(source, proof):
    ids = {}
    for element in proof.iter():
        name = element.get("id")
        if name:
            if name in ids:
                raise ValueError(f"duplicate ID {name!r}")
            ids[name] = element

    if proof.tag != X + "html" or proof.get("lang") != "en" or proof.get(
        "{http://www.w3.org/XML/1998/namespace}lang"
    ) != "en":
        raise ValueError("missing XHTML language")
    title = proof.find(X + "head/" + X + "title")
    difference("title", source.get("title"), text_of(title) if title is not None else "")
    headings = list(proof.iter(X + "h1"))
    difference("heading", [source.get("title")], [text_of(h) for h in headings])

    paragraphs = source.findall("p")
    proof_paragraphs = list(proof.iter(X + "p"))
    difference("paragraph IDs", [p.get("id") for p in paragraphs],
               [p.get("id") for p in proof_paragraphs])
    for original, rendered in zip(paragraphs, proof_paragraphs):
        label = original.get("id")
        difference(f"{label} text", text_of(original), text_of(rendered))
        difference(f"{label} inline order", mixed_content(original),
                   mixed_content(rendered, proof=True))

    notes = source.findall("notes/note")
    calls = list(source.iter("ref"))
    lists = list(proof.iter(X + "ol"))
    if len(lists) != 1 or lists[0].attrib or any(item.tag != X + "li" for item in lists[0]):
        raise ValueError("expected one plain numbered note list")
    difference("note numbering", [n.get("id") for n in notes],
               [n.get("id") for n in lists[0]])
    expected_ids = [p.get("id") for p in paragraphs] + [c.get("id") for c in calls] + [
        n.get("id") for n in notes
    ]
    difference("ID inventory", sorted(expected_ids), sorted(ids))
    for call in calls:
        name = call.get("id")
        anchor = ids[name]
        if anchor.tag != X + "a" or anchor.get("role") != "doc-noteref":
            raise ValueError(f"{name} is not a note reference")
        difference(f"{name} forward target", "#" + call.get("note"), anchor.get("href", ""))

    for note in notes:
        name = note.get("id")
        item = ids[name]
        if item.tag != X + "li" or item.attrib != {"id": name, "role": "doc-endnote"}:
            raise ValueError(f"{name} is not an endnote")
        bodies = item.findall(X + "span[@class='note-text']")
        if len(bodies) != 1:
            raise ValueError(f"{name} needs one note body")
        difference(f"{name} body", text_of(note), text_of(bodies[0]))
        expected = ["#" + c.get("id") for c in calls if c.get("note") == name]
        links = item.findall(X + "a")
        if (list(item) != bodies + links or (item.text or "").strip()
                or any((child.tail or "").strip() for child in item)):
            raise ValueError(f"{name} has content outside the note and return links")
        if any(a.get("role") != "doc-backlink" or text_of(a) != "↩" for a in links):
            raise ValueError(f"{name} has an invalid return link")
        difference(f"{name} return targets", expected, [a.get("href", "") for a in links])
    all_links = list(proof.iter(X + "a"))
    expected_count = len(calls) * 2
    if len(all_links) != expected_count:
        raise ValueError(f"expected {expected_count} links, got {len(all_links)}")


def by_id(root, name):
    return next(element for element in root.iter() if element.get("id") == name)


def link_inventory(root):
    """A deliberately weak check. It ignores which link comes from which place."""
    ids = {element.get("id") for element in root.iter()}
    targets = sorted(a.get("href") for a in root.iter(X + "a"))
    if any(not t.startswith("#") or t[1:] not in ids for t in targets):
        raise ValueError("unresolved link")
    return targets


def demonstrate(source, proof):
    check(source, proof)
    print("PASS original proof")

    def wrong_backlink(root):
        by_id(root, "n1").findall(X + "a")[1].set("href", "#c2")
        by_id(root, "n2").find(X + "a").set("href", "#c3")

    def swapped_target(root):
        by_id(root, "c1").set("href", "#n2")
        by_id(root, "c2").set("href", "#n1")

    def lost_tail(root):
        by_id(root, "p1").findall(X + "em")[1].tail = None

    def lost_space(root):
        by_id(root, "p1").find(X + "em").tail = None

    def changed_space(root):
        by_id(root, "p1").find(X + "em").tail = "\u00a0"

    def lost_emphasis(root):
        p = by_id(root, "p1")
        em = p.find(X + "em")
        p.text += em.text + em.tail
        p.remove(em)

    def wrong_namespace(root):
        by_id(root, "p1").find(X + "em").tag = "em"

    def duplicate_id(root):
        by_id(root, "c3").set("id", "c1")

    def corrupt_note(root):
        by_id(root, "n2").find(X + "span").text = "Use the scale painted on the west post."

    def wrong_start(root):
        next(root.iter(X + "ol")).set("start", "42")

    def extra_note_text(root):
        by_id(root, "n2").find(X + "span").tail = " Wait until dawn. "

    def renumber_item(root):
        by_id(root, "n2").set("value", "9")

    cases = [
        (wrong_backlink, "n1 return targets"),
        (swapped_target, "c1 forward target"),
        (lost_tail, "p1 text"),
        (lost_space, "p1 text"),
        (changed_space, "p1 text"),
        (lost_emphasis, "p1 inline order"),
        (wrong_namespace, "unexpected inline element 'em'"),
        (duplicate_id, "duplicate ID"),
        (corrupt_note, "n2 body"),
        (wrong_start, "expected one plain numbered note list"),
        (extra_note_text, "n2 has content outside"),
        (renumber_item, "n2 is not an endnote"),
    ]
    for mutate, diagnostic in cases:
        damaged = deepcopy(proof)
        mutate(damaged)
        if mutate in (wrong_backlink, swapped_target):
            targets = link_inventory(damaged)
            difference("control inventory", link_inventory(proof), targets)
            difference("control visible text", text_of(proof), text_of(damaged))
            print(f"CONTROL {mutate.__name__} passes all {len(targets)} links and text")
        try:
            check(source, damaged)
        except ValueError as error:
            if not str(error).startswith(diagnostic):
                raise
            print(f"PASS {mutate.__name__}: {error}")
        else:
            raise ValueError(f"{mutate.__name__} was not detected")


def run_cases():
    source = ET.parse(CASES / "source.xml").getroot()
    proof = ET.parse(CASES / "proof.xhtml").getroot()
    demonstrate(source, proof)


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Usage: python check.py")
    run_cases()
