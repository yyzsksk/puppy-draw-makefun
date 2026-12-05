# Strategy

The judge picks the cuter puppy at first glance, then weighs craft,
originality and fit. So the whole design is built around an instant "aww":

- **Neoteny, turned up.** The head is almost half the picture, the eyes are
  oversized with three sparkle highlights each, the muzzle is small, and the
  forehead is high and round with a three-bump fur tuft. Everything a viewer
  reads as "baby" is exaggerated.
- **A pose that shows the beans.** The pup sits facing the viewer with its
  hind soles turned forward, pink paw pads and toe beans on display, front
  paws planted, tail wagging in a smooth tapering curve behind it.
- **Warmth and softness.** A golden coat on a cream-to-peach gradient, a soft
  glow behind the head, pink blush cheeks, a hanging tongue, and a teal
  collar with a gold heart tag for one cool accent against the warm palette.
- **Small stories, not clutter.** A few floating hearts give the scene a
  moment without pulling focus from the face; the meadow, flowers and
  grass blades stay low and pale.
- **Craft in the renderer.** A tiny stdlib-only painter (ellipses, capsules,
  polygons and an implicit-curve heart, all with anti-aliased edges and
  elliptical clipping for inner shading) keeps lines clean at any size, and
  the PNG encoder uses a Sub filter so the 800×800 image stays small.
  The program is deterministic: two runs produce byte-identical output.
