# Draw a chart

If your program prints lines of numbers with commas between them, this page draws them as a chart. It makes a list of numbers much easier to understand.

If there are no **Run** buttons below, open this page [on our website](https://romilly.github.io/risc-v-4th/plot).

This prints each number from 1 to 10, and its square. Click **Run**, and look under the dark box:

```forth
: squares 11 1 do i . ." , " i dup * . cr loop ;
squares
```

Forth answers:

```text
1 , 1
2 , 4
3 , 9
4 , 16
5 , 25
6 , 36
7 , 49
8 , 64
9 , 81
10 , 100
ok
```

- `." , "` prints the comma, and `cr` ends the line.
- The first number in each line makes the blue line, and the second makes the orange one. You can have up to four.
- The numbers along the bottom count the lines.
- Point at the chart to see the numbers in any line.

## Name the columns

Print a line of names just before the numbers, with a comma between them. Then the chart says what each colour means:

```forth
: heading ." number , square , cube" cr ;
: powers heading 6 1 do i . ." , " i dup * . ." , " i dup dup * * . cr loop ;
powers
```

Forth answers:

```text
number , square , cube
1 , 1 , 1
2 , 4 , 8
3 , 9 , 27
4 , 16 , 64
5 , 25 , 125
ok
```

There must be as many names as there are numbers in a line. If a program prints new names later, they begin a new chart.

## Save the numbers

Click **Save the numbers**, under the chart, to put them in a file that a spreadsheet can open. It is called `forth-numbers.csv`, and your browser puts it with your other downloads. Any names are in its first line.

It has every line that the program has printed for this chart, and not only the ones that are drawn. If there are more than 100,000, the oldest are left out.

## Draw one number at a time

If there is only one number in each line, put a comma after it. Without one, there is no chart, because many programs print numbers that nobody wants to draw. A name for it needs a comma too: `." rolls ," cr`.

This rolls a die 600 times, and counts how often each number comes up:

```forth
create counts 6 cells allot
: roll 1 6 random cells counts + +! ;
: rolls counts 6 cells erase 0 do roll loop ;
: show-counts 6 0 do i cells counts + @ . ." ," cr loop ;
1234 seed !
600 rolls show-counts
```

Each face should come up about 100 times. With this seed, the counts are:

```text
105 ,
90 ,
124 ,
98 ,
85 ,
98 ,
ok
```

Then type `6000 rolls show-counts` at the prompt. The scale is always chosen to fit the numbers, so look at the numbers beside it before you decide that a die is unfair.

## Watch it grow

The chart is drawn while your program is running. This begins at 0, and moves up or down by up to 5 each time:

```forth
: wander 0 swap 0 do 11 random 5 - + dup . ." ," cr 20 ms loop drop ;
1234 seed !
150 wander
```

The numbers begin like this:

```text
3 ,
1 ,
4 ,
8 ,
8 ,
...
```

Type `300 wander` at the prompt for a longer one, which goes a different way. You can click **Stop** before it finishes. The chart shows the last 500 lines.

## If there is no chart

- There must be at least two lines of numbers.
- Nothing else can be in the line, except for the `ok` at the end. Words or units stop it from being drawn. Other lines without numbers do no harm.
- Use base 10. Numbers like `1F` are not drawn.
- [Floating-point numbers](floating-point.md) work too, when `f.` prints them.
- A line with more numbers than the one before, or fewer, begins a new chart.

[Documentation](index.md) · [Project on GitHub](https://github.com/romilly/risc-v-4th)

<script type="module" src="web/runnable.js"></script>
