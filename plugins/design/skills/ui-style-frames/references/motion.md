# Motion handoff

## Thinking in motion

Look at the still long enough to see where your eye lands and where it wants to go next. What could the viewer discover if this picture had a little time? A row that breaks away from a card can reveal that it is editable. A row that stays still while its neighbors rearrange can show that a selection survived the change. The same drawing can tell either story. Choose the one that matters here.

Imagine how the subject might move if it had a particular weight or temperament. A sheet might peel away reluctantly, a cursor might hesitate before committing, a stack might come apart in a single impatient gesture. Listen for the character of the project in those choices. Sometimes the liveliest gesture is to leave one thing absolutely still and let the world change around it.

Watch the sequence as a whole. Where is the surprise? Where does the viewer need a breath to recognize a shape, read a number or enjoy the result? A sudden cut can make a connection feel obvious. A longer pause can make the next cut funny. If the still already says everything, give it the time it deserves.

Describe the moment in ordinary language first. Let the idea suggest the timing and technique. The examples here are possibilities. The brief can call for a different rhythm, a different visual language or no movement at all.

For examples of different rhythms, compare the recurring light in [Maison](maison/index.md) with the pulses and cables in [NOISE](noise/index.md). For a 1:1 deliverable, see [Square tiles](tiles.md).

## Preparing a sequence

Use the following notes when the brief calls for a production handoff.

For a product story, compare [portfolio boards 08–11](element-capture/index.md#portfolio-sequence). Board 08 cuts from the selected artwork to the export control. Board 11 holds on a number long enough to see the text change. Notice how the square layouts change the direction of reading.

Compare the [wide Element Capture loops](element-capture/index.md#six-visual-territories) with the [square loops](element-capture/index.md#square-tiles). Watch where Layers puts the three planes when they separate. Reflow changes the row count to use the available width.

Pick the simplest change that illustrates the design idea. Use a cut for a claim about comparison, a mask for a reveal, and independent layers for an action. When two unrelated shots meet, match a real point of attention across the cut or give the viewer time to find the next one.

For a timed sequence, provide for each shot the source and named groups, anchor in source coordinates with viewBox, entry and resolved states, duration, hold, outgoing cut and fallback still. Keep timing separate from the artwork. If a renderer needs precise timing, include a small machine-readable shot list.

For example, a selection can change subject while its four handles stay registered. Given the anchor center (x, y), source width w, desired center (cx, cy) and target width W, place the artwork with translate(cx cy) scale(W / w) translate(-x -y). Render the handles separately at a constant stroke weight. Where the selected geometry changes, decide whether to match the silhouette or its enclosing bounds. Never stretch the subject to fit.

Test the most difficult cut at speed, paused and frame by frame. Verify first and last frames across the loop. Count the hold as part of the duration. Leave more time for labels and UI than for abstract motifs. Avoid flashing and rapid contrast reversals. In a web preview provide play, pause, seek and a static start for reduced motion. Keep the output in the requested medium.
