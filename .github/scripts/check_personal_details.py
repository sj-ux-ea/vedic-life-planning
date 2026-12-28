"""Fail a pull request that adds personal details.

It reads every commit in the pull request, not just the final version, because
something deleted later is still in the history. It prints where the problem
is but never the text itself, because the log is public.

BLOCKED_WORDS holds private words, one per line: names, birth dates, places.
It comes from a repository secret, so the words are never in the code.
"""
import os
import re
import subprocess
import sys

EMAIL = re.compile(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", re.I)
SAFE_EMAIL = re.compile(
    r"@users\.noreply\.github\.com$|^noreply@github\.com$|^git@github\.com$"
    r"|@([a-z0-9-]+\.)*example\.(com|org|net)$", re.I)
PATTERNS = {
    "a key or token": re.compile(
        r"AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|gh[pousr]_[0-9A-Za-z]{36}"
        r"|github_pat_[0-9A-Za-z_]{20,}|sk-[0-9A-Za-z_-]{20,}|xox[bp]-[0-9A-Za-z-]{10,}"),
    "a private key": re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
    "a password": re.compile(
        r"(password|passwd|secret|api[_-]?key)[\"']?\s*[:=]\s*[\"'][^\"'\s$]{6,}[\"']", re.I),
    "an Indian mobile number": re.compile(
        r"(?<![\w.+-])(\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?![\w.-])"),
    "a folder path with a user name": re.compile(
        r"[a-z]:\\+users\\+[\w.-]+|/users/[\w.-]+/|/home/(?!runner\b)[\w.-]+/", re.I),
}


def git(*args):
    return subprocess.run(("git",) + args, check=True, capture_output=True,
                          encoding="utf-8", errors="replace").stdout


def blocked_words(text):
    words = [w.strip() for w in text.splitlines() if len(w.strip()) >= 3]
    return [re.compile(r"(?<!\w)" + re.escape(w) + r"(?!\w)", re.I) for w in words]


def problems(text, words):
    found = [name for name, pattern in PATTERNS.items() if pattern.search(text)]
    if any(not SAFE_EMAIL.search(m) for m in EMAIL.findall(text)):
        found.append("an email address")
    if any(w.search(text) for w in words):
        found.append("a word from your private list")
    return found


def check_commit(commit, words):
    short = commit[:7]
    author, author_mail, committer, committer_mail, message = git(
        "show", "-s", "--format=%an%x00%ae%x00%cn%x00%ce%x00%B", commit).split("\0")
    for who, mail in (("author", author_mail), ("committer", committer_mail)):
        if not SAFE_EMAIL.search(mail):
            yield short, "the " + who + " email", "an email address"
    for kind in problems(message, words):
        yield short, "the commit message", kind
    if any(w.search(author + "\n" + committer) for w in words):
        yield short, "the author name", "a word from your private list"
    path, line, in_hunk = "", 0, False
    for row in git("-c", "core.quotepath=off", "show", "--format=", "--unified=0",
                   "--no-color", "--no-ext-diff", "-m", "--first-parent", commit).splitlines():
        if row.startswith("diff --git "):
            in_hunk = False
        elif not in_hunk and row.startswith("+++ "):
            path = row[6:].rstrip("\t")
            for kind in problems(path, words):
                yield short, "a file name", kind
        elif row.startswith("@@"):
            in_hunk = True
            line = int(re.search(r"\+(\d+)", row).group(1))
        elif in_hunk and row.startswith("+"):
            for kind in problems(row[1:], words):
                yield short, path + " line " + str(line), kind
            line += 1


def main(base, head):
    words = blocked_words(os.environ.get("BLOCKED_WORDS", ""))
    if not words:
        print("::warning::BLOCKED_WORDS is empty, so names, birth dates and places were not checked.")
    count = 0
    for commit in git("rev-list", "--reverse", base + ".." + head).split():
        for short, where, kind in check_commit(commit, words):
            # A file name can itself hold a blocked word, so hide it if so
            if problems(where, words):
                where = "a file whose name is also a problem"
            print("::error::Commit " + short + ", " + where + ": " + kind)
            count += 1
    if count:
        print("Stopped. Fix these before merging. They are already visible in this pull request.")
        return 1
    print("No personal details found.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
