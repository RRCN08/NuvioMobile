#!/usr/bin/env python3
"""Patch iOS 27.1 SDK / Swift 6.3-only snippets for Xcode 26.x runners.

Runs from the cloned NuvioMobile root when xcodebuild major version < 27.
"""

from pathlib import Path
import re
import sys


def patch_audio_sync(root: Path) -> None:
    path = root / "iosApp/iosApp/Player/AudioSyncNativeBridge.swift"
    src = path.read_text(encoding="utf-8")
    old = ".map { strdup($0) }"
    new = ".map { s in s.withCString { strdup($0) } }"
    if old in src:
        path.write_text(src.replace(old, new), encoding="utf-8")
        print(f"Patched strdup overload in {path}")
    else:
        print(f"No strdup overload needed in {path}")


def patch_content_view(root: Path) -> None:
    path = root / "iosApp/iosApp/ContentView.swift"
    src = path.read_text(encoding="utf-8")

    replacements = [
        (
            "viewDidLoad iOS 27.1 trait/hinge block",
            re.compile(
                r"[ \t]*if #available\(iOS 27\.1, \*\) \{\n"
                r".*?UIHingeInteraction.*?\n"
                r"[ \t]*\}\n"
                r"[ \t]*\}\n",
                re.DOTALL,
            ),
            "",
        ),
        (
            "updateFold iOS 27.1 reservedRegions block",
            re.compile(
                r"(    private func updateFold\(\) \{\n"
                r"        guard let hinge else \{ return \}\n)"
                r"        guard #available\(iOS 27\.1, \*\),.*?"
                r"        hinge\.update\([^\n]+\)\n"
                r"(    \})",
                re.DOTALL,
            ),
            r"\1        hinge.clear()\n\2",
        ),
        (
            "verticalBarInsets iOS 27.1 verticalBarEdge block",
            re.compile(
                r"(    private var verticalBarInsets: NSDirectionalEdgeInsets \{\n)"
                r"        guard #available\(iOS 27\.1, \*\) else \{ return \.zero \}\n"
                r".*?"
                r"        \}\n"
                r"(    \})",
                re.DOTALL,
            ),
            r"\1        return .zero\n\2",
        ),
        (
            "verticalBarDisabled iOS 27.1 toolbarVerticalBehavior block",
            re.compile(
                r"(    func verticalBarDisabled\(_ disabled: Bool\) -> some View \{\n)"
                r"        if #available\(iOS 27\.1, \*\), disabled \{\n"
                r"            toolbarVerticalBehavior\(\.disabled\)\n"
                r"        \} else \{\n"
                r"            self\n"
                r"        \}\n"
                r"(    \})",
                re.DOTALL,
            ),
            r"\1        self\n\2",
        ),
    ]

    for label, pattern, repl in replacements:
        src, n = pattern.subn(repl, src, count=1)
        if n != 1:
            print(f"ERROR: failed to match {label} in {path}", file=sys.stderr)
            sys.exit(1)
        print(f"Patched {label} in {path}")

    forbidden = [
        "iOS 27.",
        "UIHingeInteraction",
        "systemTraitsAffectingVerticalBarEdge",
        "reservedRegions",
        "verticalBarEdge",
        "toolbarVerticalBehavior",
    ]
    leftover = [tok for tok in forbidden if tok in src]
    if leftover:
        print(f"ERROR: leftover iOS 27 tokens in {path}: {leftover}", file=sys.stderr)
        sys.exit(1)

    path.write_text(src, encoding="utf-8")


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    patch_audio_sync(root)
    patch_content_view(root)


if __name__ == "__main__":
    main()
