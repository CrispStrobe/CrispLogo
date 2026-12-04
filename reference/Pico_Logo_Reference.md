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

Begin a procedure definition. Give its name first, followed by its input
names. Put the instructions on the following lines.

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

Erase the graphics and reset the turtles to their starting state.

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

Test whether the drawn costume pixels of the two turtles overlap.

## over? (overp)

`over? :index`

`operation`

Test whether a visible costume pixel covers canvas ink of the given colour.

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
or include a fourth item for the increment.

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
