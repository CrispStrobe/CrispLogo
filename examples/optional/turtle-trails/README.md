# Turtle Trails

Turtle Trails is Blair Leduc’s garden maze game for Pico Logo. Paint the paths with the turtle’s pen, avoid the garden bugs and pick up blossoms to turn the chase around. Load the source and enter `trails` in a Logo environment with a keyboard, eight turtles, graphics and sound. Space starts a game. The arrow keys steer, P pauses and Q returns to the prompt.

## Provenance

The file is a port of the last pre-tile game source, introduced in [upstream PR #125](https://github.com/BlairLeduc/pico-logo/pull/125). The [original source](https://github.com/BlairLeduc/pico-logo/blob/7cca284a2ca9d4077c9bc099c685099558b45d3d/logo/games/trails) has Git blob ID `cb63608707d18818806e759fb85e777c00c374e7`. The accompanying [MIT license](LICENSE) is the exact upstream grant at that revision (blob `369ef3c5bdbfc976480a98305bdceb54e1c3a390`).

The [upstream design](https://github.com/BlairLeduc/pico-logo/blob/9fc26ed547e9d5153a3cc8b415e81e6460536287/docs/turtle-trails-design.md) identifies the garden layout, characters, artwork, sounds, music and text as original. It identifies classic arcade games as a source for studying the movement rules. The implemented garden draws directly from the encoded map. No separate picture or audio file is needed.

The subsequent upstream version adopted a tile engine, then upstream retired the game and those tile primitives in [PR #166](https://github.com/BlairLeduc/pico-logo/pull/166). This port uses the earlier implementation that paints the garden with pen strokes. The twelve actor costumes and eight bonus costumes use the [current indexed-colour encoding](https://github.com/BlairLeduc/pico-logo/commit/6d176d7b5d5666e5446b6cf48dd32e0d8e388f90). The conversion preserves the original sprite pixels. Each set bit becomes two pen-coloured pixels. Each clear bit becomes two transparent pixels. Loading defines the game. Entering `trails` starts it, and Q exits from the title or the game.

## Verification

`test_optional_turtle_trails` loads the source using the runtime’s `load` primitive on the native mock device. It exercises title and in-game exit, startup input, sprite pixels, maze drawing, movement, painting, score and level completion. The optional source is outside the default device, Linux CLI and browser package inventories. Browser interactive gameplay and physical-device execution require separate verification.
