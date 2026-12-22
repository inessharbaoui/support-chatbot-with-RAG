"""Read the support pages (text files), split them into chunks and build the search index."""
import json, re
from src import config as c, scope


def clean(text):
    lines = [l.strip() for l in text.splitlines()]
    # drop empty lines, lone page numbers and table-of-contents lines
    lines = [l for l in lines if l and not l.isdigit() and "....." not in l]
    return re.sub(r"[ \t]+", " ", "\n".join(lines))


def pages_of(path):
    """Text files hold '=====PAGE n=====' lines, one per page of the saved support page."""
    parts = re.split(r"=====PAGE (\d+)=====", path.read_text(encoding="utf-8"))
    return [(int(n), t) for n, t in zip(parts[1::2], parts[2::2])]


def is_heading(line):
    return line.startswith("#") or (line.endswith("?") and len(line) < 90 and line[0].isupper())


def sections_of(path):
    """Yield (heading, first page, lines). A section may continue over several pages."""
    heading, page, lines = "", 1, []
    for number, text in pages_of(path):
        for line in clean(text).splitlines():
            if is_heading(line):
                if lines:
                    yield heading, page, lines
                heading, page, lines = line.lstrip("# "), number, []
            else:
                if not lines:
                    page = number
                lines.append(line)
    if lines:
        yield heading, page, lines


def split(lines):
    """Pack whole lines into chunks; the last line is repeated as overlap."""
    part = []
    for line in lines:
        if part and len("\n".join(part + [line])) > c.CHUNK_SIZE:
            yield "\n".join(part)
            part = part[-1:] if len(part[-1]) <= c.OVERLAP else []
        part.append(line)
    if part:
        yield "\n".join(part)


def load_chunks():
    chunks, seen = [], set()
    for name, title in c.DOC_TITLES.items():
        path = c.DOCS / name
        if not path.exists():
            print(f"WARNING: {path} is missing")
            continue
        for heading, page, lines in sections_of(path):
            for part in split(lines):
                text = f"{heading}\n{part}".strip()
                key = re.sub(r"\W+", "", text.lower())
                if key in seen or len(text) < 40:
                    continue
                seen.add(key)
                source = f"{title}, page {page}" + (f", section: {heading}" if heading else "")
                chunks.append({"page": page, "section": heading, "text": text,
                               "title": title, "url": "", "category": scope.categorize(text, heading), "source": source})
    return scope.dedupe(chunks)


def main():
    import faiss
    from sentence_transformers import SentenceTransformer
    chunks = load_chunks()
    if not chunks:
        raise SystemExit("No data found. Put the text files in data/docs.")
    model = SentenceTransformer(c.EMBED_MODEL)
    vectors = model.encode(["passage: " + x["text"] for x in chunks],
                           normalize_embeddings=True, show_progress_bar=True, batch_size=16)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    c.INDEX.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(c.INDEX / "faiss.bin"))
    (c.INDEX / "chunks.json").write_text(json.dumps(chunks), encoding="utf-8")
    print(f"Indexed {len(chunks)} chunks from {len(c.DOC_TITLES)} documents.")


if __name__ == "__main__":
    main()
