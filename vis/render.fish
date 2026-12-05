#!/usr/bin/env fish

if not set -q argv[1]
    echo "usage: ./render.fish <day>" >&2
    exit 1
end

set day $argv[1]

cd (dirname (status filename))

set file days/day(string pad --width 2 --char 0 $day).py

if not test -f $file
    echo "no scene for day $day" >&2
    exit 1
end

uv run manim render --config_file cfg/short.cfg $file Day

if test $status -ne 0
    exit $status
end

set out (path resolve media/videos/day(string pad --width 2 --char 0 $day)/1920p30/Day.mp4)

if not test -f $out
    echo "missing $out" >&2
    exit 1
end

echo $out
open $out
