# Intervening whitespace and emphasis

Treat each paragraph as a sequence of parsed characters and inline events. Read the parent text, walk children in order and retain each child's tail. Whitespace outside paragraphs may be indentation. A single space between two emphasized phrases inside one paragraph is content.

In the tide gauge fixture the space between “lower mark” and “at 4” is the first emphasis element's entire tail. Its zero-based position is 28 in p1. Removing it joins two words. Replacing it with a nonbreaking space changes a possible line break even though it may look identical. Removing the second tail loses “ on the gauge”.

Compare parsed paragraph text before applying any trimming or whitespace collapse. If the characters match, compare the start and end of emphasis and call locations as separate events. Report the first differing position with escaped characters. Never infer the exact bytes of the source or the visual line breaks from this test.
