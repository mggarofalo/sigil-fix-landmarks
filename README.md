# sigil-fix-landmarks

A [Sigil](https://sigil-ebook.com/) plugin and a command-line tool that repair invalid `epub:type`
values in an EPUB 3 book's nav **landmarks**. Apple Books rejects these books or crashes on them.

## The bug

Apple Books (macOS, Books 9.0) reported some Sigil-edited EPUB 3 books as "malformed" and crashed
on others. The cause was the landmarks list in the nav document:

```html
<nav epub:type="landmarks">
  <ol>
    <li><a epub:type="cover" href="cover.xhtml">Cover</a></li>
    <li><a epub:type="" href="title.xhtml">Title Page</a></li>    <!-- empty type -->
    <li><a epub:type="TOC" href="toc.xhtml">Contents</a></li>     <!-- types are case-sensitive -->
  </ol>
</nav>
```

`epub:type` values come from the
[EPUB 3 Structural Semantics Vocabulary](https://www.w3.org/TR/epub-ssv-11/) and are lowercase.
Changing them to `titlepage` and `toc` made Books open the books. Re-zipping the book alone did not help.

### What the fix does

For each entry in the landmarks `<nav>` (the table of contents and page list are left alone):

- A valid type in the wrong case is lowercased, and unknown extra tokens are dropped (`TOC` → `toc`).
- An empty, missing or invalid type is inferred from the link text (`Title Page` → `titlepage`,
  `Contents` → `toc`, `Copyright` → `copyright-page`, …).
- If no type can be inferred, the entry is removed. Landmarks are optional.
- If no entries remain, the landmarks `<nav>` is removed.

Running it again on a fixed book changes nothing.

## Sigil plugin

### Install

1. Download `FixLandmarks_v<version>.zip` from the latest CI run's artifacts (Actions → Python CI →
   `FixLandmarks-plugin`). The download is a zip that contains the plugin zip, so unzip it once.
   Or build it yourself (see below).
2. In Sigil: **Plugins → Manage Plugins → Add Plugin**, and choose the zip.

### Run

Open the book, then **Plugins → Edit → FixLandmarks**. The plugin window lists each change, then
Sigil applies them to the book. Save the book afterwards.

### Build the plugin zip

```bash
python3 build_plugin.py
# -> dist/FixLandmarks_v1.0.zip  (contains FixLandmarks/plugin.xml, plugin.py, landmarks_core.py)
```

## Command-line tool

`fix_epub.py` fixes `.epub` files directly, without Sigil, using the same repair code as the
plugin. It needs Python 3.9 or later and nothing else.

```bash
python3 fix_epub.py BOOK.epub [BOOK.epub ...]
python3 fix_epub.py --in-place BOOK.epub
```

- By default it writes `BOOK (fixed).epub` next to the input. `--in-place` overwrites the input
  (safely: it writes a temporary file, then renames it).
- It prints the changes for each book. Books that are already valid are reported and not written.
  EPUB 2 books are skipped.
- Only the nav document changes. Every other file in the ZIP is copied unchanged, in the same
  order, and `mimetype` is written first and uncompressed, as the EPUB spec requires.
- It exits with status 1 if any book could not be processed.

Try it on the synthetic sample:

```console
$ python3 fix_epub.py samples/broken-landmarks.epub
samples/broken-landmarks.epub: fixed -> samples/broken-landmarks (fixed).epub
  "Title Page": epub:type '' -> 'titlepage'
  "Contents": epub:type 'TOC' -> 'toc'
```

### Fix a folder of books

Pass many books at once:

```bash
python3 fix_epub.py ~/Books/*.epub
```

Or walk a folder tree with `find`. This fixes every book in place. Back up the folder first:

```bash
find ~/Books -name '*.epub' -print0 | xargs -0 python3 fix_epub.py --in-place
```

Or use a bash loop, which writes `(fixed)` copies and skips copies left by an earlier run:

```bash
for book in ~/Books/*.epub; do
  case "$book" in *" (fixed).epub") continue ;; esac
  python3 fix_epub.py "$book"
done
```

## Development

```bash
python3 -m unittest discover -s tests -v
ruff check . && ruff format --check .
```

See [AGENTS.md](AGENTS.md) for the layout and conventions.
