# Repeated footnote returns

Two uses of one note need distinct return destinations in this handout. A reader following the second call must have a way back to that call. Link count, visible text and a sorted list of destinations can all agree with the source even when the return journey is wrong.

Build the expected edges from the XML calls in reading order. Each ref has a unique id and a note attribute. Group the ids by note. Inside each delivered endnote compare the ordered backlink destinations against that group's ids. Check the forward href of every call separately. Reject duplicate ids before looking up a target.

In the tide gauge fixture, c1 and c3 cite n1. Its returns must be #c1 and #c3. Only c2 cites n2. Swap the second return of n1 with the only return of n2 and all six fragments still resolve. The first mismatch is n1 at index 1. Expect #c3, find #c2. Hold the proof and rebuild the return list from the actual call sites.

This ordered return policy belongs to this delivery profile. Agree on the mapping before applying it to a publication with renamed anchors, popovers or separate chapter files.
