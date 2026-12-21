# Can the reader get back?

An editor receives a converted chapter. All six links open. The text matches the manuscript. Two readers still land in the wrong paragraph.

Run `python check.py` to see the failure and the exact anchor to repair. The example uses a fictional [XML handout](cases/source.xml), a [working XHTML proof](cases/proof.xhtml) and twelve deliberately damaged copies made in memory. Python 3.10 or later is enough for this part.

## Follow one reader

Open the proof in a browser and choose the **1** in the paragraph beginning “At dusk”. The note has two return arrows. Its second arrow should take you back to the call in that paragraph.

| Source note | Correct return links | Swapped returns |
| --- | --- | --- |
| n1 | c1, **c3** | c1, **c2** |
| n2 | c2 | c3 |

The first two controls preserve every visible character and the entire multiset of link targets. A fragment checker accepts both. The paired check compares the actual connections with the source, catches the first incorrect destination and holds the proof.

| Damaged copy | First finding |
| --- | --- |
| Crossed returns | n1, return index 1, expected #c3, found #c2 |
| Swapped forward links | c1 points to n2 instead of n1 |
| Missing tail after emphasis | p1, character 33 |
| Missing space between emphasized phrases | p1, character 28 |
| Space replaced with a nonbreaking space | p1, character 28 |
| Emphasis removed without losing text | p1, inline event 0 |
| Emphasis outside the XHTML namespace | unexpected inline element 'em' |
| Reused ID | duplicate c1 |
| East changed to west | n2, character 29 |
| Numbering starts at 42 | expected one plain numbered note list |
| Extra instruction after note text | unexpected content in n2 |
| Second note forced to number 9 | n2 is not an endnote |

Offsets start at zero. PASS on a damaged copy means the expected defect was caught. The checker reads only the two bundled examples. It compares parsed Unicode characters, inline events, identifiers, note bodies and ordered return links for this small profile. It is not a general EPUB validator, an accessibility certification or a visual rendering test.

## Ask Knolo for the relevant rule

The pack contains three short editorial rules on [return journeys](rules/returns.md), [spacing](rules/spacing.md) and [note identity](rules/identity.md). The runnable example connects two independent checks. A receipt lets a reviewer replay the retrieval of a rule. The document comparison establishes whether a particular proof follows that rule.

From this directory, with Python 3.10+, Node.js 24 and npm available, install the pinned dependencies once. The replay runs locally over standard input and output. It uses a new temporary directory for each run.

```sh
npm ci --ignore-scripts --no-fund --no-audit
python -B replay.py
```

The replay rebuilds a V5 image with Knolo Box using only the three named files. It mounts the pin locally, calls `knolo_search` and `knolo_get`, then exports, verifies and cites a new receipt. It also verifies the checked-in receipt against the rebuilt image and compares the complete stored outputs. The filesystem must support hard links for receipt export.

The query `repeated footnote returns` leads to the rule naming #c3 and #c2. A second query retrieves the spacing rule. Its receipt verifies too, but the rule and query differ, so the example rejects it as evidence about return links. A new run can have a new receipt ID and bundle digest. The image bytes and state root must stay the same.

## Inspect the published evidence

| Artifact | Value |
| --- | --- |
| [Image](evidence/proof.v5) SHA-256 | `b8e148773c5a60ef73812b12b4ca04f4d95cdaf4c0081426899fff4afc2b8725` |
| [Pin](evidence/pin.json) stateRoot | `sha256-de536ce2e2492074ae5a2fbd7e22fb98c572eb1c1ae68220ded655ced9e6297f` |
| [Redacted receipt](evidence/query.json) | `qr_7a7ca2088a114ba083231ad9` |
| Full CLI output | [verify](evidence/verify.txt) · [cite](evidence/cite.txt) |

To check just the stored receipt after installing the dependencies, run these commands.

```sh
node node_modules/@knolo/cli/bin/knolo.mjs receipt verify evidence/query.json --pack evidence/proof.v5
node node_modules/@knolo/cli/bin/knolo.mjs receipt cite evidence/query.json --pack evidence/proof.v5
```

The scripts use the upstream [mount](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/pack-share-mount.md) and [receipt](https://github.com/HiveForensics-AI/knolo-core/blob/main/docs/guides/receipt-bundle.md) workflows. Config and audit files stay in the disposable workspace. The public receipt contains a generic query, with the caller redacted. The image excludes memory, transcripts and customer files.

## Authorship and license

Original teaching materials and code produced and tested with OpenAI Codex for the individual entrant usermax83. The example uses fictional data. The original work is released under the [Apache License 2.0](LICENSE). The separately installed dependencies retain their own licenses.

## Converting an XML article to HTML?

For a second free example, [follow a missing departure time](https://github.com/usermax83/xml-footnote-check). It shows how an XSLT rule can keep the ship’s name and drop the words that follow it.

For your own article, a separate **US$30 pilot** covers one English text of up to 2,000 words in one agreed XML vocabulary. You get the HTML, a short report and one revision.

[Ask about an XML conversion](https://docs.google.com/forms/d/e/1FAIpQLSdBUMhstVC1gKmJUP10W-483tx7zSbwtMHOUyTbP5qHOlCodg/viewform) with your public homepage and reply email. Mention “XML via Note Return” and the tag set if you know it. Keep manuscripts, private links and credentials out of the form. Asking is free. We use Codex to review inquiries and convert articles, and confirm the scope by email before you decide.
