<!-- SPDX-License-Identifier: MIT -->

# Pico Logo

This reference describes the built-in vocabulary of the CrispStrobe fork.
The command names and aliases are the names accepted by the interpreter.
The explanations and worked examples were written for this fork and are
available under the [MIT license](../LICENSE). The same Markdown source
supplies HELP on the native interpreter and on the PicoCalc.

## Installation

For a PicoCalc, run `./dist.sh --device` to build the board-specific UF2s
and the curated filesystem. Follow the [distribution instructions](../CONTRIBUTING.md#distsh).
Put `logo.img` at the top of the SD card. With BOOTSEL held, connect the Pico over USB and
copy the UF2 for that exact board to its bootloader drive. Once Logo starts,
`.restore "/sd/logo.img` replaces the internal filesystem with the image.
Back up files you want to keep before restoring. For a native text session,
use the [host CLI instructions](../docs/HOST-CLI.md). Hardware commands
depend on the services provided by the selected device.

## Find a topic

For language fundamentals, see [word and list operations](#words-and-lists),
[variables](#variables), [arithmetic](#arithmetic-operations) and
[conditionals and loops](#conditionals-and-control-of-flow). For interactive
programs, see [drawing](#turtle-graphics), [keyboard and sound](#the-outside-world)
and [files](#file-management). Equipment-specific operations depend on which
callbacks a host implements.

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

On the PicoCalc, EDIT opens procedures in the on-device editor. In the
normal key layout, Escape accepts the buffer and Break discards the edit.
After `setvimode true`, Escape leaves insert mode. Use `ZZ` to accept or
Break to cancel. EDITFILE opens a plain file, where `:w` writes the changes
and keeps the editor open.

## edit (ed)

`edit :names`  
`(edit)`

`command`

Open the procedure editor for a name or a list of names. The empty call
reopens the editor buffer.

## edall

`edall`

`command`

Open the unburied procedures and variable definitions together for editing.

## edn

`edn :names`

`command`

Edit assignments for the variable names supplied as a word or list.

## edns

`edns`

`command`

Open an editor buffer containing assignments for the unburied variables.

## setvimode

`setvimode :flag`

`command`

Choose the vi editing keys with true or the ordinary editing keys with false.

## vimode?

`vimode?`

`operation`

Report whether the editor is set to use vi keys.

## to

`to name :input ...`

`command`

Begin a procedure definition. The name must appear on the TO line, followed
by its input names. Put the instructions on the following lines.

## end

`end`

`command`

Finish reading the definition begun by TO.

# Turtle Graphics

## back (bk)

`back :length`

`command`

Travel in the direction opposite the turtle's heading. The pen determines the
mark made during the move.

## clearscreen (cs)

`clearscreen`

`command`

Erase the drawing, stop autonomous turtle motion and select turtle zero at
home. Registered WHEN actions stay armed.

## forward (fd)

`forward :length`

`command`

Travel the given distance along the turtle's heading. A lowered pen draws
along the path.

## getsh

`getsh :slot`

`operation`

Read a stored costume as a list of hex rows. An unassigned slot yields an
empty list.

## hideturtle (ht)

`hideturtle`

`command`

Hide the turtle's on-screen marker. Its movements can still draw.

## home

`home`

`command`

Move to [0 0] and face north.

## left (lt)

`left :angle`

`command`

Subtract degrees from the turtle's heading.

## putsh

`putsh :slot :rows`

`command`

Store a costume in slot 1 through 23. Each row is a word with two hex digits
per pixel. FE uses the pen colour and FF leaves a hole.

## right (rt)

`right :angle`

`command`

Add degrees to the turtle's heading. A quarter turn to the right uses 90.

## setheading (seth)

`setheading :angle`

`command`

Choose an absolute direction in degrees. Zero points north and 90 points east.

## setpos

`setpos :point`  
`(setpos :x :y)`

`command`

Move directly to the supplied coordinates. A lowered pen connects the old and
new positions.

## setsh

`setsh :slot`

`command`

Select the costume worn by the active turtles. Slot zero selects the built-in
turtle.

## setx

`setx :x`

`command`

Move horizontally to the specified x coordinate and keep the current y.

## sety

`sety :y`

`command`

Move vertically to the specified y coordinate and keep the current x.

## shape

`shape`

`operation`

Report the selected turtle's costume slot.

## showturtle (st)

`showturtle`

`command`

Make the active turtles visible on the graphics display.

## heading

`heading`

`operation`

Read the direction as an angle in degrees measured from north.

## pos

`pos`

`operation`

Read the current coordinates as a two-item list, x first.

## shown? (shownp)

`shown?`

`operation`

Test whether the turtle's marker is visible.

## towards

`towards :point`

`operation`

Find the heading from the turtle to a destination given as [x y].

## xcor

`xcor`

`operation`

Read the horizontal coordinate of the selected turtle.

## ycor

`ycor`

`operation`

Read the vertical coordinate of the selected turtle.

## arc

`arc :sweep :radius`

`command`

Draw around the turtle as centre, starting in its heading direction. Positive
sweeps go clockwise. The operation leaves the turtle in place.

## clean

`clean`

`command`

Erase the drawing and keep the turtle's position and direction.

## dot

`dot :point`

`command`

Plot a point at [x y] without travelling there.

## fence

`fence`

`command`

Confine turtle travel to the graphics area.

## fill

`fill`

`command`

Flood the connected region at the turtle's position with the active ink.

## pendown (pd)

`pendown`

`command`

Make subsequent movement draw in the pen colour.

## penerase (pe)

`penerase`

`command`

Make movement erase pixels along the turtle's path.

## penreverse (px)

`penreverse`

`command`

Make movement reverse the pixels it crosses.

## penup (pu)

`penup`

`command`

Move without leaving a line on the canvas.

## setbg (setbackground)

`setbg :index`

`command`

Select the background colour for the graphics area.

## setpc (setpencolor)

`setpc :index`

`command`

Select the palette index for the active turtles' drawing pens.

## setpensize

`setpensize :width`

`command`

Choose the stroke width in pixels.

## setpendash

`setpendash :period`

`command`

Draw one point per period along a stroke. Set the period to one for a
continuous line.

## settextcolor (settc)

`settextcolor :pair`

`command`

Choose text foreground and background indices with a list in that order.

## setpalette

`setpalette :index :rgb`

`command`

Assign red, green and blue components to one palette entry. Give the
components as a three-number list.

## palette

`palette :index`

`operation`

Read the red, green and blue components assigned to this palette index.

## restorepalette

`restorepalette`

`command`

Reset the user palette entries to their startup colours.

## window

`window`

`command`

Allow the turtle's position to extend beyond the display edges.

## wrap

`wrap`

`command`

Continue travel on the opposite edge when the turtle crosses a boundary.

## background (bg)

`background`

`operation`

Read the palette index selected for the graphics background.

## dot? (dotp)

`dot? :point`

`operation`

Ask the graphics device whether a mark is present at [x y].

## pen

`pen`

`operation`

Report the drawing mode as pendown, penup, penerase or penreverse.

## pencolor (pc)

`pencolor`

`operation`

Read the ink index of the selected pen.

## pensize

`pensize`

`operation`

Read the stroke width in pixels.

## pendash

`pendash`

`operation`

Read the spacing between drawn points on a stroke.

## textcolor (tc)

`textcolor`

`operation`

Read the text foreground and background as a pair of indices.

## setmag

`setmag :scale`

`command`

Display the costume at normal size (1) or double size (2).

## setrot

`setrot :mode`

`command`

Choose how a costume follows heading using the word full, flip or fixed.

## snapsh

`snapsh :slot :width :height`

`command`

Save a rectangle of canvas pixels centred on the turtle into a costume slot.

## stamp

`stamp`

`command`

Copy the turtle's current costume onto the drawing surface. It then remains
when the turtle moves away.

## write

`write :value`  
`(write :value :ink)`  
`(write :value :ink :paper)`

`command`

Draw text at the turtle without moving it. The ordinary form uses pen ink and
lets the drawing show between letters. Supply paper for an opaque text
background.

## tell

`tell :selection`

`command`

Select one turtle by number or several by list. Movement commands then address
that selection.

## ask

`ask :selection :instructions`

`command` or `operation`

Run the instructions with this turtle selection, then restore the previous
selection.

## each

`each :instructions`

`command`

Execute the list once for every selected turtle. During each execution WHO
identifies the individual turtle.

## who

`who`

`operation`

Report the selection as a single number or a list for multiple turtles.

## touching? (touchingp)

`touching? :a :b`

`operation`

Test whether the two shown turtles overlap at any nontransparent costume
pixels. A hidden turtle cannot trigger this test.

## over? (overp)

`over? :index`

`operation`

Check the first selected turtle's costume against the canvas. A nontransparent
pixel over the requested colour counts even when the turtle is hidden.

## colourunder (colorunder)

`colourunder`

`operation`

Read the canvas index at the turtle's position, ignoring sprite overlays.

## distance

`distance :other`

`operation`

Measure the straight-line distance from the selected turtle to the numbered
turtle.

## setspeed

`setspeed :rate`

`command`

Set autonomous travel in turtle units per second. Zero stops this motion.

## speed

`speed`

`operation`

Read the autonomous travel rate of the selected turtle.

## setanim

`setanim :first :last :milliseconds`

`command`

Cycle through these costume slots with the given frame time. A zero interval
disables the animation.

## when

`when :condition :instructions`  
`(when)`

`command`

Arm a condition and action for event polling. Use an empty action to remove
that condition. The empty call lists the registrations.

## cleardemons

`cleardemons`

`command`

Remove all registered WHEN conditions and actions.

## freeze

`freeze`

`command`

Suspend autonomous motion and event processing until THAW.

## thaw

`thaw`

`command`

Resume autonomous activity after FREEZE.

# Text and Screen Commands

## cleartext (ct)

`cleartext`

`command`

Clear the text area.

## cursor

`cursor`

`operation`

Read the text cursor as a list of column and row.

## fullscreen (fs)

`fullscreen`

`command`

Give the display to the graphics area.

## refresh

`refresh`

`command`

Present pending drawing to the display immediately.

## refreshmode

`refreshmode`

`operation`

Read the current update policy as auto, manual or sync.

## setcursor

`setcursor :position`

`command`

Place the text cursor using a [column row] pair.

## setrefresh

`setrefresh :mode`  
`(setrefresh "sync :rate)`

`command`

Choose automatic updates, manual presentation with REFRESH, or frame pacing
with SYNC. The sync form can include a frame rate.

## sync

`sync`

`command`

Present the current drawing and wait for the next frame boundary.

## splitscreen (ss)

`splitscreen`

`command`

Show graphics and the text console together.

## textscreen (ts)

`textscreen`

`command`

Give the display to the text console.

# Words and Lists

## butfirst (bf)

`butfirst :sequence`

`operation`

Drop the leading character of a word or the leading item of a list and return
the rest.

## butlast (bl)

`butlast :sequence`

`operation`

Return everything before the final character or list item.

## first

`first :sequence`

`operation`

Read the leading character of a word or the leading member of a list.

## replace

`replace :index :sequence :value`

`operation`

Build a result with the indicated position replaced. Number positions from
one.

## .setfirst

`.setfirst :list :value`

`command`

Overwrite the first cell of an existing list. Other references to the same
cell see the edit.

## .setbf

`.setbf :list :tail`

`command`

Attach a new tail after the first element of a list, modifying the shared
structure.

## .setitem

`.setitem :index :list :value`

`command`

Overwrite the element at a one-based position in the existing list.

## item

`item :index :sequence`

`operation`

Select a character or list element. Position 1 selects the first.

## last

`last :sequence`

`operation`

Read the final character or list element.

## member

`member :needle :sequence`

`operation`

Return the suffix starting at the first match, or an empty word or list if no
match exists.

## pick

`pick :sequence`

`operation`

Choose a member at random from a nonempty word or list.

## remdup

`remdup :sequence`

`operation`

Keep the last occurrence of each distinct character or list item.

## remove

`remove :needle :sequence`

`operation`

Build a sequence omitting matching members.

## reverse

`reverse :sequence`

`operation`

Read the members in the opposite order and return the resulting sequence.

## shuffle

`shuffle :sequence`

`operation`

Rearrange the members randomly while retaining all of them.

## sort

`sort :sequence`

`operation`

Order a word's characters or a list of words. A list of numbers sorts by
numerical value. Other words sort by character code.

## fput

`fput :value :list`

`operation`

Return a list with the new value before the existing items.

## list

`list :a :b`  
`(list :a :b :c ...)`

`operation`

Collect each input as one item. A list input stays nested.

## lput

`lput :value :list`

`operation`

Return a list with the new value after the existing items.

## parse

`parse :word`

`operation`

Read the word as Logo data and return its elements in a list.

## sentence (se)

`sentence :a :b`  
`(sentence :a :b :c ...)`

`operation`

Join inputs into one list. A list contributes its items and a word contributes
a single item.

## word

`word :a :b`  
`(word :a :b :c ...)`

`operation`

Join words end to end without intervening spaces.

## ascii

`ascii :word`

`operation`

Read the byte code of the word's first character.

## before? (beforep)

`before? :a :b`

`operation`

Compare two words by character code and report whether the first sorts
earlier.

## char

`char :code`

`operation`

Construct a one-character word from a byte value between 0 and 255.

## count

`count :sequence`

`operation`

Count the characters in a word or the top-level items in a list.

## empty? (emptyp)

`empty? :value`

`operation`

Recognise an empty word or an empty list.

## equal? (equalp)

`equal? :a :b`

`operation`

Compare two Logo values for equality, including the contents of lists.

## list? (listp)

`list? :value`

`operation`

Recognise a list, including an empty one.

## member? (memberp)

`member? :needle :sequence`

`operation`

Test whether a word contains the requested text or a list contains the
requested item.

## notequal? (notequalp)

`notequal? :a :b`

`operation`

Return the opposite of EQUAL? on the same inputs.

## number? (numberp)

`number? :value`

`operation`

Test whether the input is numeric or can be read as a number.

## word? (wordp)

`word? :value`

`operation`

Recognise a word. Logo counts a numeric input as a word here.

## lowercase

`lowercase :word`

`operation`

Return the word with letters converted to lower case.

## uppercase

`uppercase :word`

`operation`

Return the word with letters converted to capitals.

# Variables

## local

`local :names`

`command`

Reserve bindings in this procedure for a name or a list of names. An
assignment there then leaves the caller's binding alone.

## localmake

`localmake :key :value`

`command`

Create a local binding and assign its value in one instruction.

## make

`make :key :value`

`command`

Assign to the visible binding of the named variable, creating a global if
necessary.

## name

`name :value :key`

`command`

Assign the first input to the variable named by the second.

## name? (namep)

`name? :key`

`operation`

Test whether this variable name has a value in the current scope.

## thing

`thing :key`

`operation`

Read the value bound to this name. The name may itself be computed.

# Arithmetic Operations

## abs

`abs :x`

`operation`

Measure the distance of x from zero.

## arctan

`arctan :ratio`  
`(arctan :x :y)`

`operation`

Find the angle in degrees with this tangent. With two inputs, use the signs of
both coordinates to choose the quadrant.

## cos

`cos :degrees`

`operation`

Compute the cosine of an angle measured in degrees.

## difference

`difference :a :b`

`operation`

Subtract b from a.

## exp

`exp :x`

`operation`

Raise the natural logarithm's base e to this power.

## form

`form :x :width :places`

`operation`

Format a number as a word using the requested field width and number of
decimal places.

## greater? (greaterp)

`greater? :a :b`

`operation`

Test whether a is numerically larger than b.

## greaterequal? (greaterequalp)

`greaterequal? :a :b`

`operation`

Accept equal inputs as well as numbers in descending order.

## int

`int :x`

`operation`

Discard the fractional part, rounding towards zero.

## intquotient

`intquotient :a :b`

`operation`

Divide the integer values and discard the fractional part of the quotient.

## less? (lessp)

`less? :a :b`

`operation`

Test whether a is numerically smaller than b.

## lessequal? (lessequalp)

`lessequal? :a :b`

`operation`

Accept equal inputs as well as numbers in ascending order.

## ln

`ln :x`

`operation`

Compute the natural logarithm of a positive number.

## log

`log :x`

`operation`

Compute the base-ten logarithm of a positive number.

## modulo

`modulo :a :b`

`operation`

Compute a residue with the divisor's sign. For example, modulo -7 4 is 1.

## product

`product :a :b`  
`(product :a :b :c ...)`

`operation`

Multiply the numbers together.

## pwr

`pwr :base :power`

`operation`

Raise the first number to the exponent supplied by the second.

## quotient

`quotient :a :b`

`operation`

Divide a by b. Zero is invalid as the divisor.

## random

`random :limit`

`operation`

Choose an integer from zero up to, but excluding, the positive limit.

## rerandom

`rerandom`  
`(rerandom :seed)`

`command`

Restart the random sequence. Reusing a seed reproduces the same sequence on
the same implementation.

## remainder

`remainder :a :b`

`operation`

Compute the remainder after integer division towards zero. For example,
remainder -7 4 is -3.

## round

`round :x`

`operation`

Choose the nearest integer. Exact halves round away from zero.

## sin

`sin :degrees`

`operation`

Compute the sine of an angle measured in degrees.

## sqrt

`sqrt :x`

`operation`

Compute the nonnegative square root of a nonnegative number.

## sum

`sum :a :b`  
`(sum :a :b :c ...)`

`operation`

Add the supplied numbers.

## tan

`tan :degrees`

`operation`

Compute the tangent of an angle measured in degrees.

# Conditionals and Control of Flow

## true

`true`

`operation`

Produce the Boolean word true.

## false

`false`

`operation`

Produce the Boolean word false.

## ;

`; comment`

`command`

Ignore the following text through the end of this source line outside a quoted
or escaped context.

## if

`if :flag :then`  
`(if :flag :then :else)`

`command` or `operation`

Evaluate the first instruction list when the test succeeds. The optional
second list handles a false test.

## ifelse

`ifelse :flag :then :else`

`command` or `operation`

Evaluate exactly one branch list according to the Boolean input. A selected
branch may produce a value.

## iffalse (iff)

`iffalse :instructions`

`command`

Execute this list when the previously saved TEST result is false.

## iftrue (ift)

`iftrue :instructions`

`command`

Execute this list when the previously saved TEST result is true.

## test

`test :flag`

`command`

Remember a Boolean result for subsequent IFTRUE and IFFALSE instructions.

## ignore

`ignore :value`

`command`

Evaluate the input and discard its value.

## co

`co`

`command`

Leave the interactive pause prompt and resume the suspended computation.

## output (op)

`output :value`

`command`

Finish the current procedure and supply this value to its caller.

## pause

`pause`

`command` or `operation`

Suspend execution at an interactive prompt. Enter CO to continue where
execution paused.

## stop

`stop`

`command`

Finish the current procedure immediately without producing a value.

## wait

`wait :milliseconds`

`command`

Delay execution for this many milliseconds.

## catch

`catch :tag :instructions`

`command`

Evaluate a list with a handler for the named THROW tag. The error tag can also
capture Logo errors.

## error

`error`

`operation`

Read details of a caught error as its number, message, failing procedure and
caller, or get an empty list if none is recorded.

## go

`go :tag`

`command`

Resume at the matching LABEL inside the current procedure.

## label

`label :tag`

`command`

Mark a location in the procedure for GO.

## for

`for :control :instructions`

`command`

Count from start to limit while executing the list. Supply [name start limit]
or include a fourth item for the increment. Word bounds such as :limit are
evaluated in the caller before iteration.

## do.while

`do.while :instructions :condition`

`command`

Run the body once, then repeat it while the condition list returns true.

## while

`while :condition :instructions`

`command`

Test the condition list before each pass. A false result ends the loop.

## do.until

`do.until :instructions :condition`

`command`

Run the body once, then repeat it until the condition list returns true.

## until

`until :condition :instructions`

`command`

Test the condition list before each pass. A true result ends the loop.

## forever

`forever :instructions`

`command`

Repeat the list until control leaves the loop.

## repeat

`repeat :times :instructions`

`command`

Execute the list the requested number of times. Read REPCOUNT inside the body
for the iteration number.

## repcount

`repcount`

`operation`

Read the iteration of the innermost active REPEAT, counting from one.

## run

`run :instructions`

`command` or `operation`

Interpret this list as Logo code in the current execution context.

## runresult

`runresult :instructions`

`operation`

Run the list and wrap a reported value in a one-item list. A command with no
value produces an empty list.

## throw

`throw :tag`

`command`

Leave execution up to the enclosing CATCH that handles this word.

## toplevel

`toplevel`

`operation`

Produce the special word used by THROW to return to the top level.

## step

`step :names`

`command`

Turn on interactive single stepping for the named procedures.

## trace

`trace :names`

`command`

Turn on tracing for the named procedures so their execution can be followed in
the console.

## unstep

`unstep :names`

`command`

Turn off single stepping for these procedures.

## untrace

`untrace :names`

`command`

Turn off execution tracing for these procedures.

# List Processing

## apply

`apply :procedure :arguments`

`command` or `operation`

Call the selected procedure with the items of one list as its inputs.

## foreach

`foreach :data :procedure`  
`(foreach :data1 :data2 ... :procedure)`

`command`

Call the procedure for successive elements. With several inputs, take one
member from each sequence per call.

## map

`map :procedure :data`  
`(map :procedure :data1 :data2 ...)`

`operation`

Apply the procedure to successive inputs and collect the reported results in
order.

## map.se

`map.se :procedure :data`  
`(map.se :procedure :data1 :data2 ...)`

`operation`

Map over the data and join the reports as a sentence. List results contribute
their elements to the output.

## filter

`filter :predicate :data`

`operation`

Keep the members for which the predicate succeeds.

## find

`find :predicate :data`

`operation`

Report the first matching member. An unsuccessful search produces an empty
list.

## reduce

`reduce :procedure :data`

`operation`

Combine members from the right. With [a b c], the procedure first combines b
and c, then combines a with that result.

## crossmap

`crossmap :procedure :groups`  
`(crossmap :procedure :data1 :data2 ...)`

`operation`

Call the procedure for each combination obtained by taking one item from every
group.

# Modifying Procedures Under Program Control

## copydef

`copydef :old :new`

`command`

Give a copy of an existing procedure definition a new name. A primitive source
creates an alias.

## define

`define :key :definition`

`command`

Install a procedure from data. The first sublist holds its input names and the
following sublists hold its instruction lines.

## defined? (definedp)

`defined? :key`

`operation`

Test whether a user procedure exists under this name.

## primitive? (primitivep)

`primitive? :key`

`operation`

Test whether the built-in procedure table recognises this name.

## text

`text :key`

`operation`

Read a user procedure as a list containing its formal inputs followed by its
body lines.

## primitives

`primitives`

`operation`

Report the names registered in the primitive table.

## help

`help :topic`  
`(help)`

`command`

Display a topic by name or alias. If no exact topic exists, search the
vocabulary and its descriptions. The empty call lists topics by category.

# Logical Operations

## and

`and :a :b`  
`(and :a :b :c ...)`

`operation`

Report true when every supplied Boolean is true.

## not

`not :flag`

`operation`

Invert a Boolean word.

## or

`or :a :b`  
`(or :a :b :c ...)`

`operation`

Report true when at least one supplied Boolean is true.

# Bitwise Operations

## bitand

`bitand :a :b`  
`(bitand :a :b :c ...)`

`operation`

Keep an integer bit only where all the inputs have it set.

## bitor

`bitor :a :b`  
`(bitor :a :b :c ...)`

`operation`

Set each integer bit present in any input.

## bitxor

`bitxor :a :b`  
`(bitxor :a :b :c ...)`

`operation`

Set each integer bit present in an odd number of the inputs.

## bitnot

`bitnot :bits`

`operation`

Invert the bits of a 32-bit integer.

## ashift

`ashift :bits :places`

`operation`

Move the bits left for a positive count. A negative count shifts right while
extending the sign.

## lshift

`lshift :bits :places`

`operation`

Move the bits left for a positive count. A negative count shifts right and
fills the high positions with zeros.

# The Outside World

## key? (keyp)

`key?`

`operation`

Test whether the input queue holds a character that READCHAR can consume.

## pollkeys

`pollkeys`

`command`

Refresh the snapshot used by KEYDOWN? and KEYHIT?. On the PicoCalc this
consumes buffered keyboard events.

## keydown? (keydownp)

`keydown? :code`

`operation`

Read whether a key was held at the last keyboard poll.

## keyhit? (keyhitp)

`keyhit? :code`

`operation`

Read whether a key was freshly pressed in the most recent poll interval.

## readchar (rc)

`readchar`

`operation`

Read one character from the current input.

## readchars (rcs)

`readchars :amount`

`operation`

Read up to the requested number of characters from the current input stream.

## readlist (rl)

`readlist`

`operation`

Read an input line and parse its contents into a Logo list. On the native host,
the line can contain up to 1,023 bytes before its ending. A longer line raises
error 76. A NUL byte raises error 75. After a catch, the next read begins on
the following line.

## readword (rw)

`readword`

`operation`

Read an input line as one word, up to 255 bytes excluding the line ending.
A longer word raises an error. An empty line gives the empty word. End of
file before any input gives an empty list. A NUL byte in native text input
raises error 75. After a catch, the next read begins on the following line.

## print (pr)

`print :value`  
`(print :a :b ...)`

`command`

Display the inputs with spaces between them and end the line. A list is
printed without its outer brackets.

## show

`show :value`

`command`

Display the value on its own line, preserving the outer brackets of a list.

## type

`type :value`  
`(type :a :b ...)`

`command`

Write the inputs consecutively and leave the cursor on the same line.

## standout

`standout :value`

`operation`

Format the value as a word with bit seven set in each character for inverse
video on the PicoCalc.

## toot

`toot :milliseconds :hz`  
`(toot :milliseconds :leftHz :rightHz)`

`command`

Make a tone at the specified frequency for the requested duration. With two
frequencies the left and right channels can differ.

## sound

`sound :voice :hz :milliseconds`  
`(sound :voice :hz :milliseconds :volume)`

`command`

Start a sound on the selected voice. The optional volume uses levels from 0 to
15.

## setenv

`setenv :voice :envelope`

`command`

Set attack, decay, sustain and release with a four-item list for the selected
voice.

## env

`env :voice`

`operation`

Read the voice's four envelope settings in attack, decay, sustain, release
order.

## setwave

`setwave :voice :waveform`  
`(setwave :voice "pulse :duty)`

`command`

Choose a waveform supported by the voice. A pulse waveform can also specify
its duty cycle.

## wave

`wave :voice`

`operation`

Read the word naming the voice's selected waveform.

## play

`play :notes`  
`(play :voice :notes)`

`command`

Queue a list of music tokens on the synthesiser. The longer form selects a
voice.

## playing? (playingp)

`playing?`  
`(playing? :voice)`

`operation`

Test for active or queued music, optionally on a single voice.

## stopsound

`stopsound`

`command`

Silence the sound sources and discard pending music and speech.

## say

`say :text`

`command`

Translate a word, number or text list into sounds and queue the utterance for
the speech synthesiser.

## sayphonemes

`sayphonemes :sequence`

`command`

Speak a list of phoneme names in the supplied order.

## phonemes

`phonemes :text`

`operation`

Translate a text value into a list of phoneme names. The list can be edited
before passing it to SAYPHONEMES.

## speaking? (speakingp)

`speaking?`

`operation`

Test for speech that is sounding or waiting in the utterance queue.

## setvoice

`setvoice :settings`

`command`

Set the speech controls with [pitch speed mouth throat]. Each of the four
values is in 1 through 255.

## voice

`voice`

`operation`

Read the four speech synthesiser controls in the order accepted by SETVOICE.

## setsayvolume

`setsayvolume :level`

`command`

Set speech mixer gain from 0 for silence to 15 for full volume.

## sayvolume

`sayvolume`

`operation`

Read the speech mixer's volume setting.

# Managing your Workspace

## nodes

`nodes`

`operation`

Count the cells still available in the interpreter's node pool.

## atoms

`atoms`

`operation`

Measure the bytes still available for stored word data.

## recycle

`recycle`

`command`

Run the garbage collector and recover unreachable storage.

## po

`po :names`

`command`

Display the complete definitions of the requested user procedures.

## poall

`poall`

`command`

Display unburied procedures and variables together with the workspace's
properties.

## pon

`pon :names`

`command`

Print assignments showing the values of the named variables.

## pons

`pons`

`command`

Print assignments for all unburied global variables.

## pops

`pops`

`command`

List complete definitions for all unburied procedures.

## pot

`pot :names`

`command`

Display the title lines of selected procedures, including their inputs.

## pots

`pots`

`command`

List the title lines of all unburied procedures.

## erall

`erall`

`command`

Delete unburied procedures and global variables and clear the property lists.

## erase (er)

`erase :names`

`command`

Remove the selected user procedures from the workspace.

## ern

`ern :names`

`command`

Remove the selected variable bindings.

## erns

`erns`

`command`

Remove the unburied global variable bindings.

## erps

`erps`

`command`

Remove all unburied user procedures.

## bury

`bury :names`

`command`

Hide these procedures from bulk listing, saving and erasing operations. They
remain callable by name.

## buryall

`buryall`

`command`

Bury all current procedures and variable names.

## buryname

`buryname :names`

`command`

Exclude the named variables from bulk workspace operations.

## unbury

`unbury :names`

`command`

Make the selected procedures visible to bulk workspace operations again.

## unburyall

`unburyall`

`command`

Expose all buried procedures and variables to bulk workspace operations.

## unburyname

`unburyname :names`

`command`

Expose the selected variable bindings to bulk workspace operations.

# File Management

## files

`files`  
`(files :extension)`

`operation`

List file names under the current prefix. Supply an extension to select a
subset.

## directories

`directories`

`operation`

List subdirectory names under the current prefix.

## createdir

`createdir :path`

`command`

Create a directory at the requested path.

## setprefix (sp)

`setprefix :path`

`command`

Choose the directory used to resolve relative file names.

## prefix

`prefix`

`operation`

Read the current default directory.

## editfile (edf)

`editfile :path`

`command`

Open a text file in the editor. Saving writes its text back to storage.

## erasefile (erf)

`erasefile :path`

`command`

Delete a file from storage.

## erasedir

`erasedir :path`

`command`

Remove a directory through the active storage device.

## cat

`cat`  
`(cat :path)`

`command`

Print a compact directory listing, sorted by name. A trailing slash identifies
each directory.

## catalog

`catalog`  
`(catalog :path)`

`command`

Print a directory listing with one entry per line and sizes for files.

## free

`free`  
`(free :path)`

`operation`

Read [free-blocks bytes-per-block] for the volume containing the path or the
current prefix.

## file? (filep)

`file? :path`

`operation`

Test whether a file exists at this path.

## dir? (dirp)

`dir? :path`

`operation`

Test whether a directory exists at this path.

## rename

`rename :old :new`

`command`

Change the name or location of a filesystem entry.

## copyfile

`copyfile :from :to`

`command`

Copy the source file's bytes to the destination. Both text and binary files
are accepted.

## backup

`backup :sdpath`

`command`

Write a sparse image of the internal filesystem to a file on the SD card.

## .restore

`.restore :sdpath`

`command`

Replace the entire internal filesystem with the supplied SD-card image. This
erases files that existed only on the internal volume.

## fscheck (fsck)

`fscheck`  
`(fscheck "scan)`

`command`

Inspect the internal filesystem without changing it. The scan option also
reads file contents and reports read failures.

## pofile

`pofile :path`

`command`

Display the text in the named file without executing it.

# Managing Various Files

## load

`load :path`

`command`

Read a Logo source file and run its instructions in the current workspace.

## save

`save :path`

`command`

Write the workspace to a Logo file, including its properties and its unburied
procedures and variables.

## savel

`savel :names :path`

`command`

Write the selected procedure definitions to a source file.

## loadpic

`loadpic :path`

`command`

Read an indexed 8-bit BMP image onto the graphics display.

## savepic

`savepic :path`

`command`

Write the current graphics image to a BMP file.

## dribble

`dribble :path`

`command`

Begin recording console output to the named file.

## nodribble

`nodribble`

`command`

Close the active transcript and stop recording console output.

# Input and Output to Files, Network Connections and Devices

## allopen

`allopen`

`operation`

List the targets currently held open by the I/O subsystem.

## close

`close :target`

`command`

Close a named open file or connection.

## closeall

`closeall`

`command`

Close the open data streams. Use NODRIBBLE to end a transcript.

## filelen

`filelen :path`

`operation`

Read the size of the named file in bytes.

## open

`open :target`

`command`

Open a file or supported network endpoint for subsequent I/O.

## reader

`reader`

`operation`

Report the selected input name, or [] for the keyboard.

## readpos

`readpos`

`operation`

Read the byte offset in the current input file.

## setread

`setread :target`

`command`

Select the input stream. Supply [] to return input to the keyboard.

## setreadpos

`setreadpos :offset`

`command`

Seek the current input file to a byte position.

## setwrite

`setwrite :target`

`command`

Select the output stream. Supply [] to send output back to the display.

## setwritepos

`setwritepos :offset`

`command`

Seek the current output file to a byte position.

## writepos

`writepos`

`operation`

Read the byte offset in the current output file.

## writer

`writer`

`operation`

Report the selected output name, or [] for the display.

## .timeout

`.timeout`

`operation`

Read the network timeout in milliseconds.

## .settimeout

`.settimeout :milliseconds`

`command`

Choose how long network I/O may wait.

# Time Management

## ticks

`ticks`

`operation`

Read milliseconds from the device's monotonic timer. Long-running programs
lose single-millisecond precision in Logo's floating-point result.

## date

`date`

`operation`

Read the device calendar as [year month day].

## time

`time`

`operation`

Read the device clock as [hour minute second].

## setdate

`setdate :ymd`

`command`

Update the calendar using a list containing year, month and day.

## settime

`settime :hms`

`command`

Update the clock using a list containing hour, minute and second.

# WiFi Management

## wifi? (wifip)

`wifi?`

`operation`

Test whether the device currently has a Wi-Fi connection.

## tls? (tlsp)

`tls?`

`operation`

Test whether this device build provides TLS connections. The PicoCalc client
needs a configured trust bundle.

## wifi.mac

`wifi.mac`

`operation`

Read the radio's MAC address, or get [] when unavailable.

## wifi.connect

`wifi.connect :ssid :password`

`command`

Join the named wireless network and wait for the connection attempt.

## wifi.start

`wifi.start :ssid :password`

`command`

Start joining a wireless network in the background. Read WIFI.STATUS for
progress.

## wifi.status

`wifi.status`

`operation`

Read the connection state. Values include connecting, connected, badpassword,
notfound and off.

## wifi.ip

`wifi.ip`

`operation`

Read the assigned IP address. An unavailable address gives [].

## wifi.ssid

`wifi.ssid`

`operation`

Read the current wireless network name, or [] if unavailable.

## wifi.disconnect

`wifi.disconnect`

`command`

Disconnect the radio from its current network.

## wifi.scan

`wifi.scan`

`operation`

Return nearby access points as [SSID signal-strength] pairs.

## wifi.sethostname

`wifi.sethostname :key`

`command`

Choose the host name used by the wireless device.

## wifi.hostname

`wifi.hostname`

`operation`

Read the configured wireless host name.

# Network Operations

## network.ping

`network.ping :address`

`operation`

Send an echo request to an IP address. A successful reply reports round-trip
milliseconds, and a failed probe gives -1.

## network.resolve

`network.resolve :host`

`operation`

Resolve a host name to an IPv4 address. An unsuccessful lookup gives [].

## network.ntp

`network.ntp`  
`(network.ntp :utcOffset)`  
`(network.ntp :utcOffset :server)`

`operation`

Set the device clock from network time and report success. The optional UTC
offset is in hours.

# HTTP Operations

On wireless boards, plain HTTP requires a network connection. For HTTPS,
the Pico Plus 2 W also needs a build with an explicitly supplied
`LOGO_TLS_CA_BUNDLE` PEM file. The client checks the trust chain and host
name. This firmware does not check certificate validity dates against a
clock. Use TLS? to query the capability of the running build.

## http.get

`http.get :url`  
`(http.get :url :field :value ...)`

`operation`

Request a resource and report its response body. Extra pairs supply HTTP
request headers.

## http.post

`http.post :url :body`  
`(http.post :url :body :field :value ...)`

`operation`

Send a POST request with the supplied body. Read HTTP.STATUS for its response
code.

## http.put

`http.put :url :body`  
`(http.put :url :body :field :value ...)`

`operation`

Send the given body to the resource with the PUT method. Optional pairs add
request headers.

## http.patch

`http.patch :url :body`  
`(http.patch :url :body :field :value ...)`

`operation`

Send a PATCH body to the URL and return the response. Supply any extra headers
as name/value pairs.

## http.delete

`http.delete :url`  
`(http.delete :url :field :value ...)`

`operation`

Request deletion of the resource with the HTTP DELETE method. Optional pairs
add request headers.

## http.status

`http.status`

`operation`

Read the status code saved for the last HTTP response, or [] before a response
is available.

## http.header

`http.header :field`

`operation`

Look up a field in the last response's headers. An absent field gives [].

# HTTP Server

## http.listen

`http.listen :port`

`command`

Start accepting HTTP requests on the specified local port.

## http.unlisten

`http.unlisten`

`command`

Stop the HTTP listener.

## http.request? (http.requestp)

`http.request?`

`operation`

Test whether the server has a request pending for this program.

## http.method

`http.method`

`operation`

Read the method of the pending request.

## http.path

`http.path`

`operation`

Read the path component of the pending HTTP request.

## http.query

`http.query`

`operation`

Read the query string from the pending request.

## http.body

`http.body`

`operation`

Read the buffered request body as a word. Use HTTP.SAVEBODY when the payload
exceeds the buffer.

## http.reqheader

`http.reqheader :field`

`operation`

Read a pending request header by name, or [] when the header is absent.

## http.remote

`http.remote`

`operation`

Read the address of the client responsible for the pending request.

## http.respond

`http.respond :status :body`  
`(http.respond :status :body :field :value ...)`

`command`

Reply to the pending request with the chosen status and body. Optional pairs
add response headers.

## http.respondfile

`http.respondfile :status :path`  
`(http.respondfile :status :path :field :value ...)`

`command`

Reply with a file as the response body, using the supplied status and optional
headers.

## http.savebody

`http.savebody :path`

`command`

Write the incoming request payload to storage.

## http.element

`http.element :tag :content`  
`(http.element :tag :content :key :value ...)`

`operation`

Construct markup for an HTML element. Optional pairs specify its attributes.

# Property Lists

## erprops

`erprops`

`command`

Clear all properties stored in the workspace.

## gprop

`gprop :owner :key`

`operation`

Read one property of the named owner. A missing property gives [].

## plist

`plist :owner`

`operation`

Return alternating keys and values for the specified property list.

## pprop

`pprop :owner :key :value`

`command`

Set or update a property belonging to the named owner.

## pps

`pps`

`command`

Display the workspace's properties as PPROP instructions.

## remprop

`remprop :owner :key`

`command`

Remove this property from the named owner.

# JSON

## json.get

`json.get :document :path`

`operation`

Follow a list of keys and one-based array indices in JSON text. A missing path
or a null value gives [].

## json.count

`json.count :value`

`operation`

Count the members in a JSON object or array. A missing or null value
represented by [] counts as zero.

## json.object

`(json.object :key :value ...)`

`operation`

Construct an object from pairs of names and values. Pass the result to
JSON.MAKE to serialise it.

## json.array

`(json.array :value ...)`

`operation`

Collect values in an array for JSON.MAKE, including an empty array with no
inputs.

## json.make

`json.make :value`

`operation`

Encode a Logo value or JSON builder result as JSON text.

# Device Specific

## hw.battery

`hw.battery`

`operation`

Read the battery level and charging flag as a two-item list. An unknown level
is -1.

## hw.temperature

`hw.temperature`

`operation`

Read the chip temperature estimate in degrees Celsius.

## hw.cpu

`hw.cpu`

`operation`

Read the hardware's clock setting as normal or fast.

## hw.setcpu

`hw.setcpu :mode`

`command`

Select normal clock speed or the fast overclock setting on a board that
supports it.

## hw.light?

`hw.light?`

`operation`

Read whether the board's status LED is on.

## hw.setlight

`hw.setlight :flag`

`command`

Switch the status LED on with true or off with false.

## goodbye

`goodbye`

`command`

Ask a device with a power controller to shut down.

## .bootsel

`.bootsel`

`command`

Reboot a supported board into its USB firmware loader.

# Appendix E: Colour Palette for Pico Logo

The PicoCalc graphics layer stores palette indices. Index 255 follows the
current graphics background. SETPALETTE assigns an RGB triple to a writable
index and PALETTE reads it back. In a turtle costume, byte FE takes the
wearer's pen colour and FF leaves the underlying pixel visible. A costume
byte and a canvas index can therefore display differently. See the
[palette operation](#palette) and [costume definition](#putsh).
