<!-- SPDX-License-Identifier: MIT -->

# Pico Logo

This reference describes the built-in vocabulary of the CrispStrobe fork.
The command names and aliases are the names accepted by the interpreter.
The explanations and worked examples were written for this fork and are
available under the [MIT license](../LICENSE). The same Markdown source
supplies HELP on the native interpreter and on the PicoCalc.

## Installation

For a PicoCalc, build the board-specific UF2 and the curated filesystem with
the [distribution instructions](../CONTRIBUTING.md#distsh). Put `logo.img`
at the top of the SD card. With BOOTSEL held, connect the Pico over USB and
copy the UF2 for that exact board to its bootloader drive. Once Logo starts,
`.restore "/sd/logo.img` replaces the internal filesystem with the image.
Back up files you want to keep before restoring. For a native text session,
use the [host CLI instructions](../docs/HOST-CLI.md). Hardware commands
depend on the services provided by the selected device.

## Read and run an instruction

Logo reads a procedure name and collects its usual number of inputs. An
input may itself be a call. For example, `print product sum 2 5 4` prints
`28`. Parentheses can delimit a call when its primitive accepts another
number of inputs, as in `print (sum 2 5 4)`. Spaces between infix operators
and operands keep subtraction distinct from a signed number.

A leading double quote supplies a literal word. A colon reads a binding.
Square brackets collect data or instructions without executing them.
A semicolon starts a comment through the end of the line.

```logo
make "samples [9 14 18]
print item 2 :samples
repeat 3 [print product repcount 7]
```

The first line stores a three-item list. The following lines print `14`,
then `7`, `14`, and `21`, each on its own line. List positions start at one.

## Define a procedure

Give each input a colon-prefixed name on the title line. The body can look
up bindings from its caller. Declare private working names with LOCAL or
LOCALMAKE. OUTPUT sends a value to the caller, while reaching END returns
control to the caller without a value.

```logo
to labelbin :label :quantity
  output (sentence :label :quantity)
end
show labelbin "washers 17
```

The last instruction displays `[washers 17]`. Use `help "sentence` to
inspect that primitive at the prompt. An exact name or alias opens its
entry. A partial word searches names, then descriptions. Enter `(help)`
to see the categories. Device-specific entries can describe services
unavailable on the current host.

# Using the Logo Editor

## edit (ed)

edit _name_  
edit _namelist_  
ed _name_  
ed _namelist_  
(edit)  
(ed)  

`command`

Starts the Pico Logo Editor. Starts the Logo Editor with the procedure named _name_ (or procedures in the list _namelist_) and their definitions in it. This is the same output as [`pops`](#pops). 

If `edit` does not have an input the current contents of the buffer are used.

**Example**:

```logo
?to rink  pr [Zamboni break]  end
?edit "rink
; Opens the editor with the rink procedure
```

## edall

edall

`command`

Starts the Pico Logo Editor with all procedures and variables. Procedures are formatted using [`to`](#to)/[`end`](#end) syntax, variables as [`make`](#make) commands, and property lists as [`pprop`](#pprop) commands. This is the same output as [`poall`](#poall). The format ensures that when you exit the editor, all definitions can be re-executed to recreate the workspace state.

**Example**:

```logo
?make "snack "butter\ tart
?to pack  pr [Packed:] pr :snack  end
?edall
; Opens the editor with all procedures and variables
```

## edn

edn _name_  
edn _namelist_


`command`

Stands for `ed`it `n`ame (name must be quoted). Starts the Logo Editor with the variable named _name_ (or variables in the list _namelist_) and their values in it. This is the same output as [`pon`](#pon). When you exit the editor the [`make`](#make) are run, so whatever variables and values have been changed in the editor are changed in Logo.

**Example**:

```logo
?make "snack "ketchup\ chips
?edn "snack
; Opens the editor with: make "snack "ketchup\ chips
```

## edns

edns

`command`

Stands for `ed`it `n`ame`s`. Starts the Logo Editor with all the names and their values in it. This is the same output as [`pons`](#pons). When you exit the editor the [`make`](#make) are run, so whatever variables and values have been changed in the editor are changed in Logo.

**Example**:

```logo
?make "snack "ketchup\ chips
?make "temp -17
?edns
; Opens the editor with all variables
```

## setvimode

setvimode _flag_

`command`

Chooses which set of keys the Logo Editor uses. `setvimode true` selects the modal, vi-style layer described in [Vi Mode](#vi-mode); `setvimode false`, which is how Logo starts, selects the keys described in [Editing actions](#editing-actions).

The setting applies to every command that opens the Editor — [`edit`](#edit-ed), [`edall`](#edall), [`edn`](#edn), [`edns`](#edns) and [`editfile`](#editfile-edf) — and lasts until you change it or Logo restarts. Put it in your [startup](#startup) file to have it every time.

**Example**:

```logo
?setvimode "true
?edall
; Opens the editor in vi mode, in normal mode, showing -- NORMAL --
```

## vimode?

vimode?

`operation`

Outputs `true` if the Logo Editor is set to use vi mode, `false` otherwise.

**Example**:

```logo
?setvimode "true
?show vimode?
true
```

## to

to _name_ _input1_ _input2_ ...

`command`

`to` tells Logo you are defining a procedure called _name_ with the inputs (if any) as indicated. From top level, the prompt character changes from `?` to `>` to remind you that you are defining a procedure. While you are defining a procedure, Logo does not carry out the instructions.

> You need not put a quotation mark before name because TO puts one there automatically.

To complete the procedure and return Logo to top level, type the word [`end`](#end) as the last word of the procedure. The special
word [`end`](#end) must be the last word on its line; it is usually on a line of its own, but a short procedure may be written
entirely on one line, as in `to rink  pr [Zamboni break]  end`.

If you change your mind while defining a procedure with `to`,
press `Brk` to stop the definition. 

**Example**:

```logo
?to square :size
>repeat 4 [fd :size rt 90]
>end
```

## end

end

`command`

`end` is necessary, when you are using [`to`](#to), to tell Logo that you are done defining a procedure. It must be the last word on its line, so that `end` inside a list (`pr [the end]`) or after a quotation mark (`pr "end`) is an ordinary word. `end` also must be used to separate procedures when defining multiple procedures in the Logo Editor.

**Example**:

```logo
?to announce :thing
>pr se [Freshly zambonied] :thing
>end
?announce "ice
Freshly zambonied ice
```



===

# Turtle Graphics

## back (bk)

back _distance_  
bk _distance_   

`command`

Travel the given distance opposite the turtle's heading. Its orientation stays fixed. The current pen mode determines the trace of the move.

**Example**:

```logo
?bk 18
```

## clearscreen (cs)

clearscreen  
cs

`command`

Start a fresh drawing. Logo clears the canvas, stops turtle motion and addresses turtle 0 at the origin, facing north. It returns home with the pen temporarily lifted.

**Example**:

```logo
?cs
```

## forward (fd)

forward _distance_  
fd _distance_

`command`

Travel the given distance along the current heading. Use a negative distance to reverse direction. When drawing is enabled, the path appears on the canvas.

**Example**:

```logo
?fd 26
```

## getsh

getsh _shapenumber_  

`operation`

Outputs the turtle shape _shapenumber_ (an integer between 1 and 23) as a list of words, one word for each row of the shape from the top row down. Note that shape number cannot be 0.

Each word describes that row's pixels from left to right, **two hexadecimal digits for each pixel**, and each pair is a [colour number](#setpc-setpencolor) written in hexadecimal - `00` is colour 0, `0c` is colour 12, and `a0` is colour 160.

Two of the 256 colour numbers do not name a fixed colour, and they are the two a shape needs most:

| Digits | Colour number | Meaning |
|---|---|---|
| `ff` | 255 | The background: the pixel is transparent, and whatever is behind the turtle shows through. |
| `fe` | 254 | The pen: the pixel is drawn in the wearing turtle's own pen colour. One shape can be worn by several turtles in several colours, and [`setpc`](#setpc-setpencolor) tints each of them. |

Every row is the same length. A shape is 8 to 32 pixels wide and 8 to 32 rows tall. A shape slot you have not put a shape in outputs the empty list.

A shape is one thing however it was made, so `getsh` reads back a picture captured with [`snapsh`](#snapsh) exactly as it reads back one written with [`putsh`](#putsh).

```logo
>show getsh 3
[fffffffefeffffff fffffefefefeffff fffefefefefefeff fefefefefefefefe fefefefefefefefe fffefefefefefeff fffffefefefeffff fffffffefeffffff]
```

## hideturtle (ht)

hideturtle  
ht

`command`

Hide the turtle marker while keeping its drawing and movement active. Restore the marker with [showturtle](#showturtle-st).

**Example**:

```logo
?ht
?fd 16
?st
```

## home

home  

`command`

Return to `[0 0]` and face north. Lift the pen first to travel home without a visible stroke.

**Example**:

```logo
?pu
?home
?pd
```

## left (lt)

left _degrees_  
lt _degrees_

`command`

Rotate in place by the given angle in degrees. A positive angle turns counterclockwise from the current heading.

**Example**:

```logo
?lt 35
```

## putsh

putsh _shapenumber_ _shapespec_

`command`

Gives _shapenumber_ the picture described by _shapespec_ as its shape. _shapenumber_ is in the range of 1 to 25. Shape 0 cannot be changed.

_shapespec_ is a list of words, one for each row of the shape from the top down, two hexadecimal digits for each pixel: `ff` is transparent, `fe` is the wearing turtle's pen colour, and every other pair is the [colour number](#setpc-setpencolor) it looks like. See [`getsh`](#getsh), whose output is exactly what `putsh` takes.

Every row must be the same length. A shape is 8 to 32 pixels wide and 8 to 32 rows tall; Logo does not like a _shapespec_ outside that, one whose rows are not all the same length, or one with a character that is not a hexadecimal digit.

A shape slot holds one shape, so `putsh` replaces whatever the slot held, including a picture captured there with [`snapsh`](#snapsh). Shapes are stored in a fixed memory pool; if the pool is full, Logo says it is out of space.

```logo
; A diamond in the pen colour, 8 pixels by 8
>putsh 1 [fffffffefeffffff
          fffffefefefeffff
          fffefefefefefeff
          fefefefefefefefe
          fefefefefefefefe
          fffefefefefefeff
          fffffefefefeffff
          fffffffefeffffff]
>setsh 1 setpc 4
```

## right (rt)

right _degrees_  
rt _degrees_

`command`

Rotate in place by the given angle in degrees. A positive angle turns clockwise from the current heading.

**Example**:

```logo
?rt 35
```

## setheading (seth)

setheading _degrees_  
seth _degrees_

`command`

Point the turtle along an absolute compass bearing in degrees. Zero faces north and 90 faces east. Angles that differ by 360 give the same orientation.

**Example**:

```logo
?seth 225
```

## setpos 

setpos [_xcor_ _ycor_]
(setpos _xcor_ _ycor_)

`command`

Move directly to an absolute point. Give its coordinates as `[x y]`, or supply two separate numbers in the parenthesized form. A lowered pen traces the direct path.

**Example**:

```logo
?(setpos 16 28)
```

## setsh

setsh _shapenumber_

`command`

Stands for `set sh`ape. Sets the shape of each turtle you are talking to. _shapenumber_ 0 is the line-drawn turtle; slots 1 to 25 hold shapes you define, written with [`putsh`](#putsh) or captured with [`snapsh`](#snapsh) - the same kind of shape either way. Shapes 1 through 25 are empty when Logo starts, and a turtle wearing an empty shape shows nothing.

Whatever the slot holds, the shape is centred on the turtle's position, and [`setrot`](#setrot) does not change that. Two turtles at the same position line up whichever rotation styles they wear.

**Example**:

```logo
?setsh 1
```

## setx

setx _xcor_  

`command`

Move horizontally to the supplied x coordinate. The y coordinate and heading stay fixed.

**Example**:

```logo
?setx 33
```

## sety

sety _ycor_  

`command`

Move vertically to the supplied y coordinate. The x coordinate and heading stay fixed.

**Example**:

```logo
?sety -27
```

## shape

shape

`operation`

Output the shape number of the current turtle. The normal turtle shape is 0. 

**Example**:

```logo
?pr shape
0
```

## showturtle (st)

showturtle  
st  

`command`

`showturtle` makes the turtle visible. See [`hideturtle`](#hideturtle-ht). 

**Example**:

```logo
?ht
?repeat 4 [fd 50 rt 90]
?st
```

## heading

heading  

`operation`

Read the turtle's compass bearing in degrees. The reported angle runs from zero up to, but excluding, 360.

**Example**:

```logo
?seth 450
?print heading
90
```

## pos

pos

`operation`

Read both coordinates as `[x y]`. The origin is in the centre of the drawing area, with positive x to the right and positive y upward.

**Example**:

```logo
?setpos [-8 15]
?show pos
[-8 15]
```

## shown? (shownp)

shown?  
shownp  

`operation`

Check whether the turtle marker is visible. Drawing with a hidden marker still changes the canvas.

**Example**:

```logo
?ht
?print shown?
false
```

## towards

towards [_xcor_ _ycor_]  

`operation`

Calculate the compass bearing from the turtle to a target `[x y]`. The calculation leaves the turtle in place. Pass the result to [setheading](#setheading-seth) to aim at that point.

**Example**:

```logo
?home
?print towards [12 12]
45
```

## xcor

xcor  

`operation`

Read the turtle's horizontal coordinate. Positions to the left of the origin have negative x.

**Example**:

```logo
?setpos [-17 2]
?print xcor
-17
```

## ycor

ycor  

`operation`

Read the turtle's vertical coordinate. Positions above the origin have positive y.

**Example**:

```logo
?setpos [2 17]
?print ycor
17
```

## arc

arc _angle_ _radius_  

`command`

The `arc` command draws an arc of a circle centred on the turtle, with the given _radius_. The arc starts at the turtle's heading and extends clockwise through _angle_ degrees (counterclockwise if _angle_ is negative). The turtle itself does not move.

The arc is drawn with the current pen state and colour: with the pen up nothing is drawn, and [`penerase`](#penerase-pe) and [`penreverse`](#penreverse-px) work as they do for [`forward`](#forward-fd). An _angle_ beyond 360 draws one full circle. In [`fence`](#fence) mode, an arc that would cross the edge of the screen draws up to the boundary and then reports "Turtle out of bounds".

**Example**:

```logo
; Draw a face: head, two eyes, and a smile
?arc 360 80
?pu setpos [-30 30] pd arc 360 8
?pu setpos [30 30] pd arc 360 8
?pu setpos [0 10] pd seth 90 arc 180 40
```

## clean

clean  

`command`

Erase the drawing while leaving the turtle's position and bearing alone. Use [clearscreen](#clearscreen-cs) when the turtle should also start over at home.

**Example**:

```logo
?fd 32
?clean
```

## dot

dot [_xcor_ _ycor_]  

`command`

Mark one point on the canvas using the pen colour. Supply the location as `[x y]`. The turtle stays where it was.

**Example**:

```logo
?dot [-6 13]
```

## fence

fence

`command`

Use the screen boundary as a movement limit. A move that would cross it reports an out-of-bounds error. On PicoCalc, changing from window mode while the turtle is off screen sends it home.

**Example**:

```logo
?fence
?fd 9
```

## fill

fill  

`command`

Flood the canvas starting at the turtle. On PicoCalc, pen-down mode fills with the pen colour and stops at pixels already of that colour. Erase mode uses the background. A lifted or reversing pen leaves the picture alone.

**Example**:

```logo
?pd
?setpc 36
?arc 360 18
?fill
```

## pendown (pd)

pendown  
pd 

`command`

Select drawing mode for subsequent turtle movement. Strokes use the colour selected by [setpc](#setpc-setpencolor).

**Example**:

```logo
?pu
?fd 5
?pd
?fd 12
```

## penerase (pe)

penerase  
pe  

`command`

Switch to erase mode. Subsequent strokes use the background colour. Select [pendown](#pendown-pd) to draw with the pen colour again.

**Example**:

```logo
?fd 22
?pe
?bk 6
?pd
```

## penreverse (px)

penreverse  
px  

`command`

Select reversible strokes. On the PicoCalc canvas this combines the pen colour with the existing pixels. Retracing the same pixels with the same settings reverses the effect.

**Example**:

```logo
?px
?fd 20
?bk 20
?pd
```

## penup (pu)

penup  
pu

`command`

Disable strokes during movement. The turtle can now travel to a new starting point without connecting it to the previous one.

**Example**:

```logo
?pu
?setpos [14 -9]
?pd
```

## setbg (setbackground)

setbg _colournumber_  
setbackground _colournumber_  

`command`

Choose a palette index from 0 through 254 for the graphics background. To change the text display colours, use [settextcolor](#settextcolor-settc).

**Example**:

```logo
?setbg 22
```

## setpc (setpencolor)

setpc _colournumber_  

`command`

Choose the pen's palette index for subsequent marks. See [Colours](#appendix-e-colour-palette-for-pico-logo) for the Pico palette.

**Example**:

```logo
?setpc 42
?fd 14
```

## setpensize

setpensize _size_  

`command`

The `setpensize` command sets the width of the pen, in pixels, where _size_ is a whole number of 1 or more. The value is rounded to the nearest whole number and clamped to a maximum of 32. When you start up Logo, the pen size is 1.

A pen wider than one pixel draws by stamping a filled disc at each point along the line, so lines have the same apparent width at every angle and round ends. The reversing pen ([`penreverse`](#penreverse-px)) always draws one pixel wide, regardless of the pen size.

**Example**:

```logo
; Draw a thick square
?setpensize 5
?repeat 4 [fd 60 rt 90]
```

## setpendash

setpendash _period_  

`command`

The `setpendash` command makes the pen dashed: it puts the pen down on one point in every _period_ along a line, where _period_ is a whole number of 1 or more. The value is rounded to the nearest whole number and clamped to a maximum of 255. When you start up Logo, the pen dash is 1, which puts the pen down at every point and draws a solid line.

A dashed line is not slower than a solid one - it puts fewer pixels on the screen, not more - so drawing with a dashed pen is a way to make a picture look faint that costs nothing. The counter starts again at the beginning of each line, so the first dot of a line is _period_ points along it.

The dash applies to lines the turtle draws as it moves and to [`arc`](#arc). It does not apply to [`dot`](#dot), [`fill`](#fill), [`write`](#write) or [`stamp`](#stamp), which put the pen down once rather than draw along a line. It works together with [`setpensize`](#setpensize): a wide dashed pen stamps its disc at the same spacing.

**Example**:

```logo
; A faint square, drawn with one dot in every four
?setpendash 4
?repeat 4 [fd 60 rt 90]
?setpendash 1              ; solid again
```

## settextcolor (settc)

settextcolor [_foreground_ _background_]  
settc [_foreground_ _background_]

`command`

The `settextcolor` command sets the _foreground_ and _background_ colours for text. The input is a list of two colour numbers, where each colour number is a value between 0 and 15. 

See [Colours](#appendix-e-colour-palette-for-pico-logo) for the default palette.

**Example**:

```logo
; White text on red background
?settc [15 4]
?pr [Depot open at dawn]
```

## setpalette

setpalette _colournumber_ _list_

`command`

Assign an RGB colour to a palette slot numbered 0 through 255. Give red, green and blue in that order, on the 0–255 scale. [Colours](#appendix-e-colour-palette-for-pico-logo) lists the initial palette.

**Example**:

```logo
?setpalette 132 [32 160 184]
?show palette 132
[32 160 184]
```

## palette

palette _colournumber_

`operation`

Read the RGB triplet for a palette slot. The three numbers give its red, green and blue components on the 0–255 scale. Use [setpalette](#setpalette) to change a slot.

**Example**:

```logo
?setpalette 131 [96 40 112]
?show palette 131
[96 40 112]
```

## restorepalette

restorepalette

`command`

Restores the palette's default colours. This command only restores colour numbers 0 through 127.

**Example**:

```logo
?setpalette 4 [255 0 0]
?restorepalette
```

## window

window  

`command`

Allow turtle coordinates to pass beyond the visible canvas. Drawing outside its edges stays out of view. To change the edge behaviour, use [wrap](#wrap) or [fence](#fence).

**Example**:

```logo
?window
?setx 200
?setx 12
```

## wrap

wrap  

`command`

Join opposite edges of the graphics canvas for movement. A turtle that crosses the right edge reappears at the left, and the top and bottom connect in the same way.

**Example**:

```logo
?wrap
?seth 90
?fd 330
```

## background (bg)

background  
bg  

`operation`

`background` outputs a number representing the colour of the background and is a value between 0 and 255. 

See [Colours](#appendix-e-colour-palette-for-pico-logo) for the default palette.

**Example**:

```logo
?setbg 4
?pr background
4
```

## dot? (dotp)

dot? [_xcor_ _ycor_]  
dotp [_xcor_ _ycor_]  

`operation`

Test the canvas at `[x y]`. PicoCalc reports `true` when the stored pixel differs from the default background pixel.

**Example**:

```logo
?setpc 18
?dot [7 -3]
?print dot? [7 -3]
true
```

## pen

pen  

`operation`

Read the current pen mode. The returned word is `pendown`, `penup`, `penerase` or `penreverse`.

**Example**:

```logo
?pe
?print pen
penerase
```

## pencolor (pc)

pencolor  
pc  

`operation`

Read the palette index selected for the turtle's pen. To change it, use [setpc](#setpc-setpencolor).

**Example**:

```logo
?setpc 21
?print pc
21
```

## pensize

pensize  

`operation`

`pensize` outputs a number representing the current width of the pen, in pixels. When the turtle first starts up, `pensize` outputs 1.

**Example**:

```logo
?setpensize 5
?pr pensize
5
```

## pendash

pendash  

`operation`

`pendash` outputs a number representing the current dash period of the pen, in points along a line. When the turtle first starts up, `pendash` outputs 1, which is a solid pen.

**Example**:

```logo
?setpendash 4
?pr pendash
4
```

## textcolor (tc)

textcolor  
tc

`operation`

`textcolor` outputs a list of two colour numbers representing the foreground and background colours for text. Each colour number is a value between 0 and 15.

See [Colours](#appendix-e-colour-palette-for-pico-logo) for the default palette.

**Example**:

```logo
?settc [15 4]
?show textcolor
[15 4]
```

## setmag

setmag _magnification_

`command`

Stands for `set mag`nification. `setmag 2` draws the turtle you are talking to at double size; `setmag 1` returns it to normal. Magnification applies to the turtle's appearance on screen - the line-drawn turtle and the shapes in slots 1 to 25 alike - and to [`stamp`](#stamp). It does not change how far the turtle moves. The drawn turtle is limited to 32 by 32 pixels, so shapes larger than 16 by 16 always appear at normal size.

**Example**:

```logo
?tell 1 st setmag 2   ; turtle 1 appears double size
```

## setrot

setrot _style_

`command`

Stands for `set rot`ation style. Chooses how the turtle's shape follows its heading. The _style_ is one of three words:

- `"fixed` - the shape never rotates (how shapes behaved on period machines; the default).
- `"full` - the shape rotates smoothly to point along the heading.
- `"flip` - the shape mirrors left or right depending on which way the turtle faces; most game characters are drawn side-on, and this makes them walk both directions with one picture.

The rotation style applies to the shapes in slots 1 to 25; shape 0, the line-drawn turtle, always rotates. Shapes larger than about 22 pixels may lose their corners at diagonal headings with `"full`, since the drawn turtle is limited to 32 by 32 pixels.

**Example**:

```logo
?setsh 1 setrot "flip
?seth 90 fd 40      ; facing east: shape as drawn
?seth 270 fd 40     ; facing west: shape mirrored
```

## snapsh

snapsh _shapenumber_ _width_ _height_

`command`

Stands for `snap sh`ape. `snapsh` captures the rectangle of the graphics screen centred on the turtle - _width_ by _height_ pixels, each from 8 to 32 - and stores it as the shape in slot _shapenumber_ (1 to 25). Background pixels become transparent, so the captured image keeps its outline when worn as a shape or placed with [`stamp`](#stamp). Draw a picture with the pen you already know, pick it up with `snapsh`, and wear it with [`setsh`](#setsh).

What `snapsh` captures is an ordinary shape: [`getsh`](#getsh) reads it back as rows of pixels, and [`putsh`](#putsh) can write one like it by hand. A shape slot holds one shape, so a capture replaces whatever the slot held. When you are talking to several turtles, `snapsh` captures around the lowest-numbered one. Shapes are stored in a fixed memory pool; if the pool is full, Logo says it is out of space.

**Example**:

```logo
?repeat 4 [fd 12 rt 90]     ; draw a small box
?fill
?snapsh 1 16 16             ; capture it as shape 1
?cs setsh 1                 ; wear it
```

## stamp

stamp

`command`

`stamp` copies the turtle's current shape into the picture at the turtle's position, exactly as it appears on screen. The turtle does not move, and the stamped image becomes part of the drawing - it stays when the turtle walks away, and [`savepic`](#savepic) saves it. Use it for scenery, repeated decorations, or particle trails. Each turtle you are talking to stamps its own shape.

**Example**:

```logo
?setsh 1
?repeat 6 [stamp fd 30]     ; a trail of shape 1
```

## write

write _object_  
(write _object_ _colour_)  
(write _object_ _colour_ _background_)

`command`

`write` draws _object_ as text on the graphics screen at the turtle's position, in the current pen colour. The text is always upright and reads left to right: it begins at the turtle's x and is centred vertically on the turtle's y, so the turtle sits at the middle of the first letter's left edge. The turtle does not move and its heading is ignored. The letters become part of the drawing: they stay when the turtle walks away, and [`savepic`](#savepic) saves them. _object_ is written the same way [`print`](#print-pr) writes it, so a list loses its outer brackets and numbers appear in their usual form. Each turtle you are talking to writes at its own position.

Ordinarily `write` lights only the pixels the letters themselves are made of, and whatever was already on the screen shows through between them. Given a _background_, it fills the whole of each letter's cell instead: the letter in _colour_ and the rest of the cell in _background_. The cells sit side by side with no gap, so a line of text written this way is a solid bar - which is how you draw a status line in inverse video, and the only way to cover something already drawn with text.

_colour_ and _background_ are colour numbers between 0 and 255, the same numbers [`setpc`](#setpc-setpencolor) uses, where 255 is the current background colour. So `(write :old 255 255)` erases text you wrote earlier, which nothing else but [`clean`](#clean) can do: [`penerase`](#penerase-pe) does not erase writing, and writing spaces over it erases nothing.

**Example**:

```logo
?setpc 2
?write [Score: 100]        ; label the picture
?pu setpos [0 60] pd
?write count [a b c]       ; writes 3
?pu setpos [-100 -80] pd
?(write [ PAUSED ] 0 254)  ; black on white: an inverse bar
```

## tell

tell _turtlenumber_  
tell _turtlenumberlist_

`command`

Pico Logo has eight turtles, numbered 0 to 7. `tell` chooses which of them your commands talk to. After `tell 3`, turtle commands such as `fd` and `rt` move turtle 3; after `tell [0 1 2]`, each command applies to turtles 0, 1, and 2 in that order. Operations such as `pos` and `heading` answer for the lowest-numbered turtle you are talking to. Duplicate numbers are ignored, and a number outside 0 to 7 causes an error.

When Logo starts, and after [`clearscreen`](#clearscreen-cs), you are talking to turtle 0 only - programs written for one turtle work unchanged. Turtles 1 to 7 start hidden at the home position; use [`showturtle`](#showturtle-st) to reveal them. When turtles overlap on the screen, the lower-numbered turtle appears on top.

Because `tell` accepts a list, you can name a group with a variable: `make "flock [1 2 3]` then `tell :flock`.

**Example**:

```logo
?tell [0 1]
?setsh 0
?st
?fd 40          ; both turtles move
?tell 1
?rt 90          ; only turtle 1 turns
```

## ask

ask _turtlenumber_ _commandlist_  
ask _turtlenumberlist_ _commandlist_

`command` or `operation`

`ask` runs _commandlist_ with your commands temporarily redirected to the named turtle or turtles, then goes back to talking to the turtles you had before - even if the list stops with an error. It is the quick way to give one turtle an instruction without changing who you are talking to. Like [`run`](#run), if _commandlist_ is an operation, `ask` outputs whatever it outputs - handy for reading one turtle's state (`ask 2 [xcor]`) without changing who you are talking to.

**Example**:

```logo
?tell [0 1 2]
?ask 1 [fd 20]      ; only turtle 1 moves
?fd 10              ; turtles 0, 1 and 2 move
?pr ask 1 [xcor]    ; read turtle 1's x without retelling
20
```

## each

each _commandlist_

`command`

`each` runs _commandlist_ once for every turtle you are talking to, in ascending order, talking to just that one turtle each time. Inside the list, [`who`](#who) is the current turtle's number, so each turtle can behave differently.

**Example**:

```logo
?tell [0 1 2 3]
?each [seth who * 90 fd 50]   ; four turtles walk in four directions
```

## who

who

`operation`

`who` outputs the turtle number you are talking to, or a list of numbers when you are talking to more than one turtle. Inside [`each`](#each), `who` is always the single turtle currently being addressed.

**Example**:

```logo
?tell [2 5]
?show who
[2 5]
?each [pr who]
2
5
```

## touching? (touchingp)

touching? _turtlenumber_ _turtlenumber_

`operation`

`touching?` outputs `true` when the two named turtles overlap on the screen and `false` otherwise. The test is exact to the pixel: it compares the turtles' rendered shapes - including any rotation and magnification - not just the squares that hold them, so two turtles report a touch only when their actual glyphs meet. Both turtles must be shown; a hidden turtle never touches anything. In [`wrap`](#wrap) mode a turtle that straddles an edge is tested on both sides, so contact across the screen edge counts.

**Example**:

```logo
?tell [0 1]
?st
?ask 1 [setpos [10 0]]
?if touching? 0 1 [pr [crash!]]
```

## over? (overp)

over? _colour_

`operation`

`over?` outputs `true` when any part of the turtle's shape lies over a canvas pixel drawn in palette slot _colour_, and `false` otherwise. It senses the drawing - lines, dots, fills and [`stamp`](#stamp) marks - not other turtles, which are never part of the canvas. When you are talking to more than one turtle, `over?` answers for the lowest-numbered one; address a specific turtle with [`ask`](#ask). Unlike [`touching?`](#touching-touchingp), `over?` reports for a hidden turtle too.

**Example**:

```logo
?setpc 12  fd 50  bk 50     ; draw a line in colour 12
?if over? 12 [pr [on the wall]]
```

## colourunder (colorunder)

colourunder

`operation`

`colourunder` outputs the palette slot of the canvas pixel directly beneath the turtle's position. Like [`over?`](#over-overp) it sees only the drawing, never other turtles, and answers for the lowest-numbered turtle you are talking to. Where nothing has been drawn it outputs the background slot.

**Example**:

```logo
?setpc 9  fill                ; flood the area under the turtle
?pr colourunder
9
```

## distance

distance _turtlenumber_

`operation`

`distance` outputs the straight-line distance, in turtle steps, from the turtle you are talking to (the lowest-numbered one) to the turtle named _turtlenumber_. It complements [`towards`](#towards), which gives the heading between points.

**Example**:

```logo
?tell [0 1]
?ask 1 [setpos [30 40]]
?pr distance 1
50
```

## setspeed

setspeed _speed_

`command`

`setspeed` sets how fast each turtle you are talking to moves on its own, in turtle steps per second. Once a turtle has a speed it glides forward along its heading all by itself - drawing with its pen and obeying [`wrap`](#wrap), [`window`](#window) and [`fence`](#fence) exactly as [`forward`](#forward-fd) would - while your program does other things or waits at the prompt. A speed of 0 stops the turtle. Autonomous motion is paused by [`freeze`](#freeze) and cleared by [`clearscreen`](#clearscreen-cs).

**Example**:

```logo
?setspeed 30      ; glide forward 30 steps every second
?seth 90          ; head east; it keeps moving as you type
```

## speed

speed

`operation`

`speed` outputs the autonomous speed, in turtle steps per second, of the turtle you are talking to (the lowest-numbered one). It outputs 0 when the turtle is not moving on its own.

**Example**:

```logo
?setspeed 45
?pr speed
45
```

## setanim

setanim _first_ _last_ _interval_

`command`

`setanim` animates each turtle you are talking to by cycling its shape from _first_ through _last_ (shape numbers 0 to 23), advancing to the next frame every _interval_ milliseconds and looping back to _first_ after _last_. The frames flip on their own during a program and at the prompt, just like autonomous motion. An _interval_ of 0 stops the animation and leaves the current shape in place. Animation is paused by [`freeze`](#freeze) and cleared by [`clearscreen`](#clearscreen-cs).

**Example**:

```logo
?setanim 1 4 100    ; walk cycle: shapes 1..4, 100 ms per frame
?setspeed 20        ; stroll across the screen, legs moving
```

## when

when _condition_ _action_

`command`

`when` arms a _demon_: a rule that runs _action_ the moment _condition_ becomes true. _condition_ and _action_ are both instruction lists. The condition is checked continually - while your program runs and while you type at the prompt - and its _action_ fires once each time the condition changes from false to true (so a collision fires once on contact, not over and over while the turtles stay touching). Give the same _condition_ an empty _action_ list to disarm that demon; the bare form `(when)` prints the demons currently armed. Up to eight demons can be armed at once. Demons are paused by [`freeze`](#freeze), resumed by [`thaw`](#thaw), and all cleared by [`cleardemons`](#cleardemons) or when a program stops with an error. [`clearscreen`](#clearscreen-cs) does not touch them: clearing the screen is a drawing matter, and your demons keep watching.

**Example**:

```logo
?when [touching? 0 1] [pr [crash!] setspeed 0]
?when [over? 12] [seth heading + 90]
?when [key?] []                ; disarm the key demon
```

## cleardemons

cleardemons

`command`

`cleardemons` disarms every [`when`](#when) demon at once: nothing is watching afterwards. It touches nothing else - the screen is not cleared, turtles gliding under [`setspeed`](#setspeed) or animating under [`setanim`](#setanim) carry on, a [`freeze`](#freeze) stays in force until [`thaw`](#thaw), and an HTTP server keeps listening (though with its serving demon gone, close it with [`http.unlisten`](#http.unlisten) unless you arm another handler). To disarm a single demon, give its condition an empty action list with `when`.

**Example**:

```logo
?cleardemons     ; nothing is watching now
```

## freeze

freeze

`command`

`freeze` suspends all autonomous activity at once: [`when`](#when) demons stop firing and turtles given a [`setspeed`](#setspeed) or [`setanim`](#setanim) hold their position and frame. Use it to pause a game. Resume everything exactly where it left off with [`thaw`](#thaw).

**Example**:

```logo
?freeze     ; the action holds still
?thaw       ; and carries on
```

## thaw

thaw

`command`

`thaw` resumes the autonomous activity suspended by [`freeze`](#freeze): [`when`](#when) demons are checked again and moving or animating turtles carry on from where they stopped. `thaw` when nothing is frozen does nothing.

**Example**:

```logo
?freeze
?thaw
```


===

# Text and Screen Commands

## cleartext (ct)

cleartext  
ct  

`command`

Clear text output and reset its insertion position. In PicoCalc split view the insertion position returns to the start of the visible text area.

**Example**:

```logo
?print [Temporary message]
?ct
```

## cursor

cursor

`operation`

Read the text insertion position as `[column row]`. Coordinates are zero-based. See [setcursor](#setcursor) to choose where the next character appears.

**Example**:

```logo
?setcursor [7 26]
?show cursor
[7 26]
```

## fullscreen (fs)

fullscreen  
fs  

`command`

Show the graphics canvas across the PicoCalc display. Logo can still execute commands while the text buffer is hidden. Use [splitscreen](#splitscreen-ss) to see text with graphics.

**Example**:

```logo
?fs
?fd 23
?ss
```

## refresh

refresh  

`command`

`refresh` presents any pending graphics drawing on the display immediately. Use it in manual refresh mode (see [setrefresh](#setrefresh)) to control exactly when each frame appears - for example, once per pass around a game loop, after all the drawing for that frame is done.

`refresh` works in either refresh mode and does not change the mode. In automatic mode it is rarely needed, since drawing is presented as it happens.

**Example**:

```logo
?setrefresh "manual
?repeat 100 [fd 2 rt 3.6 refresh]
?setrefresh "auto
```

## refreshmode

refreshmode  

`operation`

`refreshmode` outputs the word `auto`, `manual` or `sync`, naming the current display refresh policy (see [setrefresh](#setrefresh)).

**Example**:

```logo
?print refreshmode
auto
```

## setcursor

setcursor [_columnnumber_ _linenumber_]  

`command`

Position the next text output by column and row. PicoCalc accepts columns 0–39 and rows 0–31. In split view, rows 24–31 are visible. An off-view row can still receive text, which becomes visible in [textscreen](#textscreen-ts). Printing a newline on row 31 scrolls the text.

**Example**:

```logo
?setcursor [4 25]
?type [Ready]
```

## setrefresh

setrefresh "auto  
setrefresh "manual  
setrefresh "sync  
(setrefresh "sync _rate_)  

`command`

`setrefresh` selects how graphics drawing reaches the display.

In `auto` mode (the default), Logo presents drawing on the display as it happens. In `manual` mode, drawing accumulates off-screen and nothing appears until you say [refresh](#refresh) - useful for building a complex picture that should appear all at once, or for pacing the frames of a game or animation yourself.

`sync` mode is `manual` with an even cadence built in for games and animation. Drawing still accumulates off-screen, but each pass of your loop ends with [sync](#sync) instead of `refresh`: `sync` presents the frame and then waits until the next frame boundary, so the loop runs at a steady _rate_ (frames per second) no matter how much work any one frame did. Without a _rate_ the default is 30; supply your own with the parenthesised form, for example `(setrefresh "sync 25)`. Pacing to a fixed boundary - rather than sleeping a fixed amount after each frame with [wait](#wait) - is what keeps motion smooth, the way a game locked to the television's vertical blank did.

So that a program cannot leave the screen out of date (or the prompt paced) after it stops, Logo restores `auto` mode when an error stops your program, when it runs `throw "toplevel`, or when you clear the screen with `cs`.

**Example**:

```logo
; Draw a complex scene off-screen, then show it all at once
?setrefresh "manual
?repeat 36 [repeat 8 [fd 40 rt 45] rt 10]
?refresh
?setrefresh "auto

; Run a game loop at a steady 30 frames per second
?setrefresh "sync
?until [key?] [update.world  draw.world  sync]
?setrefresh "auto
```

## sync

sync  

`command`

`sync` presents any pending graphics drawing on the display (exactly like [refresh](#refresh)) and then, in `sync` refresh mode, waits until the next frame boundary so your loop keeps the steady rate set with [setrefresh](#setrefresh) `"sync`. Call it once per pass around a game or animation loop, after all the drawing for that frame is done.

Because `sync` waits for a boundary measured from a fixed cadence - not for a fixed delay after variable work, as [wait](#wait) would - the loop advances at an even rate even when some frames do more work than others, so motion stays smooth. If a frame overruns its budget `sync` does not wait and does not try to catch up; the loop simply runs late from there.

Outside `sync` mode (or on a device with no clock) `sync` just presents the frame and returns at once, so it is a safe drop-in for [refresh](#refresh).

**Example**:

```logo
?setrefresh "sync           ; 30 frames per second
?until [key?] [
?  ask 0 [fd 3]
?  sync
?]
?setrefresh "auto
```

## splitscreen (ss)

splitscreen  
ss  

`command`

`splitscreen` devotes the top 24 lines of the screen to graphics and the bottom eight lines to text. The eight are lines 24 to 31 of the text screen; see [`setcursor`](#setcursor) for putting text on them.

**Example**:

```logo
?ss
?repeat 4 [fd 80 rt 90]
```

## textscreen (ts)

textscreen  
ts  

`command`

Show the whole PicoCalc text buffer. Turtle instructions still update the graphics canvas in the background. Return to [fullscreen](#fullscreen-fs) or [splitscreen](#splitscreen-ss) to see that drawing.

**Example**:

```logo
?ts
?fd 19
?ss
```


===

# Words and Lists

## butfirst (bf)

butfirst _object_  
bf _object_

`operation`

`butfirst` outputs all but the first element of _object_. `butfirst` of the empty word or the empty list is an error.

**Examples**:

```logo
?pr butfirst "hello
ello
?show butfirst [a b c d]
[b c d]
```

## butlast (bl)

butlast _object_  
bl _object_

`operation`

`butlast` outputs all but the last element of _object_.

**Examples**:

```logo
?pr butlast "windmills
windmill
?show butlast [a b c d]
[a b c]
```

## first

first _object_

`operation`

`first` outputs the first element of _object_. `first` of the empty word or the empty list is an error. Note that `first` of a word is a single character; `first` of a list can be a word or a list.

**Examples**:

```logo
?pr first "hello
h
?show first [a b c d]
a
```

## replace

replace _integer_ _object_ _value_

`operation`

`replace` returns a new list with the element of _object_ whose position within _object_ corresponds to _integer_ replaced with _value_. For example, if _integer_ is 3, `replace` returns a list with the third element in the object replaced with _value_. _Object_ is a word or a list. An error occurs if _integer_ is greater than the length of _object_ or if _object_ is the empty word or list.

**Examples**:

```logo
?pr replace 2 "dig "u
dug
?show replace 4 [a b c d] "x
[a b c x]
?make "greet "hello
?pr replace 1 :greet uppercase item 1 :greet
Hello
```

## .setfirst

.setfirst _list_ _value_

`command`

`.setfirst` destructively replaces the first member of _list_ with _value_, changing the list in place instead of returning a new one. _List_ must be a non-empty list. Because lists share structure - [`butfirst`](#butfirst-bf) returns the tail of a list without copying it - a cursor obtained with `butfirst` refers to the same cells as the original, and `.setfirst` through that cursor is visible in the original. This makes it possible to update one element of a long list without allocating a new list; unlike [`replace`](#replace), which builds and returns a fresh list, `.setfirst` outputs nothing.

The leading dot marks `.setfirst` as dangerous: overwriting a cell that other structure depends on, or using it to build a circular list, corrupts those references. Prefer [`replace`](#replace) unless you specifically need in-place mutation.

**Examples**:

```logo
?make "l [a b c]
?.setfirst :l "x
?show :l
[x b c]
?make "flags [1 1 1 1]
?.setfirst (butfirst butfirst :flags) 0
?show :flags
[1 1 0 1]
```

## .setbf

.setbf _list_ _value_

`command`

`.setbf` destructively replaces the butfirst (the tail) of _list_ with _value_, in place. _List_ must be a non-empty list and _value_ must be a list, since the tail of a list is itself a list. Setting the tail to the empty list truncates _list_ to a single member. Like [`.setfirst`](#setfirst), `.setbf` outputs nothing and mutates every list that shares the affected cell.

The leading dot marks `.setbf` as dangerous: pointing the tail back into the same list builds a circular list, which most list operations cannot handle.

**Examples**:

```logo
?make "l [a b c]
?.setbf :l [x y]
?show :l
[a x y]
?.setbf :l []
?show :l
[a]
```

## .setitem

.setitem _integer_ _list_ _value_

`command`

`.setitem` destructively replaces the member of _list_ at position _integer_ (counting from 1) with _value_, in place - the same result as walking to that member with [`butfirst`](#butfirst-bf) and applying [`.setfirst`](#setfirst), but the walk is done for you. An error occurs if _integer_ is less than 1 or greater than the length of _list_. Unlike [`replace`](#replace), which returns a fresh list, `.setitem` outputs nothing and allocates no list cells, so it can update one member of a long list cheaply. It is not free of *word* storage, though: storing a number the workspace has not held before interns it, which costs word-table bytes that only [`recycle`](#recycle) returns. Writing the same value back costs nothing, so a slot holding a bounded counter settles and a slot holding an ever-growing one does not — check [`atoms`](#atoms), not [`nodes`](#nodes), when budgeting a loop that writes numbers into lists.

The leading dot marks `.setitem` as dangerous for the same reason as the other in-place setters: it overwrites a shared cell.

**Examples**:

```logo
?make "l [a b c d]
?.setitem 3 :l "x
?show :l
[a b x d]
```

## item

item _integer_ _object_

`operation`

`item` outputs the element of _object_ whose position within _object_ corresponds to _integer_. For example, if _integer_ is 3, `item` outputs the third element in the object. _Object_ is a word or a list. An error occurs if _integer_ is greater than the length of _object_ or if _object_ is the empty word or list.

**Examples**:

```logo
?pr item 4 "windmills
d
?show item 2 [a b c d]
b
```

## last

last _object_

`operation`

`last` outputs the last element of _object_. `last` of the empty word or the empty list is an error.

**Examples**:

```logo
?pr last "Maple
e
?show last [a b c d]
d
```

## member

member _object1_ _object2_

`operation`

`member` outputs the part of _object2_ in which _object1_ is the first element. If _object1_ is not an element of _object2_, `member` outputs the empty list or the empty word. This operation is useful for accessing information in a file or for sorting long lists.

**Examples**:

```logo
?show member "b [a b c d]
[b c d]
?pr member "x "example
xample
?show member "x [a b c d]
[]
?pr member ". 3.14159
.14159
```

## pick

pick _object_

`operation`

`pick` outputs a randomly chosen element of _object_: an element of a list, or a character of a word. An error occurs if _object_ is empty.

**Examples**:

```logo
?pr pick [butter\ tart nanaimo\ bar beavertail]
nanaimo bar
?pr pick "abcdef
d
```

## remdup

remdup _object_

`operation`

`remdup` outputs a copy of _object_ with duplicate members removed: the elements of a list, or the characters of a word. When two or more members are equal, only the last one is kept, so the survivors appear in the order of their final occurrence. As with `equal?`, words are compared without regard to case.

**Examples**:

```logo
?show remdup [a b a c b]
[a c b]
?pr remdup "mississippi
mspi
```

## remove

remove _thing_ _object_

`operation`

`remove` outputs a copy of _object_ with every member equal to _thing_ removed: the elements of a list, or the characters of a word. Because the members of a word are its characters, _thing_ removes characters only when it is itself a single character. As with `equal?`, the comparison ignores case.

**Examples**:

```logo
?show remove "b [a b c b d]
[a c d]
?pr remove "l "hello\ world
heo word
```

## reverse

reverse _object_

`operation`

`reverse` outputs _object_ with its elements in the opposite order: the elements of a list, or the characters of a word. Elements that are themselves lists are not reversed internally.

**Examples**:

```logo
?show reverse [a b c d]
[d c b a]
?pr reverse "stressed
desserts
?show reverse [a [b c] d]
[d [b c] a]
```

## shuffle

shuffle _object_

`operation`

`shuffle` outputs _object_ with its elements rearranged in random order: the elements of a list, or the characters of a word. Every element of the input appears exactly once in the output.

**Example**:

```logo
?show shuffle [1 2 3 4 5]
[3 1 5 2 4]
```

## sort

sort _object_

`operation`

`sort` outputs _object_ with its elements in ascending order: the elements of a list, or the characters of a word. Every element of a list must be a word - an element that is itself a list is an error. When every word is a number the elements are ordered numerically, otherwise they are ordered lexicographically - the order [`before?`](#before-beforep) uses, comparing ASCII values, so uppercase sorts before lowercase. Elements that compare equal keep their original relative order. The characters of a word are always ordered by ASCII value, which for digits is the numeric order anyway.

**Examples**:

```logo
?show sort [30 4 100 2]
[2 4 30 100]
?show sort [pear Apple banana]
[Apple banana pear]
?pr sort "stressed
deerssst
```

## fput

fput _object_ _list_

`operation`

The `fput` (for first put) operation outputs a new list formed by putting _object_ at the beginning of _list_.

**Example**:

```logo
?show fput "a [b c d]
[a b c d]
```

## list

list _object1_ _object2_  
(list _object1_ _object2_ _object3_ _object4_ ...)

`operation`

The `list` operation outputs a list whose elements are _object1_, _object2_, and so on.

**Examples**:

```logo
?show (list "d "o "g)
[d o g]
? show list "Hello "there
[Hello there]
```

## lput

lput _object_ _list_

`operation`

The `lput` (for last put) operation outputs a new list formed by putting _object_ at the end of _list_.

**Example**:

```logo
?show lput "d [a b c]
[a b c d]
```

## parse

parse _word_

`operation`

`parse` outputs a list that is obtained from parsing _word_. `parse` is useful for converting the output of [`readword`](#readword-rw) into a list.

**Example**:

```logo
?show parse "a\ b\ c\ d
[a b c d]
```

When `parse` tokenizes a word that contains vertical bars (see
[Vertical Bars](#vertical-bars)), the bars do not appear in the result but the
characters between them are tokenized as though they were letters. So a word
read by [`readword`](#readword-rw) that contains `|a b|` parses into the
single word `a b`.

## sentence (se)

sentence _object1_ _object2_  
(sentence _object1_ _object2_ _object3_ ...)  
se _object1_ _object2_  
(se _object1_ _object2_ _object3_ ...)  

`operation`

`sentence` outputs a list made up of the contents in its inputs.

**Examples**:

```logo
?show (sentence "a [b c] "d)
[a b c d]
?show se "hello "world
[hello world]
```

## word

word _word1_ _word2_  
(word _word1_ _word2_ _word3_ ...)  

`operation`

`word` outputs a word made up of its inputs.

A word normally holds up to 255 characters. On a board with PSRAM (the
Pimoroni Pico Plus 2 W) `word` may build a [`longer result`](#supported-pico-boards);
on boards without PSRAM a result over 255 characters raises an out-of-space
error rather than being truncated.

**Examples**:

```logo
?pr (word "Hello, char 32  "world!)
Hello, world!
?pr word "123 "456
123456
?pr word 10 0 + 1
101
```

## ascii

ascii _character_  

`operation`

`ascii` outputs the American Standard Code for Information Interchange (ASCII) code for _character_. If the input word contains more than one character, `ascii` uses only its first character. Also see [`char`](#char).


**Examples**:

```logo
?pr ascii "A
65
?pr ascii "z
122
```

## before? (beforep)

before? _word1_ _word2_  
beforep _word1_ _word2_  

`operation`

`before?` outputs `true` if _word1_ comes before _word2_. To make the comparison, Logo uses the ASCII codes of the characters in the words. Note that all uppercase letters come before all lowercase letters.


**Examples**:

```logo
?pr before? "Apple "Banana
true
?pr before? "apple "Banana
false
?pr before? "Cat "cat
true
```

## char

char _integer_  

`operation`

The `char` operation outputs the character whose ASCII code is _integer_. An error occurs if _integer_ is not the ASCIl code for any character.

**Examples**:

```logo
?pr char 65
A
?pr char 122
z
```

## count

count _object_  

`operation`

`count` outputs the number of elements in _object_, which is a word or a list.

**Examples**:

```logo
?pr count "hello
5
?pr count [a b c d]
4
```

## empty? (emptyp)

empty? _object_  
emptyp _object_  

`operation`

`empty?` outputs `true` if _object_ is the empty word or the empty list; otherwise it outputs `false`.

**Examples**:

```logo
?pr empty? "
true
?pr empty? []
true
?pr empty? "abc
false
?pr empty? [a b c]
false
```

## equal? (equalp)

equal? _object1_ _object2_  
equalp _object1_ _object2_  

`operation`

`equal?` outputs `true` if _object1_ and _object2_ are equal numbers, identical words, or identical lists; otherwise `equal?` outputs `false`. This operation is equivalent to the equal sign (`=`).

Words are compared without regard to case, just as Logo treats names: `equal? "Hello "hello` outputs `true`. Lists are compared element by element under the same rule. (To compare words by their exact character codes, use [`before?`](#before-beforep), which compares ASCII values.) For the opposite test, use [`notequal?`](#notequal-notequalp).

**Examples**:

```logo
?pr equal? "hello "hello
true
?pr equal? "Hello "hello
true
?pr equal? [a b c] [a b c]
true
?pr equal? 10 10
true
?pr equal? "hello "world
false
?pr equal? [a b c] [a b d]
false
?pr equal? 10 20
false
```

## list? (listp)

list? _object_  
listp _object_  

`operation`

`list?` outputs `true` if _object_ is a list; otherwise it outputs `false`.

**Examples**:

```logo
?pr list? [a b c]
true
?pr list? "hello
false
?pr list? 123
false
```

## member? (memberp)

member? _object1_ _object2_  
memberp _object1_ _object2_  

`operation`

`member?` outputs `true` if _object1_ is an element of _object2_; otherwise it outputs `false`.

**Examples**:

```logo
?pr member? "b [a b c d]
true
?pr member? "b "example
false
?pr member? ". 3.14159
true
```

## notequal? (notequalp)

notequal? _object1_ _object2_  
notequalp _object1_ _object2_  

`operation`

`notequal?` outputs `true` if _object1_ and _object2_ are not equal; otherwise it outputs `false`. It is the opposite of [`equal?`](#equal-equalp) in every case, and follows the same rules: numbers are compared by value, words without regard to case, and lists element by element.

**Examples**:

```logo
?pr notequal? "hello "world
true
?pr notequal? "Hello "hello
false
?pr notequal? [a b c] [a b d]
true
?pr notequal? 10 10
false
?if notequal? :flavour "ketchup [pr [Not the right chips]]
Not the right chips
```

## number? (numberp)

number? _object_  
numberp _object_  

`operation`

`number?` outputs `true` if _object_ is a number; otherwise it outputs `false`.

**Examples**:

```logo
?pr number? 123
true
?pr number? "hello
false
?pr number? [a b c]
false
```

## word? (wordp)

word? _object_  
wordp _object_  

`operation`

`word?` outputs `true` if _object_ is a word; otherwise it outputs `false`. A self-quoted number is word.

**Examples**:

```logo
?pr word? "hello
true
?pr word? 123
true
?pr word? [a b c]
false
```

## lowercase

lowercase _word_  

`operation`

`lowercase` outputs _word_ in all lowercase letters.

**Examples**:

```logo
?pr lowercase "HelloWorld
helloworld
?pr lowercase "AB123
ab123
```

## uppercase

uppercase _word_  

`operation`

`uppercase` outputs _word_ in all uppercase letters.

**Examples**:

```logo
?pr uppercase "HelloWorld
HELLOWORLD
?pr uppercase "ab123
AB123
```


===

# Variables

## local

local _name_  
local _list_  

`command`

The `local` command makes its input(s) local to the procedure within which the `local` occurs. A local variable is accessible only to that procedure and to procedures it calls; in this regard it resembles inputs to the procedure.

**Example**:

```logo
?to greet
>local "snack
>make "snack "butter\ tart
>pr se [Saved for later:] :snack
>end
?greet
Saved for later: butter tart
?pr name? "snack
false
```

## localmake

localmake _name_ _object_  

`command`

The `localmake` command makes _name_ local to the procedure within which it occurs and gives it the value _object_, in one step. It is equivalent to `local "name` followed by `make "name object`.

**Example**:

```logo
?to greet
>localmake "snack "butter\ tart
>pr se [Saved for later:] :snack
>end
?greet
Saved for later: butter tart
?pr name? "snack
false
```

## make

make _name_ _object_  

`command`

The `make` command puts _object_ in _name_'s container, that is, it gives the variable name the value object.

**Example**:

```logo
?make "team "house\ league
?pr :team
house league
```

## name

name _object_ _name_  

`command`

The `name` command puts _object_ in _name_'s container, that is, it gives the variable name the value object.

`name` is equivalent to [`make`](#make) with the order of the inputs reversed. Thus `name "welder "job` has the same effect as `make "job "welder`.

**Example**:

```logo
?name "double\ double "order
?pr :order
double double
```

## name? (namep)

name? _word_  
namep _word_  

`operation`

`name?` outputs `true` if _word_ has a value, that is, if `:word` exists; it outputs `false` otherwise.

**Example**:

```logo
?make "permit "yes
?pr name? "permit
true
?pr name? "ticket
false
```

## thing

thing _name_  

`operation`

`thing` outputs the thing in the container _name_, that is, the value of the variable _name_. `thing "any` is equivalent to `:any`.

**Example**:

```logo
?make "forecast "flurries
?pr thing "forecast
flurries
?pr :forecast
flurries
```



===

# Arithmetic Operations

## abs

abs _number_

`operation`

Outputs the absolute _number_. If _number_ less than zero the negative of _number_ is returned.

**Example**:

```logo
; Absolute value of a wind-chill complaint
?pr abs -40
40
```

## arctan

arctan _number_  
(arctan _x_ _y_)  

`operation`

With one input, outputs the arctangent of _number_ in degrees.

With two inputs, `(arctan x y)` outputs the arctangent of _y_/_x_ in degrees, using the signs of both inputs to place the result in the full range from -180 to 180. Unlike the one-input form, it is defined when _x_ is zero.

**Examples**:

```logo
?pr arctan 1
45
?pr (arctan -1 1)
135
```

## cos

cos _number_  

`operation`

Outputs the cosine of _number_ in degrees.

**Examples**:

```logo
?pr cos 0
1
?pr cos 60
0.5
```

## difference

difference _number1_ _number2_  

`operation`

Outputs _number2_ subtracted from _number1_.

**Example**:

```logo
; Difference between two snow-route ticket numbers
?pr difference 705 416
289
```

## exp

exp _exponent_

`operation`

Outputs _e_ raised to the power of _exponent_.

**Example**:

```logo
?pr exp 1
2.71828
```

## form

form _number_ _width_ _decimalplaces_

`operation`

`form` outputs a word representing _number_ formatted to fit in a field of _width_ characters with _decimalplaces_ digits to the right of the decimal point. If _decimalplaces_ is zero, no decimal point is included. The number is rounded to the specified number of decimal places.

If _number_ is negative, the minus sign takes up one position in the field. If _number_ is too large to fit in the specified width, `form` outputs a string using the minimum length required for _number_ with _decimalplaces_.

If _width_ is less than or equal to zero, or if _decimalplaces_ is less than zero, an error occurs.

**Examples**:

```logo
; Format the total after a farmers market pierogi run
?pr word "$ form 1234.56 10 2
$   1234.56
?pr form -17.8 6 1
-17.8
```

## greater? (greaterp)

greater? _number1_ _number2_  
greaterp _number1_ _number2_  

`operation`

`greater?` outputs `true` if _number1_ is greater than _number2_; otherwise it outputs `false`. This operation is equivalent to the greater-than sign (`>`). An error occurs if either input is not a number. Words that spell a number are accepted, as they are everywhere else in Logo; words that do not are refused, as are lists.

**Examples**:

```logo
?pr greater? 5 4
true
?pr greater? 4 4
false
?pr greater? -2 -1.5
false
?pr greater? "Apple 4
greater? doesn't like Apple as input
```

## greaterequal? (greaterequalp)

greaterequal? _number1_ _number2_  
greaterequalp _number1_ _number2_  

`operation`

`greaterequal?` outputs `true` if _number1_ is greater than or equal to _number2_; otherwise it outputs `false`. Pico Logo has no `>=` operator, so this is the way to write that test. An error occurs if either input is not a number. Words that spell a number are accepted, as they are everywhere else in Logo; words that do not are refused, as are lists.

**Examples**:

```logo
?pr greaterequal? 5 4
true
?pr greaterequal? 4 4
true
?pr greaterequal? 3 4
false
?pr greaterequal? "Apple 4
greaterequal? doesn't like Apple as input
?if greaterequal? :temperature 0 [pr [The rink is melting]]
The rink is melting
```

## int

int _number_  

`operation`

Returns the integer part of _number_; any decimal part is stripped off. No rounding occurs when `int` is used (contrast this with the [`round`](#round) operation described later in this chapter).

**Examples**:

```logo
; Truncate a temperature reading
?pr int -17.8
-17
?pr int 3.9
3
```

## intquotient

intquotient _integer1_ _integer2_  

`operation`

`intquotient` outputs the result of dividing _integer1_ by _integer2_, truncated to an integer. An error occurs if _integer2_ is zero. If either input is a decimal number, it is truncated.

**Example**:

```logo
; How many full four-person curling teams from 18 players?
?pr intquotient 18 4
4
```

## less? (lessp)

less? _number1_ _number2_  
lessp _number1_ _number2_  

`operation`

`less?` outputs `true` if _number1_ is less than _number2_; otherwise it outputs `false`. This operation is equivalent to the less-than sign (`<`). An error occurs if either input is not a number: a word spells a number only if it is written the way Logo writes one, so `less? "3 4` is fine but `less? "three 4` is an error.

**Examples**:

```logo
?pr less? 3 4
true
?pr less? 4 4
false
?pr less? -1.5 -2
false
?pr less? "Apple 4
less? doesn't like Apple as input
```

## lessequal? (lessequalp)

lessequal? _number1_ _number2_  
lessequalp _number1_ _number2_  

`operation`

`lessequal?` outputs `true` if _number1_ is less than or equal to _number2_; otherwise it outputs `false`. Pico Logo has no `<=` operator, so this is the way to write that test. An error occurs if either input is not a number. Words that spell a number are accepted, as they are everywhere else in Logo; words that do not are refused, as are lists.

**Examples**:

```logo
?pr lessequal? 3 4
true
?pr lessequal? 4 4
true
?pr lessequal? 5 4
false
?pr lessequal? "Apple 4
lessequal? doesn't like Apple as input
?make "call 1
?do.while [pr :call  make "call :call + 1] [lessequal? :call 3]
1
2
3
```

## ln

ln _number_

`operation`

Outputs natural logarithm of _number_. An error is returned if _number_ is less than or equal to zero.

**Example**:

```logo
?pr ln 1
0
?pr ln exp 1
1
```

## log

log _number_

`operation`

Outputs the base-10 logarithm of _number_. An error is returned if _number_ is less than or equal to zero.

**Example**:

```logo
?pr log 100
2
?pr log 1000
3
```

## modulo

modulo _integer1_ _integer2_  

`operation`

Outputs the remainder of dividing _integer1_ by _integer2_ using floor division, so the result takes the sign of _integer2_. This differs from [`remainder`](#remainder), whose result takes the sign of _integer1_. An error is returned if _integer2_ is zero.

**Examples**:

```logo
?pr modulo -7 3
2
?pr remainder -7 3
-1
```

## product

product _number1_ _number2_  
(product _number1_ _number2_ _number3_ ...)  

`operation`

Outputs the product of its inputs. It is equivalent to the `*` infix-form operation. With one input, `product` outputs its input.

**Example**:

```logo
; Approximate area of a curling sheet in square metres
?pr product 5 45
225
```

## pwr

pwr _base_ _exponent_

`operation`

Outputs _base_ raised to the power of _exponent_.

**Example**:

```logo
?pr pwr 2 10
1024
```

## quotient

quotient _number1_ _number2_  

`operation`

Outputs the result of dividing _number1_ by _number2_. It is equivalent to the `/` infix-form operation. _Number2_ must not be zero. If it is, an error occurs.

**Example**:

```logo
; How many 250 ml cups are in a 1 litre carton of chocolate milk?
?pr quotient 1000 250
4
```

## random

random _integer_  

`operation`

Outputs a random non-negative integer less than _integer_. Results come from the device's hardware random source, so every run is different; see [`rerandom`](#rerandom) to make them reproducible instead.

**Example**:

```logo
; Pick a random seat row at the community rink
?pr random 20
7
```

## rerandom

rerandom  
(rerandom _integer_)

`command`

Normally [`random`](#random), [`pick`](#pick), and [`shuffle`](#shuffle) draw from the device's hardware random source, so their results are unpredictable. `rerandom` switches them to a reproducible sequence: after running `rerandom`, the same sequence of results follows every time. Give an _integer_ input to select among different reproducible sequences. The effect lasts until the device is restarted.

`rerandom` is useful for replaying a game or a bug exactly, and for producing the same results on every device in a classroom.

**Example**:

```logo
?(rerandom 7)
?pr random 100
47
?pr random 100
92
?(rerandom 7)
?pr random 100
47
```

## remainder

remainder _integer1_ _integer2_  

`operation`

Outputs the remainder obtained when _integer1_ is divided by _integer2_. The remainder is always an integer. If _integer1_ and _integer2_ are integers, this is _integer1_ mod _integer2_. If _integer1_ and _integer2_ are not integers, they are truncated. _Integer2_ must not be zero. If it is, an error occurs.

**Example**:

```logo
; What is the remainder when dividing 17 by 5?
?pr remainder 17 5
2
```

## round

round _number_  

`operation`

Outputs _number_ rounded off to the nearest integer. The maximum integer is 2,147,483,647.

**Examples**:

```logo
; Round a temperature in Celsius
?pr round -17.3
-17
?pr round -17.6
-18
```

## sin

sin _number_  

`operation`

Outputs the sine of _number_ in degrees.

**Examples**:

```logo
?pr sin 30
0.5
?pr sin 90
1
```

## sqrt

sqrt _number_  

`operation`

Outputs the square root of _number_. The value _number_ must not be negative or an error will occur.

**Example**:

```logo
; Square root of a 13 by 13 scarf pattern
?pr sqrt 169
13
```

## sum

sum _number1_ _number2_  
(sum _number1_ _number2_ _number3_ ...)  

`operation`

Outputs the sum of its inputs. `sum` is equivalent to the `+` infix-form operation. With one input, `sum` outputs its input.

**Examples**:

```logo
; Coffee plus a maple dip
?pr sum 2.15 1.45
3.6
?pr (sum 1 2 3 4 5 6 7 8 9 10)
55
```

## tan

tan _number_  

`operation`

Outputs the tangent of _number_ in degrees.

**Example**:

```logo
?pr tan 45
1
```

===

# Conditionals and Control of Flow

## true

true  

`operation`

Outputs `"true`. In Logo, boolean truth is represented by the word `true`. 

**Example**:

```logo
?pr true
true
?pr equal? true true
true
```

## false

false  

`operation`

Outputs `"false`. In Logo, boolean false is represented by the word `false`.

**Example**:

```logo
?pr false
false
?pr equal? true false
false
```

## ;

; _comment_

`command`

The semicolon (`;`) indicates that the rest of the line is a comment. Logo ignores everything on the line after the semicolon. You can use comments to explain what your procedures do.

Example:

```logo
to square :number
  ; [This procedure outputs the square of :number]
  output :number * :number
end
```

## if

if _predicate_ _list1_  
(if _predicate_ _list1_ _list2_)  

`command` or `operation`

If _predicate_ is `true`, Logo runs _list1_. If _predicate_ is `false`,Pico Logo runs _list2_ (if present). In either case, if the selected list outputs something, the `if` is an operation. If the list outputs nothing, the `if` is a command.

`if` as a command:

```logo
to decide
  if 0 = random 2 [op "yes]
  op "no
end

to decide
  (if 0 = random 2 [op "yes] [op "no])
end
```

`if` as an operation:

```logo
to decide
  output (if 0 = random 2 ["yes] ["no])
end
```

## ifelse

ifelse _predicate_ _list1_ _list2_

`command` or `operation`

`ifelse` is the same as `if` except that _list2_ must be present. If _predicate_ is `true`, Logo runs _list1_; if _predicate_ is `false`, Logo runs _list2_. In either case, if the selected list outputs something, the `ifelse` is an operation. If the list outputs nothing, the `ifelse` is a command.

Example:

```logo
to decide
  ifelse 0 = random 2 [op "yes] [op "no]
end
```

## iffalse (iff)

iffalse _list_  
iff _list_  

`command`

`iffalse` runs _list_ if the result of the most recent [`test`](#test) was `false`, otherwise it does nothing. Note that if [`test`](#test) has not been run in the same procedure or a superprocedure, or from top level, `iffalse` does nothing.

**Example**:

```logo
?to check.rink :status
>test equal? :status "open
>iftrue [pr [Sharpen your skates]]
>iffalse [pr [Try again after the thaw]]
>end
?check.rink "open
Sharpen your skates
?check.rink "soft
Try again after the thaw
```

## iftrue (ift)

iftrue _list_  
ift _list_  

`command`

`iftrue` runs _list_ if the result of the most recent [`test`](#test) was `true`, otherwise it does nothing. Note that if [`test`](#test) has not been run in the same procedure or a superprocedure, or from top level, `iftrue` does nothing.

**Example**:

```logo
?test name? "team
?ift [pr :team]
```

## test

test _predicate_  

`command`

`test` remembers whether _predicate_ is `true` or `false` for subsequent use by [`iftrue`](#iftrue-ift) or [`iffalse`](#iffalse-iff). Each `test` is local to the procedure in which it occurs.

**Example**:

```logo
?make "score 7
?test :score > 5
?ift [pr [Good draw, skip!]]
Good draw, skip!
```

## ignore

ignore _object_

`command`

The `ignore` command does nothing. It is useful when you want to call a procedure for its side effects only.

**Example**:

```logo
; Call random for a side effect, ignore the result
?ignore random 100
```

## co

co  

`command`

The `co` (for continue) command resumes running of a procedure after a [`pause`](#pause) or `ESC`, continuing from wherever the procedure paused.

**Example**:

```logo
?to survey
>pr [Enter rink snack:]
>pause
>pr [Thank you!]
>end
?survey
Enter rink snack:
survey? pr "fries
fries
survey? co
Thank you!
```

## output (op)

output _object_  
op _object_  

`command`

The `output` command is meaningful only when it is within a procedure, not at top level. It makes _object_ the output of your procedure and returns control to the caller. Note that although `output` is itself a command, the procedure containing it is an operation because it has an output. Compare with [`stop`](#stop).

**Example**:

```logo
?to topping :snack
>if equal? :snack "fries [output "gravy]
>if equal? :snack "pierogi [output "sour\ cream]
>if equal? :snack "toast [output "peameal]
>output "Unknown
>end
?pr topping "fries
gravy
?pr topping "pierogi
sour cream
```

## pause

pause  

`command` or `operation`

The `pause` command is meaningful only when it is within a procedure, not at top level. It suspends running of the procedure and tells you that you are pausing; you can then type instructions interactively. To indicate that you are in a pause and not a t top level, the prompt character changes to the name of the procedure you were in, followed by a question mark. During a pause, `BRK` does not work; the only way to return to top level during a pause is to run `throw toplevel`.

The procedure may be resumed by typing [`co`](#co).

**Example**:

```logo
?to inspect
>pr [Pausing for inspection...]
>pause
>pr [Resumed!]
>end
?inspect
Pausing for inspection...
inspect? pr "debugging
debugging
inspect? co
Resumed!
```

## stop

stop  

`command`

The `stop` command stops the procedure that is running and returns control to the caller. This command is meaningful only when it is within a procedure-not at top level. Note that a procedure containing `stop` is a command. Compare `stop` with [`output`](#output-op).

**Example**:

```logo
?to check.temp :celsius
>if :celsius > 0 [pr [Above freezing - no parka needed] stop]
>pr [Below freezing - wear your toque!]
>end
?check.temp 5
Above freezing - no parka needed
?check.temp -20
Below freezing - wear your toque!
```

## wait

wait _integer_  

`command`

`wait` tells Logo to wait for _integer_ milliseconds.

**Example**:

```logo
; Pause for 1 second between messages
?pr [Kettle on...]
?wait 1000
?pr [Tea is steeped!]
```

## catch

catch _name_ _list_  

`command`

`catch` runs _list_. If a [`throw`](#throw) _name_ command is called while _list_ is run, control returns to the first statement after the `catch`. The _name_ is used to match up a [`throw`](#throw) with a `catch`. For instance, `catch "chair [whatever]` catches a `throw "chair` but not a `throw "table`.

There is one special case. `catch "error` catches an error that would otherwise print an error message and return to top level. If an error is caught, the message that Logo would normally print isn't printed. See the explanation of [`error`](#error) in this section to find out how to tell what the error was.

**Example**:

```logo
?to safe.divide :a :b
>catch "error [output :a / :b]
>pr se [Error:] item 2 error
>output 0
>end
?pr safe.divide 10 2
5
?pr safe.divide 10 0
Error: Division by zero
0
```

## error

error  

`operation`

`error` outputs a four-element list containing information about the most recent error that has not had a message printed or output by `error`. If there was no such error, `error` outputs the empty list. The elements in the list are

- a unique number identifying the error
- a message explaining the error
- the name of the primitive causing the error, if any
- the name of the procedure within which the error occurred (the empty list, if top level).

Logo runs `throw "error [whenever]` an error occurs during the execution of a procedure. Control passes to top level unless a `catch "error` has been run. When an error is caught in this way, no error message is printed, and you can design your own.

Refer to [Error Messages](#appendix-d-error-messages) for a complete list of error messages and their meanings.

**Example**:

```logo
?catch "error [make "x 1/0]
?show error
[6 [Division by zero] quotient []]
```

## go

go _word_  

`command`

The `go` command transfers control to the instruction following [`label`](#label) _word_ in the same procedure.

**Example**:

```logo
?to count.loonies
>make "n 0
>label "loop
>make "n :n + 1
>pr :n
>if :n < 5 [go "loop]
>end
?count.loonies
1
2
3
4
5
```

## label

label _word_  

`command`

The `label` command itself does nothing. However, a [`go`](#go) _word_ passes control to the instruction following it. Note that _word_ must always be a literal word (that is, it must be preceded by a quotation mark).

**Example**:

```logo
?to countdown
>make "n 10
>label "start
>pr :n
>make "n :n - 1
>if :n > 0 [go "start]
>pr [Zamboni doors closed]
>end
```

## for

for _forcontrol_ _instructionlist_  

`command`

Use `[name start limit]` or `[name start limit step]` to count through a range. Supply the numeric bounds directly, or enclose a calculation for a bound in its own list. Logo determines the bounds and step before it starts the body. Inside the body, read the counter with a colon before its name.

With the step omitted, Logo counts by one toward the limit, including the starting value. A supplied step may be fractional and must be nonzero. A positive step visits values at or below the limit, and a negative step visits values at or above it. If the starting value already falls outside that range, the body never runs.

**Example**:

```logo
?for [mark 11 4 -3] [print :mark]
11
8
5
```

## do.while

do.while _list_ _predicatelist_

`command`

`do.while` runs _list_ repeatedly as long as _predicatelist_ is `true`. An error occurs if _predicatelist_ is not `true` or `false`. A `do.while` loop can be exited early by a [`throw`](#throw) or [`stop`](#stop) command. _list_ is always run at least once.

**Example**:

```logo
; Count ferry boarding calls
?make "call 1
?do.while [pr se [Call:] :call  make "call :call + 1] [lessequal? :call 3]
Call: 1
Call: 2
Call: 3
```

## while

while _predicatelist_ _list_

`command`

`while` tests _predicatelist_ and, if it is `true`, runs _list_. It then repeats this process until _predicatelist_ is `false`. An error occurs if _predicatelist_ is not `true` or `false`. A `while` loop can be exited early by a [`throw`](#throw) or [`stop`](#stop) command. _list_ may not be run at all if _predicatelist_ is initially `false`.

**Example**:

```logo
; Count days below freezing
?make "temp -17
?make "days 0
?while [:temp < 0] [make "days :days + 1  make "temp :temp + 3]
?pr :days
6
```

## do.until

do.until _list_ _predicatelist_

`command`

`do.until` runs _list_ repeatedly until _predicatelist_ is `true`. An error occurs if _predicatelist_ is not `true` or `false`. A `do.until` loop can be exited early by a [`throw`](#throw) or [`stop`](#stop) command. _list_ is always run at least once.

**Example**:

```logo
; Print ticks until the kettle boils
?make "ticks 0
?do.until [make "ticks :ticks + 1  pr :ticks] [:ticks = 5]
1
2
3
4
5
```

## until

until _predicatelist_ _list_

`command`

`until` tests _predicatelist_ and, if it is `false`, runs _list_. It then repeats this process until _predicatelist_ is `true`. An error occurs if _predicatelist_ is not `true` or `false`. An `until` loop can be exited early by a [`throw`](#throw) or [`stop`](#stop) command. _list_ may not be run at all if _predicatelist_ is initially `true`.

**Example**:

```logo
; Count loonies to ten
?make "score 0
?until [:score = 10] [make "score :score + 1]
?pr :score
10
```

## forever

forever _list_

`command`

`forever` runs _list_ repeatedly until interrupted by `Brk`, `F4` or `F9`. A `forever` loop can also be exited by a [`throw`](#throw) or [`stop`](#stop) command.

**Example**:

```logo
; Flash a warning until Brk is pressed
?to blink.warning
>forever [pr [Check ice conditions!]  wait 1000]
>end
```

## repeat

repeat _integer_ _list_  

`command`

`repeat` runs _list_ _integer_ times. An error occurs if _integer_ is negative can can be interrupted by `Brk`, `F4` or `F9`. A `repeat` loop can be exited early by a [`throw`](#throw) or [`stop`](#stop) command.

**Example**:

```logo
; Draw a square
?repeat 4 [fd 50 rt 90]
```

## repcount

repcount

`operation`

`recount` outputs the repetition count of the innermost current [`repeat`](#repeat) or [`forever`](#forever), starting from 1. If no [`repeat`](#repeat) or [`forever`](#forever) is active, outputs –1.

**Example**:

```logo
; Number three butter tart batches
?repeat 3 [pr se [Batch] repcount]
Batch 1
Batch 2
Batch 3
```

## run

run _list_  

`command` or `operation`

The `run` command runs _list_ as if typed in directly. If _list_ is an operation, then `run` outputs whatever _list_ outputs.

**Example**:

```logo
?run [pr [Mind the slush]]
Mind the slush
?make "action [pr "sorry]
?run :action
sorry
```

## runresult

runresult _list_  

`operation`

`runresult` runs _list_ as if typed in directly, like [`run`](#run), but reports whether it produced a value rather than passing the value along. If _list_ outputs a value, `runresult` outputs a one-member list containing that value; if _list_ runs a command that outputs nothing, `runresult` outputs the empty list. It is most useful for running a list whose contents you do not control, where you cannot know in advance whether it will output.

**Example**:

```logo
?show runresult [sum 2 3]
[5]
?show runresult [pr "done]
done
[]
```

## throw

throw _name_  

`command`

The `throw` command is meaningful only within the range of the [`catch`](#catch) command. An error occurs if no corresponding [`catch`](#catch) name is found. `throw toplevel` returns control to top level. Contrast with [`stop`](#stop).

See [`catch`](#catch). 

**Example**:

```logo
?to find.snack :list :target
>catch "found [
>  foreach :list [[p]
>    if equal? :p :target [pr se [Found:] :p  throw "found]
>  ]
>  pr [Snack not found]
>]
>end
?find.snack [chips squares nanaimo] "nanaimo
Found: nanaimo
```

## toplevel

toplevel

`operation`

Outputs `"toplevel`. [`throw`](#throw) `toplevel` to return control to the top level.

**Example**:

```logo
?to emergency.exit
>pr [Returning to top level!]
>throw toplevel
>end
```

## step

step _name_  
step _list_  

`command`

The `step` command takes the procedure indicated by _name_ or _list_ as input and lets you run them line by line. `step` pauses at each line of execution and continues only when you press any key on the keyboard.

**Example**:

```logo
?to greet
>pr [Hello]
>pr [from the rink]
>end
?step "greet
?greet
; Execution pauses after each line, press any key to continue
```

## trace

trace _name_  
trace _list_  

`command`

The `trace` command takes the procedures indicated by _name_ or _list_ as input and causes them to print tracing information when executed. It does not interrupt the execution of the procedure, but allows you to see the depth of the procedure stack during execution. `trace` is useful in understanding recursive procedures or complex programs with many subprocedures.

**Example**:

```logo
?to greet :name
>pr se [Hello] :name
>end
?trace "greet
?greet "Riley
==> greet [Riley]
Hello Riley
<== greet
```

## unstep

unstep _name_  
unstep _list_  

`command`

`unstep` restores the procedure(s) indicated by _name_ or _list_ back to their original states. After you step through a procedure (with [`step`](#step)), you must use `unstep` so that it will execute normally again.

**Example**:

```logo
?step "greet
; ... step through greet ...
?unstep "greet
; greet now runs at normal speed again
```

## untrace

untrace _name_  
untrace _list_  

`command`

Turn off tracing for a user procedure. Give a single name as a word, or supply a list of names to disable tracing for several procedures together. See [trace](#trace) to enable it again.

**Example**:

```logo
?to chime
>print [ding]
>end
?untrace "chime
?chime
ding
```


===

# List Processing

## apply

apply _procedure_ _inputlist_

`command` or `operation`

Call the named procedure or anonymous procedure once. Put its arguments in a list, in the order the procedure expects. A reporter's value comes back through `apply`. Calling a command has the command's usual effect.

**Example**:

```logo
?print apply "difference [19 7]
12
```

## foreach

foreach _data_ _procedure_  
(foreach _data1_ _data2_ ... _procedure_)

`command`

Visit the data in order and call the procedure supplied last. A list supplies its items, and a word supplies its characters. In the parenthesized form, supply one equally long sequence for each procedure parameter. Each call receives the values at the same position in those sequences.

**Example**:

```logo
?(foreach [gate dock] [3 8] [[place n] print list :place :n])
gate 3
dock 8
```

## map

map _procedure_ _data_  
(map _procedure_ _data1_ _data2_ ...)

`operation`

Call the procedure with successive items of the input. For several inputs, use parentheses and supply one sequence for each parameter. They must all have equal length, since each call takes the next item from every sequence.

A list as the first sequence collects the returned values into a new list. A word is traversed character by character. When the first sequence is a word, the procedure must return words or numbers that Logo can join into the result word.

**Example**:

```logo
?show (map "difference [12 21] [5 8])
[7 13]
?print map [[letter] word :letter :letter] "ink
iinnkk
```

## map.se

map.se _procedure_ _data_
(map.se _procedure_ _data1_ _data2_ ...)

`operation`

Use the same procedure and input sequences as [map](#map). The result is always a list. When a call produces a list, `map.se` takes its members individually. A word or number supplies one item, and an empty list supplies none. This lets a procedure expand or omit entries without leaving nested lists.

**Example**:

```logo
?show map.se [[n] list :n :n] [4 9]
[4 4 9 9]
```

## filter

filter _procedure_ _data_

`operation`

Keep each item for which the one-input predicate reports `true`. A `false` result drops the item. With a word, Logo tests the characters in order and joins the survivors into a word. With a list, it collects the surviving items in a list.

**Example**:

```logo
?show filter [[size] :size < 6] [8 2 5 9]
[2 5]
```

## find

find _procedure_ _data_

`operation`

Search from the beginning of the list or word. Call the one-input predicate on each item or character until it reports `true`, then return that item or character immediately. The result is `[]` when every test returns `false`.

**Example**:

```logo
?print find [[n] :n > 20] [9 24 32]
24
```

## reduce

reduce _procedure_ _data_

`operation`

`reduce` evaluates _procedure_ repeatedly to combine the members of _data_ into a single output. _Procedure_ must have two inputs. 

If _data_ has only one member, that member is output. If _data_ is empty, an error occurs. Otherwise, the last two members of _data_ are provided as inputs to _procedure_, and the output of _procedure_ is then combined with the previous member of _data_ by calling _procedure_ again. This process continues until all members of _data_ have been combined.

Examples:

```logo
?show reduce [[a b] :a + :b] [1 2 3 4]
10
?
```

```
?show reduce [[x y] word :x :y] [a b c d e]
abcde
?
```

```
?show reduce [[x y] [(pr "; :x ", :y)] [op :x + :y]] [1 2 3]
; 2 , 3
; 1 , 5
6
?
```

## crossmap

crossmap _procedure_ _listlist_  
(crossmap _procedure_ _data1_ _data2_ ...)

`operation`

Choose one item from each sequence and call the procedure with that choice. Logo collects one result per combination in a list, advancing the last sequence fastest. Sequences may differ in length. A word supplies individual characters. An empty sequence makes the result empty.

Write the sequences inside one outer list, or give them separately in the parenthesized form.

**Example**:

```logo
?show crossmap "word [[row bay] [2 5]]
[row2 row5 bay2 bay5]
```


===

# Modifying Procedures Under Program Control

## copydef

copydef _name_ _newname_  

`command`

`copydef` copies the definition of _name_, making it the definition of _newname_ as well.

**Example**:

```logo
?to kettle  pr [Tea is ready]  end
?copydef "kettle "thermos
?thermos
Tea is ready
```

## define

define _name_ _list_  

`command`

`define` makes list the definition of the procedure _name_. The first element of _list_ is a list of the inputs to _name_, with no colon (`:`) before the names.

If _name_ has no inputs, this must be the empty list. Each subsequent element is a list consisting of one line of the procedure definition. (This list does not contain `end`, because `end` is not part of the procedure definition.)

The second input to `define` has the same form as the output from [`text`](#text). `define` can redefine an existing procedure.

**Example**:

```logo
?define "notice [[item] [pr se [Found by the rink door:] :item]]
?notice "mitts
Found by the rink door: mitts
```

## defined? (definedp)

defined? _word_  
definedp _word_  

`operation`

`defined?` outputs `true` if word is the name of a user-defined procedure, `false` otherwise.

**Example**:

```logo
?to maple  pr [Leaf!]  end
?pr defined? "maple
true
?pr defined? "oak
false
```

## primitive? (primitivep)

primitive? _name_  
primitivep _name_  

`operation`

`primitive?` outputs `true` if name is the name of a primitive, `false` otherwise.

**Example**:

```logo
?pr primitive? "print
true
?pr primitive? "greet
false
```

## text

text _name_  

`operation`

The `text` primitive outputs the definition of _name_ as a list of lists, suitable for input to [`define`](#define).

**Example**:

```logo
?to notice :item
>pr se [Found by the rink door:] :item
>end
?show text "notice
[[item] [pr se [Found by the rink door:] :item]]
```

## primitives

primitives

`operation`

`primitives` outputs a list of the names of all primitives, in alphabetical order. This list includes the names of all operations and commands described in this reference, as well as some additional primitives that are not described here but are available for use in your programs. The list does not include the names of user-defined procedures.

**Example**:

```logo
?pr member? "print primitives
true
?pr member? "greet primitives
false
```

## help

help _name_  
(help)

`command`

`help` outputs a brief description of the primitive _name_: the type of primitive (command or operation), the inputs it takes, and a quick reminder of its purpose and use.

If _name_ is not the name of a primitive, `help` searches instead: it lists the primitives whose names contain _name_, or failing that, the primitives whose descriptions mention it. An error occurs only when nothing matches.

With no inputs, `(help)` lists every primitive, grouped by the chapters of this manual.

**Example**:

```logo
?help "rand
No help for rand. Related:
  random rerandom
?
```


===

# Logical Operations

## and

and _predicate1_ _predicate2_  
(and _predicate1_ _predicate2_ _predicate3_ ...)  

`operation`

Outputs `true` if all of its inputs are `true`. All inputs are evaluated.

**Example**:

```logo
?pr and true true
true
?make "sidewalk "icy
?make "salted true
?pr and equal? :sidewalk "icy :salted
true
?pr and true false
false
```

## not

not _predicate_  

`operation`

Outputs `true` if _predicate_ is `false`.  
Outputs `false` if _predicate_ is `true`.

**Example**:

```logo
?pr not true
false
?pr not false
true
?make "snowing false
?if not :snowing [pr [Patio season declared]]
Patio season declared
```

## or

or _predicate1_ _predicate2_  
(or _predicate1_ _predicate2_ _predicate3_ ...)  

`operation`

Outputs `true` if any of its inputs are `true`. All inputs are evaluated.

**Example**:

```logo
?pr or false false
false
?pr or false true
true
?make "snack "butter\ tart
?if or equal? :snack "butter\ tart equal? :snack "nanaimo\ bar [pr [Dessert table approved]]
Dessert table approved
```



===

# Bitwise Operations

## bitand

bitand _num1_ _num2_  
(bitand _num1_ _num2_ _num3_ ...)

`operation`

Compare the integers bit by bit. A result bit stays set only when every input has that bit set.

**Example**:

```logo
?print bitand 13 7
5
```

## bitor

bitor _num1_ _num2_  
(bitor _num1_ _num2_ _num3_ ...)

`operation`

Combine the set bits from all the integers. A position is one in the result if any input has a one there.

**Example**:

```logo
?print bitor 9 6
15
```

## bitxor

bitxor _num1_ _num2_  
(bitxor _num1_ _num2_ _num3_ ...)

`operation`

Combine the integers one bit position at a time. A result bit is one when an odd number of the inputs have a one at that position.

**Example**:

```logo
?print bitxor 6 3
5
```

## bitnot

bitnot _num_  

`operation`

Invert every bit of the integer. For a signed 32-bit value `n`, the result is `-1 - n`.

**Example**:

```logo
?print bitnot 6
-7
```

## ashift

ashift _num1_ _num2_  

`operation`

Treat the first integer as a signed 32-bit pattern. A positive count moves the bits left. A negative count moves them right and copies the sign bit into the positions opened on the left.

**Example**:

```logo
?print ashift -24 -2
-6
```

## lshift

lshift _num1_ _num2_  

`operation`

Shift the first integer's 32-bit pattern by the given count. Positive counts move bits left and negative counts move them right. Newly opened positions receive zeros in either direction.

**Example**:

```logo
?print lshift -16 -28
15
```


===

# The Outside World

## key? (keyp)

key?
keyp  

`operation`

`key?` outputs `true` if there is at least one character waiting to be read-that is, one that has been typed on the keyboard and not yet picked up by [`readchar`](#readchar-rc) or [`readlist`](#readlist-rl). `key?` outputs `false` if there are no such characters.

**Example**:

```logo
?to wait.for.key
>pr [Press any key to continue...]
>until [key?] []
>ignore rc
>end
```

## pollkeys

pollkeys  

`command`

`pollkeys` refreshes what [`keydown?`](#keydown-keydownp) and [`keyhit?`](#keyhit-keyhitp) report, and discards any characters waiting for [`readchar`](#readchar-rc).

[`readchar`](#readchar-rc) hands you a stream of characters at the keyboard's typing speed: nothing for a third of a second after a key goes down, then ten repeats a second, queued up in the order they were typed. That is what you want at a prompt and the wrong thing inside a game. A frame loop reading one character a frame takes them out slower than the keyboard puts them in, so the backlog grows and the game acts on a key the player has already let go of; and reading one character at a time means two keys can never be held at once.

`pollkeys` reads the keyboard's state instead of its history: which keys are down, right now. Call it once at the top of each frame. `keydown?` and `keyhit?` afterwards cost nothing, so you can ask about as many keys as your game has controls.

Because a game that polls key state never reads the characters those same keypresses produce, `pollkeys` throws them away. Call `pollkeys` once before your loop starts as well, so a keypress left over from a menu is not delivered to the first frame.

**Example**:

```logo
?to play
>pollkeys                    ; ignore whatever started the game
>until [:over] [frame]
>end
```

## keydown? (keydownp)

keydown? _code_  
keydownp _code_  

`operation`

`keydown?` outputs `true` if the key with ASCII code _code_ was held down at the last [`pollkeys`](#pollkeys), and `false` if it was not. It answers for as many frames as the player keeps the key down, which is what a control like steering or thrust wants.

The codes are the ones [`ascii`](#ascii) outputs for ordinary characters — 32 for the space bar, 112 for `p` — and for the keys that are not characters: 180 left arrow, 183 right arrow, 181 up arrow, 182 down arrow, 13 enter, 8 backspace, 177 escape. Shift, control and alt do not change the code: `keydown? 112` is true whether or not shift is down.

**Example**:

```logo
?to steer
>if keydown? 180 [left :turn.rate]
>if keydown? 183 [right :turn.rate]
>if keydown? 181 [thrust]
>end
```

## keyhit? (keyhitp)

keyhit? _code_  
keyhitp _code_  

`operation`

`keyhit?` outputs `true` if the key with ASCII code _code_ was pressed between the last two [`pollkeys`](#pollkeys), and `false` if it was not.

Where [`keydown?`](#keydown-keydownp) reports that a key is down, `keyhit?` reports that it went down: once per press, however long the player holds it. Use it for a control that should act once — firing a shot, pausing, choosing a menu item — and `keydown?` for one that should act continuously.

`keyhit?` also catches a tap that is over so quickly the key is no longer down by the time `pollkeys` runs, which [`keydown?`](#keydown-keydownp) cannot see at all.

**Example**:

```logo
?to poll.input
>pollkeys
>if keyhit? 112 [toggle.pause stop]   ; once per press of P
>if :paused [stop]
>if keydown? 181 [thrust]             ; every frame it is held
>if keyhit? 32 [fire]                 ; one shot per press of space
>end
```

## readchar (rc)

readchar  
rc  

`operation`

`readchar` outputs the first character typed at the keyboard or read from the current file or network connection. If you are reading from the keyboard and no character is waiting to be read, `readchar` waits until you type something.

`readchar` does not output a character if you are reading from a file and the end-of-file position is reached. In this case, `readchar` outputs an empty list. Note that `readchar` from the keyboard does not echo what you type on the screen.

If reading from a network connection and the read times out before a character is available, `readchar` outputs an empty list.  `readchar` will also output an empty list if the network connection is closed before a character is available.

If you are reading from the keyboard, you can set the high bit of the character being read by holding down either `Alt` key a you type the character. Setting the high bit adds 128 to the character.

**Example**:

```logo
?to get.answer
>pr [Press Y for Yes or N for No:]
>make "key rc
>if equal? :key "Y [pr [Oui!]  stop]
>pr [Non!]
>end
```

## readchars (rcs)

readchars _integer_  
rcs _integer_  

`operation`

The `readchars` operation outputs the first _integer_ number of characters typed at the keyboard or read from the current file or network connection. If you are reading from the keyboard and no characters are waiting to be read, `readchars` waits for you to type something.

If you are reading from a file and the end-of-file position reached before _integer_ characters are read, `readchars` outputs the characters read up to that point. If the end-of-file was reached before `readchars` was called, `readchars` outputs an empty list.

If reading from a network connection and the read times out before the requested number of characters are available, `readchars` outputs the characters read up to that point. If the network connection was closed before `readchars` was called, `readchars` outputs an empty list.

Note that `readchars` from the keyboard does not echo what you type on the screen.

Remember that a carriage return is read as a character.

If you are reading from the keyboard, you can set the high bit of the character being read by holding down either `Alt` key as you type the character. Setting the high bit adds 128 to character.

**Example**:

```logo
?to read.postal
>pr [Enter first 3 chars of postal code:]
>make "prefix rcs 3
>pr se [Prefix:] :prefix
>end
```

## readlist (rl)

readlist  
rl  

`operation`

The `readlist` operation reads a line of information from the current file or network connection and outputs the information in the form of a list. Normally, the source is the keyboard, where you type in information followed by a carriage return. This information is echoed on the screen. The command [`setread`](#setread) allows you to read from other files or network connections.

If you are reading from a file where the end-of-file position has already been reached, `readlist` outputs the empty word.

If you are reading from a network connection and the read times out before a line is available, `readlist` outputs the characters read up to that point. If the network connection was closed before `readlist` was called, `readlist` outputs an empty list.

**Example**:

```logo
?to ask.order
>pr [Enter rink snack order:]
>make "input rl
>pr se [You entered:] :input
>end
?ask.order
Enter rink snack order:
fries gravy
You entered: fries gravy
```

## readword (rw)

readword  
rw  

`operation`

`readword` reads a line of information from the current file or network connection and outputs it as a word. Normally, the source is the keyboard and `readword` waits for you to type and press `Enter`. What you type is echoed on the screen. If you press `Enter` before typing a word, `readword` outputs an empty word.

If you use `readword` from a file, `readword` reads characters until it reaches a carriage return, and outputs those characters as a word. The next character to be read is the one after the carriage return. When the end-of-file position is reached, `readword` outputs an empty list.

If you are reading from a network connection and the read times out before a line is available, `readword` outputs the characters read up to that point. If the network connection was closed before `readword` was called, `readword` outputs an empty list.

Because `readword` returns the line verbatim, any vertical bars (see
[Vertical Bars](#vertical-bars)) are preserved in the resulting word. This
differs from [`readlist`](#readlist-rl) and [`parse`](#parse), which tokenize
the line and so consume the bars while keeping the characters between them.

See [`readlist`](#readlist-rl), [`readchar`](#readchar-rc), [`readchars`](#readchars-rcs), and [`setread`](#setread).

**Example**:

```logo
?to ask.toque
>pr [Enter toque colour:]
>make "shade rw
>pr se [Toque:] :shade
>end
?ask.toque
Enter toque colour:
red
Toque: red
```

## print (pr)

print _object_  
(print _object1_ _object2_ ...)  
pr _object_  
(pr _object1_ _object2_ ...)  

`command`

The `print` command prints its inputs followed by a carriage return on the screen, unless the destination has been changed by [`setwrite`](#setwrite). The outermost brackets of lists are not printed. A space is printed between the inputs if there is more than one.

Compare with [`type`](#type) and [`show`](#show).

**Example**:

```logo
?pr [Snow route starts at midnight]
Snow route starts at midnight
?pr "sorry
sorry
?(pr "loonie "toonie "hydro)
loonie toonie hydro
```

## show

show _object_  

`command`

The `show` command prints _object_ followed by a carriage return on the screen, unless the destination has been changed by [`setwrite`](#setwrite). If object is a list, Logo leaves brackets around it. A space is printed between the inputs if there is more than one.

Compare with [`type`](#type) and [`print`](#print-pr).

**Example**:

```logo
?show [loonie toonie hydro]
[loonie toonie hydro]
?show "sorry
sorry
```

## type

type _object_  
(type _object1_ _object2_ ...)  

`command`

The `type` command prints its inputs without a carriage return on the screen, unless the destination has been changed by [`setwrite`](#setwrite). The outermost brackets of lists are not printed. Spaces are not printed between the inputs.

Compare with [`print`](#print-pr) and [`show`](#show).

**Example**:

```logo
?type "Rink
?type ": 
?type "closed
Rink: closed
```

## standout

standout _object_

`operation`

outputs _object_ in standout mode. In standout mode, text is displayed in reverse video. If the display does not support reverse video, the text is displayed normally. The outermost brackets of lists are not printed.

**Example**:

```logo
?pr standout "Caution
Caution
?pr standout [Slush at door]
Slush at door
```

## toot

toot _duration_ _frequency_  
(toot _duration_ _leftfrequency_ _rightfrequency_)

`command`

Generates a tone via audio output. Duration is measured in units of 1/1000th of a second (A whole note is 2000 units; a eighth note is 250 units). A frequency is specified in Hertz (cycles per second) and can range from 131 (C3) to 1976 (B6). 440Hz is the tuning frequency A. 

If one frequency is provided the same tone is produced on both left and right channels.

`toot` does not block. If a second `toot` is requested, Logo will wait until the previous `toot` completes. 

`toot` is the simplest way to make a sound. For volume, envelopes, waveforms, noise, and background music, see [`sound`](#sound), [`setenv`](#setenv), [`setwave`](#setwave), and [`play`](#play). For a speaking voice, see [`say`](#say).

> The actual frequency range is 100Hz to 2000Hz. If the input is outside this range, no tone is produced and but `toot` behaves as if a rest is requested. By convention, a rest is produced using a frequency of 0Hz.

**Example**:

```logo
; Play A440 for 500ms (like a school gym scoreboard buzzer)
?toot 500 440
; Play two notes: a rising interval
?toot 250 440
?toot 250 523
; Play different tones on left and right channels
?(toot 1000 440 523)
```

## sound

sound _voice_ _frequency_ _duration_  
(sound _voice_ _frequency_ _duration_ _volume_)

`command`

Plays a note immediately on _voice_ and returns at once (it does not wait). _frequency_ is in Hertz and _duration_ in milliseconds. _volume_ is 0 to 15; when omitted, the voice's current volume is used (15 until you set one).

There are eight voices, numbered by ear: 0, 1, and 2 are tone voices and 3 is a noise voice on the left channel; 4, 5, and 6 are tone voices and 7 is noise on the right. _voice_ may be a single number or a list of voice numbers, in which case the note plays on each of them (like `tell`).

The note is shaped by the voice's envelope ([`setenv`](#setenv)) and waveform ([`setwave`](#setwave)). Calling `sound` on a voice that is playing queued music (see [`play`](#play)) flushes that voice's queue - the effect wins.

> The frequency range is 20Hz to 10000Hz. A frequency outside this range (including 0) is a rest: the voice is gated off through its release.

**Example**:

```logo
; A 440Hz note for half a second on voice 0
?sound 0 440 500
; A short, loud noise burst - a stereo explosion on both noise voices
?(sound [3 7] 6000 80 15)
```

## setenv

setenv _voice_ [_attack_ _decay_ _sustain_ _release_]

`command`

Sets the ADSR envelope of _voice_. _attack_, _decay_, and _release_ are times in milliseconds; _sustain_ is a level from 0 to 15. The envelope shapes every note the voice plays afterwards: the note rises to full volume over _attack_, falls to the _sustain_ level over _decay_, holds there while it sounds, then fades over _release_.

_voice_ may be a single number or a list of voice numbers. The default envelope is `[5 0 15 30]`, which is click-free but otherwise flat, like [`toot`](#toot).

**Example**:

```logo
; A percussive pluck: instant attack, quick fall to silence
?setenv 1 [0 60 0 40]
?sound 1 1800 90
```

## env

env _voice_

`operation`

outputs the ADSR envelope of _voice_ as the list [_attack_ _decay_ _sustain_ _release_], as set by [`setenv`](#setenv). _voice_ must be a single voice number.

**Example**:

```logo
?show env 0
[5 0 15 30]
```

## setwave

setwave _voice_ _waveform_  
(setwave _voice_ "pulse _duty_)

`command`

Sets the waveform of _voice_. For a tone voice (0, 1, 2, 4, 5, 6) _waveform_ is `square`, `pulse`, `triangle`, or `sawtooth`. For a noise voice (3, 7) it is `white` or `periodic`. Using a tone waveform on a noise voice, or a noise waveform on a tone voice, is an error.

With `pulse` you may give a _duty_ cycle from 1 to 99 (percent); it defaults to 50. _voice_ may be a single number or a list of voice numbers.

**Example**:

```logo
?setwave 0 "triangle
?(setwave 1 "pulse 25)
?setwave 3 "periodic
```

## wave

wave _voice_

`operation`

outputs the waveform word of _voice_, as set by [`setwave`](#setwave). _voice_ must be a single voice number.

**Example**:

```logo
?show wave 0
square
```

## play

play [_notes_]  
(play _voice_ [_notes_])

`command`

Plays a sequence of notes on _voice_ (voice 0 when omitted) in the background: the notes are added to the voice's queue and Logo continues at once. Calling `play` again on the same voice appends to what is already queued, so a tune can be built up a phrase at a time. _voice_ may be a single number or a list of voice numbers.

Each note is a word:

- A note is _[length]_ _letter_ _[accidental]_ _[octave]_ _[dot]_. The _letter_ is `a` to `g`. An _accidental_ is `#` or `s` for a sharp or `b` for a flat. The _octave_ is a digit from 1 to 8. A leading _length_ number sets the note length (4 = quarter note, 8 = eighth, and so on); a trailing `.` dots it. So `g` is a plain G, `8g` an eighth-note G, `c#5` a C sharp in octave 5, and `8g#5.` a dotted eighth-note G sharp in octave 5.
- A rest is _[length]_ `r` _[dot]_, for example `2r` for a half rest.
- Control words change the defaults from that point on: `t`_n_ sets the tempo in quarter-notes per minute (40 to 300), `o`_n_ the octave (1 to 8), `l`_n_ the default length (1 to 32), and `v`_n_ the volume (0 to 15).

If the voice's queue is full, `play` waits for room (you can interrupt it with the break key), so long tunes stream rather than failing.

**Example**:

```logo
; Frere Jacques, phrase by phrase, as background music
to f1  play [c d e c]  end
to f2  play [e f 2g]  end
?f1 f1 f2 f2
; A drum pattern on the left noise voice
?(play 3 [l8 c c 4c])
```

## playing? (playingp)

playing?  
(playing? _voice_)  
playingp  
(playingp _voice_)

`operation`

outputs `true` if any voice is currently sounding or still has notes queued, and `false` if all voices are silent. With a _voice_ argument it asks about that one voice. This pairs well with [`when`](#when) to chain music together: `when [not playing?] [next.verse]`.

**Example**:

```logo
?play [c d e c]
?show playing?
true
```

## stopsound

stopsound

`command`

Silences every voice (through its release), stops speaking, and clears all queued notes and phonemes. It does not change the envelopes or waveforms set with [`setenv`](#setenv) and [`setwave`](#setwave), nor the voice set with [`setvoice`](#setvoice) or its loudness set with [`setsayvolume`](#setsayvolume), so the timbre you chose survives.

**Example**:

```logo
?play [c d e f g a b c6]
?stopsound
```

## say

say _text_

`command`

Speaks _text_ out loud in the background: Logo continues at once, without waiting for it to finish. Calling `say` again appends to what is already being said, so a sentence can be assembled a word at a time.

_text_ can be a word or a list:

```logo
?say "river
?say [rain at noon]
```

Numbers are spoken a digit at a time, so `say 42` says "four two". A `.`, `!` or `?` puts a pause in; other punctuation is ignored, and so is any character the rules cannot pronounce.

`say` works out the pronunciation from the spelling, and English spelling being what it is, about one word in ten comes out wrong. When that happens, look at what it decided with [`phonemes`](#phonemes) and say your own version with [`sayphonemes`](#sayphonemes) — these three are meant to be used together. Use [`speaking?`](#speaking-speakingp) to tell when it has finished, and [`stopsound`](#stopsound) to cut it short. [`setvoice`](#setvoice) changes who is speaking and [`setsayvolume`](#setsayvolume) how loudly.

On a machine with no speaker, `say` does nothing at all, and your program keeps running.

**Example**:

```logo
?say [the morning mist hides the reeds]
to taunt :words
  say :words
  wait 30
end
```

## sayphonemes

sayphonemes [_phonemes_]

`command`

Speaks a list of _phonemes_ in the background: they are added to the utterance and Logo continues at once. Calling `sayphonemes` again appends to what is already being said, so a sentence can be assembled a word at a time.

Each item in the list is one phoneme, written the way it is below. Anything else is an error, and the case does not matter.

- Vowels are `iy ih ey eh ae aa ao ow uh uw ah ax er ay aw oy`.
- Stops are `p b t d k g`, and affricates `ch jh`.
- Fricatives are `f v th dh s z sh zh hh`.
- Nasals are `m n ng`, and approximants `l r w y`.
- `_` is a pause, which is how you put a gap between words.

If the utterance is full, `sayphonemes` waits for room (you can interrupt it with the break key).

Spelling a word out in phonemes is how you say something the machine has no business knowing how to pronounce, and how a game keeps a fixed vocabulary. Use [`speaking?`](#speaking-speakingp) to tell when it has finished, and [`stopsound`](#stopsound) to cut it short.

**Example**:

```logo
?sayphonemes [ih n t r uw d er]
?sayphonemes [ax l er t]
; a game's vocabulary, one property list rather than
; one procedure a word
?pprop "ph "leaf [l iy f]
?sayphonemes gprop "ph "leaf
```

## phonemes

phonemes _text_

`operation`

outputs the list of phonemes [`say`](#say) would speak for _text_, without speaking anything. These two are the same thing:

```logo
say :text
sayphonemes phonemes :text
```

so `phonemes` is how you find out why a word came out wrong, and [`sayphonemes`](#sayphonemes) is how you fix it: print the list, change the phonemes you disagree with, and say that instead.

**Example**:

```logo
?show phonemes [hello]
[hh eh l ow]
?show phonemes "robot
[r aa b aa t]
?sayphonemes [r ow b ax t]
```

## speaking? (speakingp)

speaking?  
speakingp

`operation`

outputs `true` if something is currently being said or still queued to be said, and `false` otherwise. This pairs with [`when`](#when) to chain speech together: `when [not speaking?] [next.taunt]`.

**Example**:

```logo
?sayphonemes [f ay t l ay k ax r ow b aa t]
?show speaking?
true
```

## setvoice

setvoice [_pitch_ _speed_ _mouth_ _throat_]

`command`

Sets the voice everything spoken afterwards is spoken in. All four numbers are from 1 to 255, and the default voice is `[50 128 128 128]`.

- _pitch_ is how high the voice is, counted in half-Hertz: 50 is a 100 Hz voice, which is a man's; 75 is higher, and 30 is a growl.
- _speed_ is how fast it talks, where 128 is normal. Doubling it says everything in half the time.
- _mouth_ and _throat_ change the shape of the speaker rather than the speed or the pitch. _mouth_ makes the front of the mouth bigger or smaller, and _throat_ does the same to the back of it. 128 each is an ordinary head; a small mouth and a big throat is a very different creature.

Nothing here changes what is said, only who says it, and a voice you set stays set until you change it — [`stopsound`](#stopsound) does not put it back. Read it back with [`voice`](#voice).

A robot is one line, and worth typing in to hear:

**Example**:

```logo
?setvoice [30 150 200 90]
?say [rain at noon]
?setvoice [50 128 128 128]     ; back to the ordinary voice
```

## voice

voice  

`operation`

outputs the current voice as the list [_pitch_ _speed_ _mouth_ _throat_], as set by [`setvoice`](#setvoice). This is how a procedure borrows a voice and gives it back:

**Example**:

```logo
?show voice
[50 128 128 128]
to robot :sentence
  local "was
  make "was voice
  setvoice [30 150 200 90]
  say :sentence
  setvoice :was
end
```

## setsayvolume

setsayvolume _level_

`command`

Sets how loud speech is, from 0 to 15 — the same scale as [`sound`](#sound), [`setenv`](#setenv)'s _sustain_ and `play`'s `v`. 15 is full and is where it starts; 0 is silent, and every step down is about 2 decibels quieter. It takes effect at once, even in the middle of a sentence, and it stays set until you change it — [`stopsound`](#stopsound) does not put it back.

This is the loudness of the voice only. It does not touch the notes the eight voices are playing, which is what makes it useful: turn the music down under a line of speech and back up afterwards, or turn a distant robot down without changing the way it talks.

Speech is quieter than a note at the same number, and that is not a fault in the setting. A square wave is at full swing on every sample and a voice is not, so a voice at 15 sits well below a note at 15. Set the music lower than you think you need to.

**Example**:

```logo
?setsayvolume 8
?say [i am far away]
?setsayvolume 15
?say [i am right here]
```

## sayvolume

sayvolume  

`operation`

outputs how loud speech is, from 0 to 15, as set by [`setsayvolume`](#setsayvolume). This is how a procedure ducks the voice and puts it back:

**Example**:

```logo
?show sayvolume
15
to whisper :sentence
  local "was
  make "was sayvolume
  setsayvolume 5
  say :sentence
  setsayvolume :was
end
```


===

# Managing your Workspace

## nodes

nodes  

`operation`

`nodes` outputs the number of free nodes. This gives you an idea of how much space you have in your workspace for procedures, variables, properties, and the running of procedures. `nodes` is most useful if run immediately after [`recycle`](#recycle).

Words and lists share the interpreter's memory. `recycle` reclaims storage for words and lists that are no longer reachable, so a program that creates temporary words can recover that space explicitly. Live words still use a 32 KB atom table, so a workspace that keeps too many distinct words can still run out of space.

**Example**:

```logo
?recycle
?pr nodes
14253
```

## atoms

atoms  

`operation`

`atoms` outputs the number of free bytes in the word table. Words and lists share the interpreter's memory, but they do not share the same shelf: [`nodes`](#nodes) counts the free nodes that lists and procedure bodies are built from, while `atoms` counts the room left for the *characters* of distinct words. A program can be rich in one and out of the other, so a program that runs out of space with plenty of `nodes` free is a program to point `atoms` at.

Every distinct word costs its characters once, however many places refer to it — and a *number* stored in a list is a word, so a program storing continuously changing numbers mints a new word for each one. That is the usual reason this figure falls during a loop that looks like it allocates nothing. [`recycle`](#recycle) gives back the room used by words nothing refers to any more.

**Example**:

```logo
?make "l (list 0)
?recycle
?pr atoms
19536
?repeat 100 [make "n random 100000  .setitem 1 :l :n]
?pr atoms
18664
?recycle
?pr atoms
19528
```

## recycle

recycle  

`command`

The `recycle` command frees up as much unreachable list, word, and blob storage as possible, performing what is called a garbage collection. Logo does not collect garbage on its own: if you run out of space, the current instruction stops with an `out of space` error, and you must run `recycle` (typically at a convenient point in your program, such as the top of a main loop) to reclaim unused storage.

**Example**:

```logo
; Free memory before starting the main loop
?recycle
?pr nodes
14253
```

## po

po _name_  
po _list_  

`command`

The `po` (for print out) command prints the definition(s) of the named procedure(s).

**Example**:

```logo
?to notice :item
>pr se [Found in lost and found:] :item
>end
?po "notice
to notice :item
pr se [Found in lost and found:] :item
end
```

## poall

poall  

`command`

The `poall` (for print out all) command prints the definition of every procedure and the value of every variable in the workspace.

**Example**:

```logo
?make "snack "ketchup\ chips
?to hello  pr [Hi]  end
?poall
make "snack "ketchup\ chips
to hello
pr [Hi]
end
```

## pon

pon _name_  
pon _list_  

`command`

`pon` (for print out name) prints the name and value of the named variable(s).

**Example**:

```logo
?make "snowbank "tall
?pon "snowbank
make "snowbank "tall
```

## pons

pons  

`command`

`pons` (for print out names) prints the name and value of every variable in the workspace.

**Example**:

```logo
?make "snack "ketchup\ chips
?make "temp -17
?pons
make "snack "ketchup\ chips
make "temp -17
```

## pops

pops  

`command`

`pops` (for print out procedures) prints the definition of every procedure in the workspace.

See [`bury`](#bury) for exceptions.

**Example**:

```logo
?to weather  pr [Chance of flurries]  end
?pops
to weather
pr [Chance of flurries]
end
```

## pot

pot _name_  
pot _list_  

`command`

The `pot` (for print out title) command prints the title line of the named procedure(s) in the workspace.

**Example**:

```logo
?to label :item :shelf
>pr (se [Put] :item [on] :shelf)
>end
?pot "label
to label :item :shelf
```

## pots

pots  

`command`

`pots` (for print out titles) prints the title line of every procedure in the workspace.

See [`bury`](#bury) for exceptions.

**Example**:

```logo
?to maple  end
?to leaf  end
?pots
to maple
to leaf
```

## erall

erall  

`command`

`erall` erases all procedures, variables, and properties from the workspace.

See [`bury`](#bury) for exceptions.

**Example**:

```logo
?make "route "snow
?to hello  pr [Hi]  end
?erall
?pr name? "route
false
```

## erase (er)

erase _name_  
erase _list_  
er _name_  
er _list_  

`command`

The `erase` command erases the named procedure(s) from the workspace.

**Example**:

```logo
?to hello  pr [Hello]  end
?defined? "hello
true
?erase "hello
?defined? "hello
false
```

## ern

ern _name_  
ern _list_  

`command`

The `ern` (for erase name) command erases the named variable(s) from the workspace.

**Example**:

```logo
?make "toque "red
?pr name? "toque
true
?ern "toque
?pr name? "toque
false
```

## erns

erns  

`command`

`erns` (for erase names) erases all variables from the workspace.

See [`bury`](#bury) for exceptions.

**Example**:

```logo
?make "snack "ketchup\ chips
?make "temp -17
?erns
?pr name? "snack
false
```

## erps

erps  

`command`

The `erps` (for erase procedures) command erases all procedures from the workspace.

See [`bury`](#bury) for exceptions.

**Example**:

```logo
?to pancake  pr [Needs syrup]  end
?erps
?defined? "pancake
false
```

## bury 

bury _name_  
bury _list_  

`command`

The `bury` command buries the procedure(s) in its input. Certain commands ([`erall`](#erall), [`erps`](#erps), [`poall`](#poall), [`pops`](#pops), [`pots`](#pots), and [`save`](#save)) act on everything in the workspace except procedures and names that are buried. 

**Example**:

```logo
?to startup  pr [Welcome to Pico Logo!]  end
?bury "startup
?pots
; startup is not listed
```

## buryall 

buryall  

`command`

The `buryall` command buries all the procedures and variable names in the workspace. 

Once `buryall` is run, there are no procedure titles or names visible. 

**Example**:

```logo
?to greet  pr [Fresh coffee]  end
?make "snack "butter\ tart
?buryall
?pots
; nothing listed
```

## buryname

buryname _name_  
buryname _list_  

`command`

`buryname` buries the variable name(s) in its input.

**Example**:

```logo
?make "population 38000000
?buryname "population
?pons
; population is not listed
```

## unbury 

unbury _name_  
unbury _list_  

`command`

The `unbury` command unburies the named procedure(s). 

**Example**:

```logo
?bury "startup
?unbury "startup
?pots
to startup
```

## unburyall 

unburyall  

`command`

`unburyall` unburies all procedures and variable names that are currently buried in the workspace. 

Once `unburyall` is run, the procedures and variable names are visible. 

**Example**:

```logo
?buryall
?unburyall
?pots
; all procedures visible again
```

## unburyname 

unburyname _name_  
unburyname _list_  

`command`

`unburyname` unburies the variable name(s) in its input. 

**Example**:

```logo
?buryname "ticket
?unburyname "ticket
?pons
make "ticket "snow\ route
```



===

# File Management

## files

files  
(files _ext_)  

`operation`

Outputs a list of file names in the currect directory. If _ext_ is present, the file names are limited to those with the _ext_ extension. If _ext_ is "*" then all files are output.

**Example**:

```logo
?pr files
[startup rink readme.txt]
?pr (files "txt")
[readme.txt]
```

## directories

directories  

`operation`

Outputs a list of directory names in the current directory.

**Example**:

```logo
?pr directories
[Logo sketches snacks]
```

## createdir

createdir _pathname_  

`command`

`createdir` creates the subdirectory indicated by _pathname_. The last file name in _pathname_ is the subdirectory to be created, and preceding names indicate where it should be placed.

**Example**:

```logo
?createdir "sketches
?pr directories
[sketches]
```

## setprefix (sp)

setprefix _pathname_  
sp _pathname_  

`command`

Choose the directory for subsequent relative file operations such as [open](#open), [load](#load) and [save](#save). Give a pathname as a word. A leading slash starts at the root. Otherwise Logo starts at the current [prefix](#prefix). Use `..` to move to the parent. On storage that can check directories, the directory must already exist.

**Example**:

```logo
?setprefix "/
?print prefix
/
```

## prefix

prefix  

`operation`

Report the current directory prefix as a word. A nonempty directory prefix ends in a slash so relative filenames can follow it. Change the directory with [setprefix](#setprefix-sp).

**Example**:

```logo
?sp "/
?show prefix
/
```

## editfile (edf)

editfile _pathname_
edf _pathname_

`command`

`editfile` loads the file indicated by _pathname_ into the edit buffer and saves the edited contents under the same filename. The old contents will be lost.

You can use `editfile` on any file, whether it exists or not. If it does not exist, the editor buffer is erased and Logo creates the file when you save the contents of the edit buffer.

The edit buffer is limited based on [`Supported Pico Boards`](#supported-pico-boards). If the file you try to edit contains more than this, Logo displays an error message and does not let you edit the file.

If you exit the editor with `Brk`, the file remains unchanged.

In [Vi Mode](#vi-mode), `:w` writes the file without leaving the editor, so you can save as you go. Anything already written that way stays written, even if you then leave with `Brk`.

When exiting the editor, the contents of the buffer are not run.

**Example**:

```logo
?editfile "storm_notes
; Opens the editor with storm_notes contents
; After saving and exiting, the file is updated
```

## erasefile (erf)

erasefile _pathname_  
erf _pathname_  

`command`

Stands for erase file. Erases any type of file. The input must be the name of a file in the current directory or a full _pathname_.

**Example**:

```logo
?pr file? "old_data
true
?erasefile "old_data
?pr file? "old_data
false
```

## erasedir

erasedir _pathname_  

`command`

Stands for erase directory. Erases a directory. The directory must be empty or this command will result in an error.

**Example**:

```logo
?createdir "temp
?erasedir "temp
?pr dir? "temp
false
```

## cat

cat  
(cat _pathname_)  

`command`

Prints the names of the files and directories in the current directory, sorted alphabetically and packed into as many columns as fit across the screen (like a terse `ls`). Directories have the slash "`/`" character appended to their name. If _pathname_ is present, it specifies the directory to be listed.

For a detailed one-per-line listing that includes file sizes, use [`catalog`](#catalog).

`cat` prints to the screen but not to the current writer.

**Example**:

```logo
?cat
kite       rink       startup
maze       sketches/
```

## catalog

catalog  
(catalog _pathname_)  

`command`

Prints a detailed list of the files and directories in the current directory, one per line, sorted alphabetically (like `ls -l`). Each line begins with the file's size in bytes, right-aligned; directories have a blank size column and the slash "`/`" character appended to their name. If _pathname_ is present, it specifies the directory to be listed.

For a compact multi-column listing, use [`cat`](#cat).

`catalog` prints to the screen but not to the current writer.

**Example**:

```logo
?catalog
    418  rink
    212  startup
         sketches/
```

## free

free  
(free _pathname_)  

`operation`

Outputs a two-element list `[free_blocks block_size]` describing the filesystem that holds the current directory, or - if _pathname_ is given - the filesystem that holds _pathname_. `free_blocks` is the number of free allocation blocks; `block_size` is the size of one block in bytes. A block is the filesystem's own allocation unit (a flash block on the internal `/` filesystem, a cluster on the `/sd` card), so block sizes differ between volumes - multiply the two to get free bytes and compare across volumes.

Reports `There is no SD card` if asked about `/sd` when no card is present, and `I'm having trouble with the disk` if a volume that is present can't report its free space.

**Example**:

```logo
?pr free
1018 4096
?show (free "/sd)
[1962500 8192]
?pr product first free last free
4169728
```

## file? (filep)

file? _pathname_  
filep _pathname_  

`operation`

Outputs `true` if the file exists, otherwise `false`.

**Example**:

```logo
?pr file? "startup
true
?pr file? "missing
false
```

## dir? (dirp)

dir? _pathname_  
dirp _pathname_  

`operation`

Outputs `true` if the directory exists, otherwise `false`.

**Example**:

```logo
?pr dir? "sketches
true
?pr dir? "snacks
false
```

## rename

rename _pathname1_ _pathname2_

`operation`

Renames the file or directory from _pathname1_ to _pathname2_. A file or directory can be moved if the paths are different. A **file** may be moved between the internal storage and the `/sd` card (it is copied, then the original is deleted); moving a **directory** across the two filesystems is not supported and reports `File is the wrong type`.

**Example**:

```logo
?rename "draft "pancake_final
?pr file? "pancake_final
true
```

## copyfile

copyfile _pathname1_ _pathname2_

`command`

Copies the **file** _pathname1_ to _pathname2_, leaving the original in place. If _pathname2_ already exists it is replaced. The copy is binary-safe, so images and other binary files are copied without corruption, and it may cross between the internal storage and the `/sd` card (for example `copyfile "/sd/turtle.bmp "/turtle.bmp`). _pathname1_ must be a file; copying a directory, or copying onto an existing directory, reports `File is the wrong type`. Copying a file onto itself has no effect.

**Example**:

```logo
?copyfile "/sd/logo.bmp "/logo.bmp
?pr file? "/logo.bmp
true
```

## backup

backup _pathname_

`command`

Writes a complete image of the internal filesystem (`/`) to _pathname_, which must be on the SD card (for example `backup "/sd/2026-06-30.bak`). Only the blocks that actually hold data are written, so the backup file stays small. The image survives re-flashing the firmware, so a backup made before an update can be restored afterwards with [`.restore`](#restore).

The backup file must live on the SD card, not on the internal filesystem it is imaging; otherwise Logo reports `Backup file must be on the SD card`.

**Example**:

```logo
?backup "/sd/2026-06-30.bak
?pr file? "/sd/2026-06-30.bak
true
```

## .restore

.restore _pathname_

`command`

**Dangerous.** Erases the entire internal filesystem (`/`) and replaces it with the image stored in _pathname_ (which must be on the SD card). Every file currently in internal storage is lost. The leading period marks `.restore` as a dangerous operation, following Logo convention - there is no undo. All open files are closed before the restore begins.

The image may come from a device with a smaller internal filesystem than this one; the restored filesystem is grown to fill the available space. An image from a *larger* filesystem cannot be restored onto a smaller one and reports `Backup file is not valid for this device`. The image is fully checked before any storage is erased, so a corrupt or incompatible backup leaves the existing filesystem untouched.

**Example**:

```logo
?.restore "/sd/2026-06-30.bak
```

## fscheck (fsck)

fscheck  
(fscheck "scan)  
fsck  

`command`

Checks the internal filesystem (`/`) and prints what it found. It only reads: nothing is repaired, moved or erased.

```logo
?fscheck
Internal filesystem: OK
  blocks read 103
```

The check walks every block the filesystem considers live - the same walk that block allocation and free-space reporting both perform. That makes `fscheck` the thing to run when [`free`](#free) reports `I'm having trouble with the disk`, when [`backup`](#backup) fails, or when writing to a file stops after the first few hundred bytes: all three are that one walk failing. Reading, listing and opening files do not walk anything, so they can keep working while the filesystem is damaged.

A damaged volume reports the filesystem's own error code - a negative LittleFS code, such as `-84` for corrupt data or `-5` for an I/O error - and where the walk stopped:

```logo
?fscheck
Internal filesystem: DAMAGED
  blocks read 103
  error       -84
  stopped on  a null block pointer
  unreadable  /sketches/rocks (412 bytes)
  1 file cannot be read; erase it with erasefile
```

`stopped on a null block pointer` means a piece of metadata named a block that was never written, holding the value erased flash reads as. Paired with `-84`, that is a file whose recorded length is not zero but whose data pointer is blank. Otherwise the walk names the last block it read *successfully*, so the damage lies just beyond it in walk order, not at it.

Whenever the walk fails, `fscheck` goes on to read every file end to end and name the ones that fail, since that is what identifies the file to erase. `erasefile` on a file named here should let the walk complete; run `fscheck` again to confirm. Copy anything you want to keep to the SD card with [`copyfile`](#copyfile) first - [`backup`](#backup) cannot rescue a damaged volume, because imaging runs the same walk.

`(fscheck "scan)` forces that file pass even when the walk succeeds. It is worth doing because **the walk never reads a file's data blocks**, so a volume can walk perfectly and still hold a file that cannot be read. The pass reads the whole volume, which is why it is not automatic on a healthy filesystem.

`fsck` is an abbreviation for `fscheck`. Neither carries a leading period, because neither changes anything - unlike [`.restore`](#restore), which does. `fscheck` always examines the internal filesystem, whatever the current prefix; the SD card has no equivalent check and is not affected. Any input other than `scan` reports `fscheck doesn't like ... as input`.

## pofile

pofile _pathname_  

`command`

`pofile` (for print out file) prints out the contents of the file indicated by _pathname_. Logo prints the contents to the screen. An error occurs if you try to use `pofile` on a file that is already open.

`pofile` prints to the screen but not to the current writer.

**Example**:

```logo
?pofile "winter
to greet
pr [Mitts are in the hall]
end
```



===

# Managing Various Files

## load

load _pathname_  

`command`

The `load` command loads the contents of the file indicated by _pathname_ into the workspace, as if you typed it directly from top level. An error occurs if the file does not exist.

After Logo loads the contents of a file, it looks for a variable called `startup`. If one exists, Logo executes its contents.

Demons armed with [`when`](#when) while a file loads do not run until the whole file has been read. A demon's action can therefore call a procedure the file defines further down, or `load` another file. A `startup` runs after that, with demons live as they are at top level.

**Example**:

```logo
?load "winter
; Loads all procedures and variables from winter
```

## save

save _pathname_  

`command`

The `save` command creates a file and saves in it all unburied procedures and variables and all properties in the workspace. An error occurs if the file you name already exists. In this case, you should first either erase the existing file using [`erasefile`](#erasefile-erf) or rename it using [`rename`](#rename).

**Example**:

```logo
?to greet  pr [Fresh coffee]  end
?save "winter
; Saves all procedures and variables to winter
```

## savel

savel _name_ _pathname_  
savel _namelist_ _pathname_

`command`

The `savel` command saves the procedures named in _name_ or _namelist_, and all the unburied variables and properties in the workspace to _pathname_. An error occurs if any of the procedures named in _name_ or _namelist_ do not exist in the workspace, or if the file you name already exists. In this case, you should first either erase the existing file using [`erasefile`](#erasefile-erf) or rename it using [`rename`](#rename). This command is useful for saving a portion of your workspace onto a SD Card. Compare it with [`save`](#save).

**Example**:

```logo
?to greet  pr [Hello]  end
?to farewell  pr [Goodbye]  end
?savel [greet farewell] "greetings
; Saves only greet and farewell procedures
```

## loadpic

loadpic _pathname_  

`command`

The `loadpic` command loads the picture named by _pathname_ onto the graphics screen. Logo will only load 8-bit indexed color BMP onto the graphics screen. The palette will be changed to match that in the BMP file.

**Example**:

```logo
; Load a grey jay image onto the graphics screen
?loadpic "greyjay.bmp
```

## savepic

savepic _pathname_  

`command`

`savepic` saves the graphics screen into the file indicated by _pathname_. You can retrieve the screen later using [`loadpic`](#loadpic). The image is saved as a 8-bit indexed color BMP (.bmp) file.

**Example**:

```logo
; Draw something then save the screen
?repeat 4 [fd 50 rt 90]
?savepic "rink.bmp
```

## dribble

dribble _file_  

`command`

`dribble` starts the process of sending a copy of the characters displayed on the text screen to _file_. `dribble` records interactions between the PicoCalc and the person at the keyboard. `dribble` automatically opens file. `nodribble` stops the process of dribbling. You cannot use [`setread`](#setread) or [`setwrite`](#setwrite) with a dribble file while still dribbling. However, once a dribble file on disk has been closed with [`nodribble`](#nodribble), you can treat it like any other file. You can then open it, read from it, or write to it. Note that only one dribble file can be open at one time.

**Example**:

```logo
?dribble "session.txt
?pr [Hello from the rink!]
Hello from the rink!
?nodribble
; session.txt now contains the interaction
```

## nodribble

nodribble  

`command`

`nodribble` turns off the dribble feature so a copy of the characters from the screen will no longer be sent to the file or device named previously by the [`dribble`](#dribble) command.

**Example**:

```logo
?dribble "log.txt
?pr [Logging session...]
?nodribble
```



===

# Input and Output to Files, Network Connections and Devices

## allopen

allopen  

`operation`

`allopen` outputs a list of all files and network connections currently open. The [`open`](#open) command opens a file or a network connection.

**Example**:

```logo
?open "notes
?open "log.txt
?show allopen
[notes log.txt]
```

## close

close _target_  


`command`

The `close` command closes the named file or network connection that is currently [`open`](#open). See [`open`](#open) to open a file or network connection. An error occurs if you try to use [`close`](#close) with a file or network connection that is not open. An error also occurs if you try to use [`close`](#close) with a file or network connection that is opened by the [`dribble`](#dribble) command.

**Example**:

```logo
?open "log.txt
?setwrite "log.txt
?pr [Session started after snow clearing]
?setwrite []
?close "log.txt
```

## closeall

closeall  

`command`

The `closeall` command closes all files and network connections that are currently open. Dribble files are not closed with `closeall`. Use the [`open`](#open) and [`close`](#close) commands to open and close one file at a time. If you try to use `closeall` when no files or network connections are open, it is ignored.

See [`nodribble`](#nodribble) for closing dribble files.

**Example**:

```logo
?open "data.txt
?open "log.txt
?closeall
?show allopen
[]
```

## filelen

filelen _file_  

`operation`

`filelen` outputs the length in bytes of the contents of the file indicated by _file_. The file must be open to use this primitive. An error occurs if the file is not open.

This procedure returns an error if the file is a network connection.

**Example**:

```logo
?open "notes
?pr filelen "notes
1024
?close "notes
```

## open

open _target_  

`command`

The `open` command opens _target_ so it can send or receive characters. You must open a file or network connection before you can access it. You can open a maximum of eight files or network connections at once. 

If the file named by _target_ does not exist, then `open` creates the file. 

If _target_ is a _host:port_, `open` establishes a TCP connection to the specified _host:port_. An error occurs if the connection cannot be established.

Once a file or network connection is open, you use [`setread`](#setread) and [`setwrite`](#setwrite) to set the read and write for the file or network connection. Then you can use the standard reading and writing commands access the file or to communicate over the network.

When you finish using Logo, you must close all files and network connections that are open, see the [`close`](#close), [`closeall`](#closeall) and [`goodbye`](#goodbye) commands.

**Example**:

```logo
?open "log.txt
?setwrite "log.txt
?pr [Logging from the basement workbench]
?setwrite []
?close "log.txt
```

## reader

reader

`operation`

`reader` outputs the current file or network connection that is open for reading. You can change the current read file with the [`setread`](#setread) primitive. `reader` returns the name of the file, the network connection or the empty list if the current reader is the keyboard.

**Example**:

```logo
?pr reader
[]
?open "recipes.txt
?setread "recipes.txt
?pr reader
recipes.txt
```

## readpos

readpos

`operation`

`readpos` (for `read` `pos`ition) outputs the position in the current reader. An error occurs if the current reader is a network connection or the keyboard. To set the position in the read file, see the [`setreadpos`](#setreadpos) command.

**Example**:

```logo
?open "notes
?setread "notes
?pr readpos
0
?ignore readword
?pr readpos
12
```

## setread

setread _target_


`command`

`setread` sets the current reader to _target_. After you give this command, [`readlist`](#readlist-rl), [`readword`](#readword-rw), [`readchar`](#readchar-rc), and [`readchars`](#readchars-rcs) read information from this file or network connection.

Before you use `setread`, you must open the file or network connection with the [`open`](#open) command. An error occurs if the file or network connection is not open.

To set the current reader back to the keyboard, give `setread` the empty list as input.

**Example**:

```logo
?open "recipes.txt
?setread "recipes.txt
?pr readword
buttertarts
?setread []
; back to reading from keyboard
```

## setreadpos

setreadpos _integer_ 

`command`

`setreadpos` sets the read position in the current reader. The _integer_ should be a number between 0 and the current length of the file. An error occurs if it is not in this range. An error also occurs if the current reader is a network connection or the keyboard.

See [`readpos`](#readpos) for more information about the `setreadpos` command.

**Example**:

```logo
?open "notes
?setread "notes
?setreadpos 0
?pr readpos
0
```

## setwrite

setwrite _target_  

`command`

`setwrite` sets the current writer to the file, network connection or the screen you name. The primitives [`print`](#print-pr), [`type`](#type), and [`show`](#show) all print to the current writer. You cannot use `setwrite` unless the file or network connection has previously been opened.

Before you use `setwrite`, you must open the file or network connection with the [`open`](#open) command. An error occurs if the file or network connection is not open.

To restore the screen as the current writer, use the `setwrite` command with the empty list as input.

> The commands [`po`](#po), [`poall`](#poall), [`pon`](#pon), [`pons`](#pons), [`pops`](#pops), [`pot`](#pot), [`pots`](#pots), and [`pofile`](#pofile) all print to the screen but not to the current writer.

**Example**:

```logo
?open "log.txt
?setwrite "log.txt
?pr [Logged from the rink]
?setwrite []
?close "log.txt
```

## setwritepos

setwritepos _integer_  

`command`

`setwritepos` sets the write position in the current file. This command is useful when modifying information in a file. You must set the write position to a number that is between 0 and the end-of-file position. If you try to set it somewhere out of this range, an error occurs. An error also occurs if you try to set the write position when the current writer is the screen or a network connection.

To check the current position, use the [`writepos`](#writepos) command.

**Example**:

```logo
?open "log.txt
?setwrite "log.txt
?pr [line one]
?pr writepos
9
?setwritepos 0
?pr writepos
0
```

## writepos

writepos  

`operation`

`writepos` (for write position) outputs where in the current write file the the next character will be written. An error occurs if the current writer is the screen or a network connection.

**Example**:

```logo
?open "log.txt
?setwrite "log.txt
?pr [Hydro]
?pr writepos
6
```

## writer

writer  

`operation`

`writer` outputs the current file, network connection, or the empty list if the current writer is the screen. Compare this with the [`allopen`](#allopen) operation.

**Example**:

```logo
?pr writer
[]
?open "log.txt
?setwrite "log.txt
?pr writer
log.txt
?setwrite []
```

## .timeout

.timeout

`operation`

`timeout` outputs the current timeout value in milliseconds for network operations. A timeout value of 0 indicates that there is no timeout.

**Example**:

```logo
?pr .timeout
0
?.settimeout 5000
?pr .timeout
5000
```

## .settimeout

.settimeout _integer_

`command`

The `settimeout` command sets the timeout value for network operations to _integer_ milliseconds. A timeout value of 0 indicates that there is no timeout. If a network operation does not complete within the specified time, it fails with an error.

**Example**:

```logo
; Set 5 second timeout for network operations
?.settimeout 5000
?pr .timeout
5000
```



===

# Time Management

## ticks

ticks

`operation`

`ticks` outputs the number of milliseconds since the device started, as a plain number. It's a monotonic clock - it never jumps backward and isn't affected by `settime`/`setdate` - so it's the right tool for timing an interval: read it before and after, and subtract. It wraps around after about 49.7 days of continuous uptime.

> Logo numbers are single-precision floating point, which represents integers exactly only up to 16,777,216. After about 4.66 hours of uptime, `ticks` can no longer distinguish every individual millisecond - fine for timing anything from a game frame to a long wait, but not for measuring uptime itself to the millisecond after that long.

**Example**:

```logo
?make "start ticks
?repeat 100000 [pr "tick]
...
?pr (ticks - :start)
842
; that repeat took 842 milliseconds
```

## date

date

`operation`

`date` outputs the current date as a list in the form `[year month day]`, where year is the full year (e.g., 2026), month is a number from 1 to 12, and day is a number from 1 to 31.

**Example**:

```logo
?show date
[2026 7 1]
; July 1, after the fireworks are swept up
?make "d date
?pr se [Year:] item 1 :d
Year: 2026
```

## time

time

`operation`

`time` outputs the current time as a list in the form `[hour minute second]`, where hour is a number from 0 to 23, minute is a number from 0 to 59, and second is a number from 0 to 59.

**Example**:

```logo
?show time
[14 30 0]
; 2:30 PM Eastern Time
?make "t time
?pr se [Hour:] item 1 :t
Hour: 14
```

## setdate

setdate [_year_ _month_ _day_]

`command`

The `setdate` command sets the current date to the specified _year_, _month_, and _day_. An error occurs if the date is not valid.

**Example**:

```logo
; Set date to a long-weekend morning
?setdate [2026 7 1]
?show date
[2026 7 1]
```

## settime

settime [_hour_ _minute_ _second_]

`command`

The `settime` command sets the current time to the specified _hour_, _minute_, and _second_. An error occurs if the time is not valid.

**Example**:

```logo
; Set time to noon
?settime [12 0 0]
?show time
[12 0 0]
```



===

# WiFi Management

## wifi? (wifip)

wifi?

`operation`

`wifi?` outputs `true` if the WiFi is connected, otherwise it outputs `false`.

**Example**:

```logo
?pr wifi?
false
?wifi.connect "TimHortonsWiFi "double-double
?pr wifi?
true
```

## tls? (tlsp)

tls?

`operation`

`tls?` outputs `true` if this board can open `https://` connections, otherwise it outputs `false`. TLS needs PSRAM to hold the handshake buffers, so a board with WiFi but no PSRAM (such as the Pico 2 W) can still use `http.get` on `http://` URLs while `tls?` outputs `false`. Unlike `wifi?`, this reports a fixed hardware capability rather than the live connection state.

**Example**:

```logo
?pr tls?
true
?if tls? [pr http.get "https://example.com/] [pr [no https on this board]]
```

## wifi.mac

wifi.mac

`operation`

`wifi.mac` outputs the MAC address of the device as a word of six hexadecimal numbers separated by colons, each between 0 and FF. The MAC address is a unique identifier for the device on a network.

### Example

```logo
?wifi.mac
00:00:5E:12:34:56
```

## wifi.connect

wifi.connect _ssid_ _password_

`command`

The `wifi.connect` command connects to the WiFi network with the given _ssid_ and _password_. If the connection is successful, `wifi?` will output `true`. If the connection fails, an error message is displayed.

`wifi.connect` waits for the network to answer, which can take several seconds — and up to thirty if the network is out of range. Use `wifi.start` instead when you would rather carry on working while the connection is made.

**Example**:

```logo
?wifi.connect "TimHortonsWiFi "double-double
?pr wifi?
true
?pr wifi.ssid
TimHortonsWiFi
```

## wifi.start

wifi.start _ssid_ _password_

`command`

The `wifi.start` command begins connecting to the WiFi network with the given _ssid_ and _password_, but does not wait for the result. Unlike `wifi.connect`, it finishes at once, so the rest of your program — or your startup file — keeps running while the network connects in the background.

Use `wifi?` or `wifi.status` to find out how the connection is getting on. A `when` demon is the tidiest way to wait for it, because it lets you do something the moment the network is ready:

```logo
?wifi.start "TimHortonsWiFi "double-double
?when [wifi?] [network.ntp -4  pr [clock set]]
```

The demon fires once, as soon as the device has an address on the network. Until then `wifi?` outputs `false`, and the rest of your program runs normally.

`wifi.start` keeps trying until it succeeds, so it copes with a network that needs several attempts or is not yet switched on. It stops only for a refused password, or when you call `wifi.disconnect`. `wifi.status` says how it is getting on; an error is displayed only when the attempt cannot be started at all, such as on a board with no radio.

## wifi.status

wifi.status

`operation`

`wifi.status` outputs a word describing the state of the WiFi connection:

| Output | Meaning |
|---|---|
| `off` | Not connected, and nothing is being attempted |
| `connecting` | Looking for the network and joining it |
| `noaddress` | Joined the network; waiting for it to assign an address |
| `connected` | Connected, with an address on the network |
| `notfound` | The network was not found |
| `badpassword` | The network refused the password |
| `failed` | Joining the network failed for some other reason |

The first four are the stages of a connection in progress; the last three say where it went wrong.

Joining a network is often unreliable: an attempt may fail outright, be missed by a scan, or join and then never get around to assigning an address. On some networks it simply takes several tries. So `wifi.start` keeps trying — whenever a connection stops making progress for a few seconds, it quietly begins another attempt, and it goes on doing so until it connects. This means a device left switched on will join the network whenever it becomes reachable, even if that is some time later.

Two things stop it: `wifi.disconnect`, and a refused password, since that will not come right however many times it is tried.

So `failed`, `notfound` and `noaddress` are ordinary sights along the way and do not mean Pico Logo has given up — each one is simply the attempt that just ended. Only `badpassword` is final. If you want to report a problem without repeating yourself every few seconds, count the attempts rather than printing on each one:

```logo
make "tries 0
when [equal? wifi.status "failed] ~
     [make "tries :tries + 1
      if :tries = 5 [pr [Still cannot join the network]]]
```

**Example**:

```logo
?wifi.start "TimHortonsWiFi "double-double
?pr wifi.status
connecting
?pr wifi.status
noaddress
?pr wifi.status
connected
```

To watch the whole sequence — useful when a connection is not coming up, and the fastest way to see which stage it stalls at:

```logo
make "last "off
wifi.start "TimHortonsWiFi "double-double
when [not equal? wifi.status :last] [make "last wifi.status  pr :last]
```

`wifi.status` outputs `connected` in exactly the cases where `wifi?` outputs `true`. It is most useful after `wifi.start`, where it tells you whether an attempt is still going or has given up — something `wifi?` alone cannot say.

**Example**:

```logo
?wifi.start "TimHortonsWiFi "double-double
?pr wifi.status
connecting
?pr wifi.status
connected
```

## wifi.ip

wifi.ip

`operation`

`wifi.ip` outputs the current IP address assigned to the device by the WiFi network. If the device is not connected to a WiFi network, `wifi.ip` outputs the empty list.

**Example**:

```logo
?wifi.connect "TimHortonsWiFi "double-double
?pr wifi.ip
192.168.1.42
```

## wifi.ssid

wifi.ssid

`operation`

`wifi.ssid` outputs the SSID of the WiFi network to which the device is currently connected. If the device is not connected to a WiFi network, `wifi.ssid` outputs the empty list.

**Example**:

```logo
?pr wifi.ssid
TimHortonsWiFi
```

## wifi.disconnect

wifi.disconnect

`command`

The `wifi.disconnect` command disconnects the device from the current WiFi network. After executing this command, `wifi?` will output `false`.

**Example**:

```logo
?pr wifi?
true
?wifi.disconnect
?pr wifi?
false
```

## wifi.scan

wifi.scan

`operation`

`wifi.scan` outputs a list of available WiFi networks. Each network is represented as a sublist containing the SSID and signal strength.

**Example**:

```logo
?show wifi.scan
[[TimHortonsWiFi -65] [HarveysWiFi -72] [HomeNetwork -48]]
```

## wifi.sethostname

wifi.sethostname _name_

`command`

The `wifi.sethostname` command sets the device's network name to _name_. Once WiFi is connected, other machines on the same network can reach the device by this name with `.local` added — for example `http://picologo.local` — instead of its numeric IP address. The same name is given to the router as the device's DHCP hostname.

_name_ must be a word of letters, digits, and hyphens (a hyphen may not be the first or last character), up to 32 characters long, and must not contain a dot: the `.local` part is added automatically. The default name is `picologo`, and it returns to `picologo` each time the device restarts, so put a `wifi.sethostname` line in your startup file to keep a custom name. If WiFi is already connected, the new name takes effect immediately.

**Example**:

```logo
?wifi.sethostname "picocalc
?wifi.connect "TimHortonsWiFi "double-double
?pr wifi.hostname
picocalc
```

Now `http://picocalc.local` reaches the device from a phone or laptop on the same network.

## wifi.hostname

wifi.hostname

`operation`

`wifi.hostname` outputs the device's current network name (the name set by `wifi.sethostname`, without the `.local` suffix). The default is `picologo`.

**Example**:

```logo
?pr wifi.hostname
picologo
?wifi.sethostname "myturtle
?pr wifi.hostname
myturtle
```




===

# Network Operations

## network.ping

network.ping _ipaddress_

`operation`

The `network.ping` operation sends a ping request to the specified _ipaddress_. It outputs the number of milliseconds it took for the response if a response is received, otherwise it outputs -1. The _ipaddress_ should be in standard dotted-decimal notation (e.g., "192.168.1.1").

**Example**:

```logo
?pr network.ping "8.8.8.8
14
?pr network.ping "192.168.1.1
2
```

## network.resolve

network.resolve _hostname_

`operation`

The `network.resolve` operation takes a _hostname_ (e.g., "www.example.com") and outputs its corresponding IP address in dotted-decimal notation. If the hostname cannot be resolved, it outputs the empty list.

**Example**:

```logo
?pr network.resolve "canada.ca
192.197.168.105
```

## network.ntp

network.ntp  
(network.ntp _timezone_)  
(network.ntp _timezone_ _serveraddress_)  

`operation`

The `network.ntp` operation synchronizes the device's internal clock with a Network Time Protocol (NTP) server. It outputs `true` if the synchronization is successful, otherwise it outputs `false`. Ensure that the device is connected to a WiFi network before using this command.

If the synchronization succeeds, the device's date and time are updated to match the NTP server. If _timezone_ is provided, the time is adjusted accordingly; otherwise, it defaults to UTC. _timezone_ is specified in hours relative to UTC (e.g., -5 for EST, 1 for CET), and can include fractional hours (e.g., 5.5 for IST).

The default NTP server is "pool.ntp.org". You can specify a different server by providing its _serveraddress_ as an argument.

**Example**:

```logo
; Sync time with EST timezone (UTC-5)
?pr (network.ntp -5)
true
?show time
[14 30 0]
```



===

# HTTP Operations

## http.get

http.get _url_  
(http.get _url_ _name1_ _value1_ _name2_ _value2_ ...)  

`operation`

The `http.get` operation sends an HTTP GET request to _url_ and outputs the response body as a word.

In the second form, the extra inputs are request headers given as name/value word pairs, for example `(http.get "http://example.com/ "Accept "text/plain "User-Agent "PicoLogo)`. An odd number of header inputs (a name with no value) produces an error.

If the request cannot be completed, an error occurs. If the request completes, use [`http.status`](#http.status) to find out whether the server reported success.

**Example**:

```logo
?pr http.get "http://example.com/menu.txt
Today's special is poutine.
?pr http.status
200
```

## http.post

http.post _url_ _data_  
(http.post _url_ _data_ _name1_ _value1_ _name2_ _value2_ ...)  

`operation`

The `http.post` operation sends an HTTP POST request to _url_ with _data_ as the request body, and outputs the response body as a word. _data_ may be a word or a list; a list is sent as its members separated by spaces, with no outer brackets.

In the second form, the extra inputs are request headers given as name/value word pairs, in the same way as [`http.get`](#http.get).

If the request cannot be completed, an error occurs. If the request completes, use [`http.status`](#http.status) to find out whether the server reported success.

**Example**:

```logo
?pr (http.post "http://example.com/orders [pierogi fries] "Content-Type "text/plain)
Order received.
?pr http.status
201
```

## http.put

http.put _url_ _data_  
(http.put _url_ _data_ _name1_ _value1_ _name2_ _value2_ ...)  

`operation`

The `http.put` operation sends an HTTP PUT request to _url_ with _data_ as the request body, and outputs the response body as a word. It behaves exactly like [`http.post`](#http.post) apart from the request method: _data_ may be a word or a list, and the parenthesised form takes request headers as name/value word pairs.

PUT is normally used to create or replace the resource at _url_ with the supplied _data_.

If the request cannot be completed, an error occurs. If the request completes, use [`http.status`](#http.status) to find out whether the server reported success.

**Example**:

```logo
?pr (http.put "http://example.com/orders/17 [pierogi fries] "Content-Type "text/plain)
Order updated.
?pr http.status
200
```

## http.patch

http.patch _url_ _data_  
(http.patch _url_ _data_ _name1_ _value1_ _name2_ _value2_ ...)  

`operation`

The `http.patch` operation sends an HTTP PATCH request to _url_ with _data_ as the request body, and outputs the response body as a word. It behaves exactly like [`http.post`](#http.post) apart from the request method: _data_ may be a word or a list, and the parenthesised form takes request headers as name/value word pairs.

PATCH is normally used to apply a partial update to the resource at _url_.

If the request cannot be completed, an error occurs. If the request completes, use [`http.status`](#http.status) to find out whether the server reported success.

**Example**:

```logo
?pr (http.patch "http://example.com/orders/17 [fries] "Content-Type "text/plain)
Order updated.
?pr http.status
200
```

## http.delete

http.delete _url_  
(http.delete _url_ _name1_ _value1_ _name2_ _value2_ ...)  

`operation`

The `http.delete` operation sends an HTTP DELETE request to _url_ and outputs the response body as a word. It sends no request body; in the parenthesised form the extra inputs are request headers given as name/value word pairs, in the same way as [`http.get`](#http.get).

DELETE is normally used to remove the resource at _url_.

If the request cannot be completed, an error occurs. If the request completes, use [`http.status`](#http.status) to find out whether the server reported success.

**Example**:

```logo
?pr http.delete "http://example.com/orders/17
Order deleted.
?pr http.status
204
```

## http.status

http.status  

`operation`

The `http.status` operation outputs the numeric HTTP status code of the most recently completed request made by [`http.get`](#http.get), [`http.post`](#http.post), [`http.put`](#http.put), [`http.patch`](#http.patch), or [`http.delete`](#http.delete), for example `200` for success or `404` for "Not Found". If no request has been made, it outputs the empty list.

**Example**:

```logo
?pr http.get "http://example.com/missing.txt
Not Found
?pr http.status
404
```

## http.header

http.header _name_  

`operation`

The `http.header` operation outputs the value of the response header named _name_ from the most recently completed request, as a word. The _name_ is matched without regard to upper and lower case. If the most recent response did not include that header, or if no request has been made, it outputs the empty list.

**Example**:

```logo
?pr http.get "http://example.com/menu.txt
Today's special is poutine.
?pr http.header "Content-Type
text/plain
?pr http.header "X-Not-Present
[]
```



===

# HTTP Server

## http.listen

http.listen _port_

`command`

The `http.listen` command starts the HTTP server listening on _port_ (a whole number from 1 to 65535). A browser reaches a server on port 80 without a port suffix in the address. It is an error to `http.listen` when the WiFi is not connected. Calling `http.listen` again on the same port does nothing, so a program that starts with it can be rerun freely; calling it on a different port moves the server to that port.

**Example**:

```logo
?wifi.connect "TimHortonsWiFi "double-double
?http.listen 80
?pr sentence [serving at] wifi.ip
serving at 192.168.1.42
```

## http.unlisten

http.unlisten

`command`

The `http.unlisten` command stops the HTTP server and drops any connection in progress. It does nothing if the server is not listening. The server is also stopped automatically when a program unwinds to the prompt with an error.

**Example**:

```logo
?http.unlisten
```

## http.request? (http.requestp)

http.request?

`operation`

`http.request?` outputs `true` when a complete request has arrived and is waiting for a response, otherwise it outputs `false`. It is the condition of the serving `when` demon, and can equally drive an ordinary polling loop:

```logo
http.listen 80
forever [if http.request? [http.respond 200 "hello]]
```

**Example**:

```logo
?pr http.request?
false
```

## http.method

http.method

`operation`

`http.method` outputs the HTTP method of the pending request — `GET`, `POST`, `PUT`, and so on — as a word. It is an error to use it when no request is pending (see `http.request?`).

**Example**:

```logo
when [http.request?] [
  if equal? http.method "GET [http.respond 200 "hello]
]
```

## http.path

http.path

`operation`

`http.path` outputs the path of the pending request as a word, with any percent-escapes (such as `%20` for a space) decoded and the query string removed. For a request to `/turtle/forward?steps=20` it outputs `/turtle/forward`. It is an error to use it when no request is pending.

**Example**:

```logo
when [http.request?] [
  if equal? http.path "/forward [fd 20]
  http.respond 200 "ok
]
```

## http.query

http.query

`operation`

`http.query` outputs the query string of the pending request — the part after the `?` — as a word, or the empty word if the request had no query string. For a request to `/draw?colour=red&size=3` it outputs `colour=red&size=3`. The parts can then be split apart in Logo. It is an error to use it when no request is pending.

**Example**:

```logo
?pr http.query
steps=20&turn=left
```

## http.body

http.body

`operation`

`http.body` outputs the body of the pending request as a word, or the empty word for a request with no body (such as a `GET`). It is an error to use it when no request is pending. It is also an error if the body was too large to hold in memory (a large upload); use `http.savebody` to stream such a body straight to a file instead.

**Example**:

```logo
when [http.request?] [
  if equal? http.method "POST [make "note http.body]
  http.respond 200 "saved
]
```

## http.reqheader

http.reqheader _name_

`operation`

`http.reqheader` outputs the value of the request header named _name_ as a word, matching _name_ without regard to upper and lower case. If the pending request has no such header it outputs the empty list. It is an error to use it when no request is pending. This is how a handler reads a shared-secret header to protect against unwanted callers.

**Example**:

```logo
when [http.request?] [
  ifelse equal? http.reqheader "X-Key "swordfish ~
    [http.respond 200 "welcome] ~
    [http.respond 403 "no]
]
```

## http.remote

http.remote

`operation`

`http.remote` outputs the IP address of the client that made the pending request, as a word, useful for logging or greeting. It is an error to use it when no request is pending.

**Example**:

```logo
?pr http.remote
192.168.1.87
```

## http.respond

http.respond _status_ _body_  
(http.respond _status_ _body_ _name1_ _value1_ ...)

`command`

The `http.respond` command answers the pending request and closes the connection. _status_ is the HTTP status code (such as `200` for success or `404` for not found), and _body_ is a word or list sent as the response body, formatted as `print` would show it. The response is sent with `Content-Type: text/plain; charset=utf-8` unless you override it.

In the parenthesised form, the extra inputs are _name_ / _value_ word pairs added as response headers — the same convention as `(http.get url name value ...)`. Supplying a `Content-Type` header replaces the default, so an HTML page displays correctly in a browser. It is an error to use `http.respond` when no request is pending.

**Example**:

```logo
when [http.request?] [
  http.respond 200 sentence [heading is] heading
]
```

Serving HTML built with `http.element` (see below), overriding the content type:

```logo
when [http.request?] [
  (http.respond 200 http.element "h1 [Hello from Pico Logo] "Content-Type "text/html)
]
```

## http.respondfile

http.respondfile _status_ _path_  
(http.respondfile _status_ _path_ _name1_ _value1_ ...)

`command`

The `http.respondfile` command answers the pending request with the contents of the file named _path_ as the response body, then closes the connection. The file is sent in small pieces, so it can be any size and may contain binary data (such as a picture) — nothing is limited by the size of memory. The response is sent with `Content-Type: application/octet-stream` unless you override it with a `Content-Type` header in the parenthesised form.

If the file does not exist, `http.respondfile` reports an ordinary error and leaves the request pending, so a handler can catch it and answer with a `404` instead. A _path_ containing `..` is rejected. It is an error to use `http.respondfile` when no request is pending.

**Example** — a tiny file server that also serves a not-found page:

```logo
when [http.request?] [
  ifelse file? http.path ~
    [http.respondfile 200 http.path] ~
    [http.respond 404 [not found]]
]
```

## http.savebody

http.savebody _path_

`command`

The `http.savebody` command writes the body of the pending request to the file named _path_, streaming it straight to storage in small pieces. This is how you receive an uploaded file (for example from `curl -T`): the upload can be any size and may be binary, even larger than would fit in memory. The request stays pending afterwards, so the handler still finishes by answering with `http.respond`. A _path_ containing `..` is rejected, and it is an error to use `http.savebody` when no request is pending.

**Example** — accept uploads with `PUT` and serve files with `GET`:

```logo
when [http.request?] [
  if equal? http.method "PUT [http.savebody http.path  http.respond 201 "saved]
  if equal? http.method "GET [http.respondfile 200 http.path]
]
```

Upload and download from a computer on the same network:

```
curl -T notes.txt http://picologo.local/notes.txt
curl -o copy.txt http://picologo.local/notes.txt
```

## http.element

http.element _tag_ _content_  
(http.element _tag_ _content_ _name1_ _value1_ ...)

`operation`

`http.element` builds an HTML element as a word: `<`_tag_`>`_content_`</`_tag_`>`. _content_ is a word or a list; a list is formatted as `print` would show it (its spaces come through and its outer brackets are dropped), and because the result is a word, elements nest by passing one `http.element` as the _content_ of another.

In the parenthesised form the extra inputs are _name_ / _value_ word pairs added as attributes, so `(http.element "a "forward "href "/forward)` builds `<a href=/forward>forward</a>`. This spares you from spelling out the angle brackets with `char 60` and `char 62`, which the Logo lexer would otherwise require. Attribute values are single words; because the lexer treats `=` and `:` as delimiters, escape them with a backslash inside a value (for example `"margin\=0`).

**Example**:

```logo
?pr http.element "h1 [Pico Logo Turtle]
<h1>Pico Logo Turtle</h1>
?pr (http.element "p (http.element "a "left "href "/left))
<p><a href=/left>left</a></p>
```

The inner element needs its own parentheses so its attribute pair belongs to it rather than to the outer element.


===

# Property Lists

## erprops

erprops  

`command`

`erprops` (for erase properties) erases all properties from the workspace. To check which property lists are currently in the workspace, use [`pps`](#pps). Use [`remprop`](#remprop) to remove properties one at a time from the workspace.

**Example**:

```logo
?pprop "loonie "value "one
?erprops
?pr gprop "loonie "value
[]
```

## gprop

gprop _name_ _property_  

`operation`

`gprop` (for get property) outputs the value of _property_ of _name_. If there is no such property, `gprop` outputs the empty list.

**Example**:

```logo
?pprop "toque "season "winter
?pprop "toque "drawer "hall
?pr gprop "toque "season
winter
?pr gprop "toque "pom
[]
```

## plist

plist _name_  

`operation`

`plist` outputs the property list associated with _name_. This is a list of property names paired with their values, in the form `[prop1 vall prop2 val2 ...]`.

**Example**:

```logo
?pprop "ferry "status "delayed
?pprop "ferry "dock "three
?show plist "ferry
[status delayed dock three]
```

## pprop

pprop _name_ _property_ _object_  

`command`

The `pprop` (for put property) command gives _name_ _property_ with value _object_. Note that [`erall`](#erall) erases procedures, variables, and properties. Use [`remprop`](#remprop) to erase properties one at a time or [`erprops`](#erprops) to erase them all at once.

**Example**:

```logo
?pprop "buttertart "filling "raisins
?pprop "buttertart "debate "lively
?pr gprop "buttertart "filling
raisins
?show plist "buttertart
[filling raisins debate lively]
```

## pps

pps  

`command`

The `pps` (for print properties) command prints the property lists of everything in the workspace.

**Example**:

```logo
?pprop "loonie "value "one
?pprop "toonie "value "two
?pps
plist "loonie [value one]
plist "toonie [value two]
```

## remprop

remprop _name_ _property_  

`command`


The `remprop` (for remove property) command removes _property_ from the property list of _name_.

See [`pprop`](#pprop) and [`gprop`](#gprop).

**Example**:

```logo
?pprop "snowroute "starts "midnight
?pprop "snowroute "zone "blue
?remprop "snowroute "zone
?show plist "snowroute
[starts midnight]
```



===

# JSON

## json.get

json.get _document_ _path_  

`operation`

`json.get` outputs the value found by following _path_ into _document_. _Document_ is a word containing JSON text. _Path_ is a list of steps: a word selects a member of an object by key (case-sensitive, as in JSON), and a number selects an element of an array by position (1-based, like [`item`](#item)).

A string value is output as a word with its JSON escapes resolved; a number is output as a numeric word (usable directly in arithmetic); `true` and `false` are output as the words `true` and `false`; and `null` is output as the empty list. A nested object or array is output as its raw JSON text, which can be passed back to `json.get` to read further. If any step does not match, `json.get` outputs the empty list. An empty _path_ outputs the whole _document_.

**Example**:

```logo
?make "person json.get http.get "https\://example.com/me []
?show json.get :person [name]
Blair
?show json.get :person [tags 2]
c
?show json.get :person [address city]
Ottawa
?show json.get :person [missing]
[]
```

## json.count

json.count _value_  

`operation`

`json.count` outputs the number of elements in a JSON array, or the number of members in a JSON object, where _value_ is a word containing that JSON text. A scalar value outputs `0`, and the empty list - the result of [`json.get`](#json.get) for a missing path or JSON `null` - also outputs `0`, so `json.count json.get ...` can be used directly as a loop bound.

**Example**:

```logo
?make "person json.get http.get "https\://example.com/me []
?show json.count json.get :person [tags]
3
?for [i 1 [json.count json.get :person [tags]]] [pr json.get :person (list "tags :i)]
logo
c
rp2350
```

## json.object

(json.object _key1_ _value1_ _key2_ _value2_ ...)  

`operation`

`json.object` builds a JSON object from the given _key_/_value_ pairs. Each _key_ must be a word. A _value_ may be a word (output as a JSON string), a number, the words `true` or `false`, the empty list (output as `null`), a list (output as a JSON array), or another `json.object` or `json.array`. The result is passed to [`json.make`](#json.make) to produce JSON text. Give the inputs as quoted words rather than inside a list, so values containing `/`, `-` or spaces are kept intact.

See [`json.array`](#json.array) and [`json.make`](#json.make).

**Example**:

```logo
?show json.make (json.object "name "Blair "age 42)
{"name":"Blair","age":42}
```

## json.array

(json.array _value1_ _value2_ ...)  

`operation`

`json.array` builds a JSON array from the given values, each encoded in the same way as a `json.object` value. The result is passed to [`json.make`](#json.make) to produce JSON text. An empty array is `(json.array)`.

See [`json.object`](#json.object) and [`json.make`](#json.make).

**Example**:

```logo
?show json.make (json.array "logo "c "rp2350)
["logo","c","rp2350"]
```

## json.make

json.make _value_  

`operation`

`json.make` outputs the JSON text for _value_. _Value_ is usually built with [`json.object`](#json.object) and [`json.array`](#json.array), but may also be a plain Logo value: a word becomes a JSON string (a word that is a valid JSON number becomes a number, and `true`/`false` become JSON booleans), a number becomes a JSON number, a list becomes a JSON array, and the empty list becomes `null`. String values are escaped as required by JSON, and numbers JSON cannot represent (infinities and NaN) become `null`.

**Example**:

```logo
?show json.make (json.object "name "Blair "tags (json.array "logo "c))
{"name":"Blair","tags":["logo","c"]}
?pr (http.post "http://example.com/people json.make (json.object "name "Blair) "Content-Type "application/json)
```


===

# Device Specific

## hw.battery

hw.battery

`operation`

The `hw.battery` operation returns a list where the first value is the percent remaining in the battery and the second value is `true` if the battery is currently charging.

**Example**:

```logo
?show hw.battery
[78 false]
?pr se [Battery:] item 1 hw.battery
Battery: 78
```

## hw.temperature

hw.temperature

`operation`

`hw.temperature` outputs the temperature of the processor in degrees Celsius, rounded to a tenth of a degree. The sensor is inside the RP2350 itself, so it reports the temperature of the chip - which sits above the temperature of the room by however hard the processor is working - and it is not calibrated, so treat it as a trend rather than a thermometer. If the device has no temperature sensor, an error is displayed.

**Example**:

```logo
?show hw.temperature
26.9
?pr se [Chip:] hw.temperature
Chip: 26.9
?if hw.temperature > 60 [pr [The processor is running hot]]
```

## hw.cpu

hw.cpu

`operation`

`hw.cpu` outputs the speed the processor is running at, as the word `normal` or the word `fast`. It reads the hardware rather than remembering what was last set, so it still answers correctly after anything else has retuned the clock. On a device whose clock cannot be read, an error is displayed.

`normal` is 150 MHz, which is the stock speed on every board Pico Logo runs on. `fast` is 300 MHz.

**Example**:

```logo
?show hw.cpu
normal
?if "fast = hw.cpu [pr [running hot]]
```

## hw.setcpu

hw.setcpu _speed_

`command`

`hw.setcpu` sets the speed of the processor. _speed_ is the word `normal` for 150 MHz or the word `fast` for 300 MHz; any other input is an error, and so is asking on a device whose clock cannot be set.

> **`fast` is overclocking.** 150 MHz is the speed the RP2350 is specified for and tested at; 300 is outside the manufacturer's ratings, and whether a particular chip will run there is a property of that chip rather than of the design. A speed that is too high does not usually give you a wrong answer - it stops the machine, and you get it back by unplugging it and plugging it in again. Nothing is damaged by trying, but a program that is part-way through writing a file may lose what it had not written yet, so write your results out before you speed the machine up rather than after.
>
> The processor also gets hotter the faster it runs. [`hw.temperature`](#hw.temperature) is worth reading before and after anything long.

**Why two speeds and not a number.** The display is driven over a wire whose speed is divided down from the processor's, and the divider is coarse: only a processor speed that divides to the panel's own 75 MHz exactly keeps the display running at full speed. 150 and 300 both do. Speeds in between do not - at 200 MHz the display runs at 50 and at 250 it runs at 62.5 - so they make Logo faster and drawing slower, and on the whole they make a program that draws *slower*. There is no third speed worth having, so there is no third speed to ask for.

Two things are briefly disturbed by the change, and both settle by the time it returns. Sound is silenced, because notes already queued were built for the old speed and would play at the wrong pitch. And on a board with wireless, the connection to the wireless chip is taken down and rebuilt at the new speed - it too is derived from the processor's clock. Anything the radio was doing carries on afterwards: a network connection is not dropped and a running server keeps listening, though a message in flight during the change may need to be sent again.

**Example**:

```logo
; How much faster does the work go?
?make "t ticks
?repeat 20000 [make "x 1]
?pr ticks - :t
1080
?hw.setcpu "fast
?make "t ticks
?repeat 20000 [make "x 1]
?pr ticks - :t
540
?hw.setcpu "normal
```

## hw.light?

hw.light? _boolean_

`operation`

`hw.light?` outputs `true` if the small LED on the processor board is lit and `false` if it is not. It reads the LED itself rather than remembering what [`hw.setlight`](#hw.setlight) was last given. If the device has no such LED, an error is displayed.

**Example**:

```logo
?hw.setlight "true
?show hw.light?
true
?if hw.light? [pr [The light is on]]
The light is on
```

## hw.setlight

hw.setlight _boolean_

`command`

`hw.setlight` lights the small LED on the processor board when _boolean_ is `true` and turns it off when _boolean_ is `false`. It is the LED on the Pico itself, not on the PicoCalc, so it is visible only through the case - useful as a heartbeat for a program with nothing to say. On boards with a radio the LED is part of the wireless module, so the first `hw.setlight` powers the radio up and takes about a second; later ones are immediate. If the device has no such LED, an error is displayed.

**Example**:

```logo
; Blink the light ten times
?repeat 10 [hw.setlight "true wait 30 hw.setlight "false wait 30]
; A heartbeat while a long computation runs
?to heartbeat
>hw.setlight not hw.light?
>end
?when [ticks > :next] [heartbeat make "next ticks + 500]
```

## goodbye

goodbye

`command`

`goodbye` closes all open files and powers off the device. If the device does not support this capability, an error is displayed.

**Example**:

```logo
; Safely shut down the PicoCalc
?pr [Saving workspace...]
?save "session
?goodbye
```

## .bootsel

.bootsel

`command`

`.bootsel` closes all open files and network connections and reboots the device into its USB bootloader (BOOTSEL mode), so a new firmware image can be copied onto it. The device disconnects from Logo immediately. If the device does not support this capability, an error is displayed.

**Example**:

```logo
; Reboot into BOOTSEL to flash new firmware
?.bootsel
```



===

# Appendix E: Colour Palette for Pico Logo

The PicoCalc graphics layer stores palette indices. Index 255 follows the
current graphics background. SETPALETTE assigns an RGB triple to a writable
index and PALETTE reads it back. In a turtle costume, byte FE takes the
wearer's pen colour and FF leaves the underlying pixel visible. A costume
byte and a canvas index can therefore display differently. See the
[palette operation](#palette) and [costume definition](#putsh).
