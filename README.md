# MuCraft for Python

MuCraft reads, draws, changes, signs and converts documents (PDF, Word, Excel, PowerPoint, OpenDocument, iWork, HTML, Markdown, EPUB, PostScript, CorelDRAW, Visio, images and many others) in place of MuPDF and Gotenberg: what `mutool` and PyMuPDF do with documents, and what Gotenberg answers over HTTP, faster than both ([numbers](https://github.com/portable-document-format/MuCraft/blob/main/docs/performance.md)). It is written in Rust with nothing but `std`, under the MIT licence, and clean-room: from the public specifications, with no code of MuPDF read or ported.

| Part | What it is |
|---|---|
| [MuCraft](https://github.com/portable-document-format/MuCraft) | the library, for Rust and C, and the program `mucraft`, which does what `mutool` does |
| [mucraft-server](https://github.com/portable-document-format/mucraft-server) | the routes of Gotenberg and the operations of MuPDF's tools over HTTP; the image `nbkabdulaxadov/mucraft-server` |
| [mucraft-python](https://github.com/portable-document-format/mucraft-python) | for Python, with the names of PyMuPDF: `pip install mucraft` |
| [mucraft-csharp](https://github.com/portable-document-format/mucraft-csharp) | for .NET: `dotnet add package MuCraft` |

This is the package for Python: one package without dependencies. Documents open, draw and give their text with the names of PyMuPDF, and every operation of MuCraft works on them ([changing PDF files](#changing-pdf-files)).

```sh
pip install mucraft
```

For Linux (glibc 2.28 and later, or musl) and Windows, on x64 and ARM64. macOS comes with a later release.

```python
import mucraft

with mucraft.open("letter.docx") as doc:
    for page in doc:
        print(page.get_text())
        page.get_pixmap(dpi=150).save(f"page{page.number}.png")
    doc.save("letter.pdf")
```

Names are those of PyMuPDF where there is the same: `page_count`, `get_text` with `"words"`, `"blocks"`, `"dict"`, `"html"` and others, `search_for`, `get_pixmap`, `get_toc`, `set_toc`, `metadata`, `select`, `insert_pdf`, `needs_pass`, `authenticate`. Methods count pages from 0.

## Changing PDF files

Everything that the command line does to PDF files works here too, with the same names and options:

```python
doc = mucraft.open("contract.pdf")
doc.apply("stamp-text", text="Page {page} of {pages}", position="bottom", y=20)
doc.apply("sign", certificate="me.p12", certificate_password="…", reason="Agreed")
doc.save("signed.pdf")

mucraft.merge(["a.pdf", "b.docx", "c.png"])                      # bytes of one PDF file
mucraft.run("split", ["a.pdf"], every=1)                         # files with .name and .data
mucraft.run([{"op": "select", "pages": "1-3"}, {"op": "optimize"}], ["a.pdf"])
```

`mucraft.operations()` lists all of them. Selections of pages in options count from 1: `"1-3,7"`, `"2-"`, `"odd"`, `"last"`.

## Web pages

```python
doc = mucraft.open("report.html", html, load=files.get)
```

`html` is the page as bytes. `load` gets the address of each style sheet, picture, font and script as the page has it (`css/site.css`, `https://example.com/logo.png`) and returns its bytes, or `None`. Without it, a page opened by its path has the files beside it, and one in memory has none; nothing is ever read from the network. `screen=True` makes the page look as on a screen, without its rules for print.

## Pages in parallel

Work happens outside of Python's lock, so threads draw pages at the same time:

```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor() as pool:
    pictures = list(pool.map(lambda page: page.get_pixmap(dpi=150).tobytes(), doc))
```

`pix.samples_mv` is the memory of a picture without a copy: `numpy.frombuffer(pix.samples_mv, "u1").reshape(pix.height, pix.width, pix.n)`.

Long work tells how far it is, and stops when the function returns `False`:

```python
doc.convert_to_pdf(progress=lambda done, total: print(done, "of", total))
```

`mucraft.open` takes such a function, too. It cannot say how far it is, but it stops, so work gets a time limit:

```python
end = time.monotonic() + 30
doc = mucraft.open("report.html", progress=lambda done, total: time.monotonic() < end)
```

## Errors

All are `mucraft.Error`: `PasswordError`, `FileDataError` (too damaged), `UnsupportedError`, `PageError` (also an `IndexError`), `ArgumentError` (also a `ValueError`), `Cancelled`.

## Fonts

Text of documents that bring no fonts is drawn with those of the system. Where there are none, as in small containers, the library has Liberation (with the widths of Arial, Times New Roman and Courier New) and DejaVu Sans itself; for Chinese, Japanese and Korean install one, such as `fonts-noto-cjk`.

## Building

The package has the library of [MuCraft](https://github.com/portable-document-format/MuCraft), which is written in Rust:

```sh
git clone https://github.com/portable-document-format/MuCraft ../MuCraft
(cd ../MuCraft && cargo build --release -p mucraft-capi)
./test.sh                          # opens, draws, merges, signs and converts
pip wheel .                        # for this computer
```

`MUCRAFT_LIB` names a library that is elsewhere. `python backend.py dist ARCHIVE...` makes the wheels of all platforms from the archives of a release of MuCraft.
