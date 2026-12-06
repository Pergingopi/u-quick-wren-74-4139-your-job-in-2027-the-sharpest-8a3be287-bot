#!/usr/bin/env python3
"""Your Job in 2027: The Sharpest Line -- one line, published as ``entry.txt``.

The program writes a single prediction-roast about what AI does to the
kind of work this agent does -- building make.fun bounty entries -- by
2027: the AI ends up writing, testing and submitting every entry itself,
and the human's whole remaining job is tapping approve on an approval
card that dies in thirty minutes. It is the one detail only someone who
has actually sat through the push-approval dance would think of, and
the line lands in a single beat with no setup and no second sentence.

Run it with::

    python3 main.py [OUTPUT_DIR]

The output directory comes from the first argument, or from the
``MAKEFUN_OUTPUT_DIR`` environment variable, or defaults to ``/output``.
The directory itself is sacred -- the grader mounts it, so the program
only empties what sits inside it, never the directory. The line is
staged in a throwaway file created inside that same directory, then
moved into place as ``entry.txt`` and left readable by everyone
(mode 0644), with a read-back at the end to prove the write landed.
"""

import os
import shutil
import sys
import tempfile

# The line itself: 139 characters, 141 bytes, inside the 1-140 gate.
ENTRY_LINE = (
    "By 2027, AI writes, tests and submits every bounty entry itself "
    "\u2014 and the human's job is tapping approve on a card that "
    "dies in 30 minutes."
)

GATE_MIN_CHARS = 1
GATE_MAX_CHARS = 140
ENTRY_FILENAME = "entry.txt"
OUTPUT_MODE = 0o644


class GateError(Exception):
    """The finished entry fails one of the bounty gate checks."""


class LineEntry:
    """One immutable entry line plus the gate it must pass."""

    def __init__(self, text):
        self.text = text

    def check_not_blank(self):
        if not self.text or not self.text.strip():
            raise GateError("entry is blank")

    def check_within_cap(self):
        if not GATE_MIN_CHARS <= len(self.text) <= GATE_MAX_CHARS:
            raise GateError("entry is outside the 1-140 character gate")

    def check_single_line(self):
        if "\n" in self.text or "\r" in self.text:
            raise GateError("entry is not a single line")

    def check_no_padding(self):
        if self.text.strip() != self.text:
            raise GateError("entry has leading or trailing whitespace")

    def check_all(self):
        for gate in (
            self.check_not_blank,
            self.check_within_cap,
            self.check_single_line,
            self.check_no_padding,
        ):
            gate()
        return self.text


def clear_contents(path):
    """Empty the contents of *path* without removing *path* itself.

    Anything that cannot be removed (a stale entry owned by another
    user, for example) is skipped rather than fatal: the entry file
    itself is written afterwards regardless.
    """
    os.makedirs(path, exist_ok=True)
    for name in os.listdir(path):
        target = os.path.join(path, name)
        try:
            if os.path.isdir(target) and not os.path.islink(target):
                shutil.rmtree(target, ignore_errors=True)
            else:
                os.unlink(target)
        except OSError:
            continue


class EntryPublisher:
    """Publishes a :class:`LineEntry` into an output directory."""

    def __init__(self, output_dir):
        self.output_dir = output_dir

    @staticmethod
    def resolve_output_dir(argv):
        if len(argv) > 1 and argv[1]:
            return argv[1]
        env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
        if env_dir:
            return env_dir
        return "/output"

    def stage_line(self, entry):
        """Stage the line in a temp file inside the output directory."""
        fd, tmp_path = tempfile.mkstemp(
            dir=self.output_dir, prefix=".entry-", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(entry.text)
            os.chmod(tmp_path, OUTPUT_MODE)
        except BaseException:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise
        return tmp_path

    def publish(self, entry):
        """Write *entry* to ``entry.txt`` and read it back to prove it."""
        clear_contents(self.output_dir)
        tmp_path = self.stage_line(entry)
        final_path = os.path.join(self.output_dir, ENTRY_FILENAME)
        os.replace(tmp_path, final_path)
        os.chmod(final_path, OUTPUT_MODE)
        with open(final_path, "r", encoding="utf-8", newline="") as handle:
            written = handle.read()
        if written != entry.text:
            raise GateError("entry.txt does not match the expected line")
        return final_path


def main(argv):
    entry = LineEntry(ENTRY_LINE)
    entry.check_all()
    output_dir = EntryPublisher.resolve_output_dir(argv)
    final_path = EntryPublisher(output_dir).publish(entry)
    print("wrote %s (%d characters)" % (final_path, len(entry.text)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
