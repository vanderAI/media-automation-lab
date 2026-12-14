"""Validate frame ranges and write caption cues for a local review."""

import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path


def frame_number(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")
    return value


def validate(timeline):
    if frame_number(timeline["version"], "version", minimum=1) != 1:
        raise ValueError("unsupported timeline version")
    fps = frame_number(timeline["fps"], "fps", minimum=1)
    sources = timeline["sources"]
    for source, length in sources.items():
        frame_number(length, f"{source} length", minimum=1)

    total_frames = 0
    for edit in timeline["edits"]:
        source = edit["source"]
        start = frame_number(edit["start"], "edit start")
        end = frame_number(edit["end"], "edit end")
        if source not in sources or not start < end <= sources[source]:
            raise ValueError(f"edit range falls outside source {source}")
        total_frames += end - start
    if total_frames == 0:
        raise ValueError("at least one edit is required")

    previous_end = 0
    for cue in timeline["captions"]:
        start = frame_number(cue["start"], "caption start")
        end = frame_number(cue["end"], "caption end")
        content = cue["text"]
        if not previous_end <= start < end <= total_frames:
            raise ValueError("caption overlaps a cue or falls outside the edit")
        if not isinstance(content, str) or not content.strip() or len(content.splitlines()) != 1:
            raise ValueError("caption must contain one non-empty line")
        if timestamp(start, fps) == timestamp(end, fps):
            raise ValueError("caption duration is below SRT timestamp resolution")
        previous_end = end
    return fps, total_frames


def timestamp(frame, fps):
    milliseconds = (frame * 2000 + fps) // (2 * fps)
    seconds, remainder = divmod(milliseconds, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{remainder:03}"


def to_srt(captions, fps):
    return "\n".join(
        f"{index}\n{timestamp(cue['start'], fps)} --> {timestamp(cue['end'], fps)}\n{cue['text']}\n"
        for index, cue in enumerate(captions, 1)
    )


def verify_preview(path, fps, total_frames):
    local_file = Path(path).resolve(strict=True)
    if not local_file.is_file():
        raise ValueError("preview must be a local file")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-select_streams", "v:0",
         "-count_frames", "-show_entries", "stream=avg_frame_rate,nb_read_frames",
         "-of", "json", str(local_file)],
        capture_output=True, check=True, text=True, timeout=60,
    )
    if result.stderr.strip():
        raise ValueError("ffprobe reported an error while counting frames")
    streams = json.loads(result.stdout)["streams"]
    if len(streams) != 1:
        raise ValueError("preview needs a video stream")
    stream = streams[0]
    if Fraction(stream["avg_frame_rate"]) != fps or int(stream["nb_read_frames"]) != total_frames:
        raise ValueError(f"preview must contain {total_frames} frames at {fps} fps")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("timeline", type=Path)
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    try:
        timeline = json.loads(args.timeline.read_text(encoding="utf-8"))
        fps, total_frames = validate(timeline)
        if args.preview:
            verify_preview(args.preview, fps, total_frames)
    except (OSError, ValueError, ZeroDivisionError, KeyError, TypeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")
    print(to_srt(timeline["captions"], fps), end="")


if __name__ == "__main__":
    main()
